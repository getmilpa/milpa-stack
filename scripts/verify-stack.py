#!/usr/bin/env python3
"""Self-verifier and single-fault negative-control suite for milpa-stack.

Verifies:
  - Manifest JSON validity and cross-harness parity (plugin.json, .claude-plugin, .cursor-plugin)
  - Skill YAML frontmatter validity and directory-name parity across skills/*/SKILL.md
  - Codex explicit-invocation policy parity (disable-model-invocation -> agents/openai.yaml)
  - Relative Markdown link resolution across README.md, AGENTS.md, docs/**, skills/**
  - AGENTS.md rule-coverage parity via verify-rule-coverage.py
  - Zero private home paths, secret tokens, or unauthorized AI commit attribution
  - Seal and verify a disposable Git range, including a binary change
  - Codex documentation matches the skills requiring explicit invocation
  - --controls mode running single-fault negative controls in an isolated temp copy
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?$")
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
MD_REF_LINK_RE = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+)")
EXTERNAL_SCHEME_RE = re.compile(r"^(?:https?|mailto|tel|data|file|conversation):", re.IGNORECASE)

ALLOW_IMPLICIT_RE = re.compile(
    r"^\s*allow_implicit_invocation\s*:\s*(true|false)(?:\s+#.*)?\s*$",
    re.IGNORECASE,
)

UNIX_HOME_RE = re.compile(r"(?<![A-Za-z0-9_])/(?:home|Users)/([A-Za-z0-9._-]+)")
WIN_HOME_RE = re.compile(r"[A-Za-z]:\\Users\\([A-Za-z0-9._-]+)\\")
PLACEHOLDER_USERS = {"user", "username", "your-user", "your_user", "example"}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36}\b")),
    ("GitHub fine-grained PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b")),
    ("API secret key", re.compile(r"\bsk-(?:proj-|ant-api\d+-)?[A-Za-z0-9_-]{24,}\b")),
    (
        "Private key header",
        re.compile("-----BEGIN " + r"(?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
    ),
]

AI_ATTR_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "AI co-author trailer",
        re.compile(
            r"co-authored-by\s*:\s*[^\n]*(?:claude|codex|chatgpt|gpt-?\d|openai|anthropic|gemini|copilot|cursor|bot|noreply@anthropic\.com|noreply@openai\.com)",
            re.IGNORECASE,
        ),
    ),
    (
        "AI generation attribution",
        re.compile(
            r"generated\s+(?:with|by)\s+(?:claude|codex|chatgpt|gpt|openai|anthropic|gemini|copilot|ai\b)",
            re.IGNORECASE,
        ),
    ),
    (
        "AI authored attribution",
        re.compile(r"authored\s+by\s+(?:claude|codex|chatgpt|ai\b)", re.IGNORECASE),
    ),
    (
        "AI noreply address",
        re.compile(r"noreply@(?:anthropic|openai)\.com", re.IGNORECASE),
    ),
]

BAN_CONTEXT_RE = re.compile(
    r"\b(?:ban|forbid|forbidden|never|zero|prohibit|reject|strip|disallow|"
    r"not allowed|must not|do not|don't|bad|wrong|anti-pattern|remove|detect|scan|leak)\b",
    re.IGNORECASE,
)

SKIP_DIRS = {".git", "__pycache__", ".tmp", ".review-bundle", "node_modules"}
MANIFEST_PATHS = (
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".cursor-plugin/plugin.json",
)


@dataclass
class VerifyStats:
    manifests_checked: int = 0
    skills_checked: int = 0
    codex_guarded_skills: int = 0
    links_checked: int = 0
    rules_checked: int = 0
    files_scanned: int = 0


@dataclass
class VerifyResult:
    root: Path
    stats: VerifyStats = field(default_factory=VerifyStats)
    explicit_skills: set[str] = field(default_factory=set)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def _load_rule_coverage_module(root: Path):
    script_path = root / "scripts" / "verify-rule-coverage.py"
    if not script_path.is_file():
        script_path = Path(__file__).resolve().parent / "verify-rule-coverage.py"
    spec = importlib.util.spec_from_file_location("milpa_verify_rule_coverage", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load verify-rule-coverage.py from {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _unquote_yaml_scalar(value: str) -> str:
    stripped = value.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in ("'", '"'):
        inner = stripped[1:-1]
        if stripped[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")
        else:
            inner = inner.replace("''", "'")
        return inner
    # Strip trailing inline YAML comment preceded by whitespace
    comment_match = re.search(r"\s+#.*$", stripped)
    if comment_match:
        stripped = stripped[: comment_match.start()].rstrip()
    return stripped


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str | None]:
    """Parse top-level YAML frontmatter keys using Python stdlib only."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "missing opening '---' frontmatter delimiter on line 1"

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, "missing closing '---' frontmatter delimiter"

    fm_lines = lines[1:end_idx]
    data: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw[0].isspace():
            return None, f"unexpected indentation at frontmatter line {i + 2}"
        if ":" not in raw:
            return None, f"invalid YAML mapping line at frontmatter line {i + 2}"

        key, rest = raw.split(":", 1)
        key = key.strip()
        if not key:
            return None, f"empty YAML key at frontmatter line {i + 2}"

        val = rest.strip()
        if val in (">", ">-", ">+", "|", "|-", "|+"):
            is_folded = val.startswith(">")
            block_lines: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if not nxt.strip():
                    block_lines.append("")
                    i += 1
                    continue
                if nxt[0].isspace():
                    block_lines.append(nxt.strip())
                    i += 1
                    continue
                break
            joined = " ".join(ln for ln in block_lines if ln) if is_folded else "\n".join(block_lines)
            data[key] = joined.strip()
            continue

        if val == "":
            nested_lines: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if not nxt.strip() or nxt[0].isspace():
                    nested_lines.append(nxt)
                    i += 1
                    continue
                break
            data[key] = "\n".join(nested_lines).strip()
            continue

        data[key] = _unquote_yaml_scalar(val)
        i += 1

    return data, None


# @enforces manifest-parity
def check_manifests(root: Path, result: VerifyResult) -> None:
    loaded: dict[str, dict[str, object]] = {}

    for rel in MANIFEST_PATHS:
        path = root / rel
        if not path.is_file():
            result.errors.append(f"[manifest-parity] Missing manifest: {rel}")
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            result.errors.append(f"[manifest-parity] Invalid JSON in {rel}: {exc}")
            continue
        if not isinstance(payload, dict):
            result.errors.append(f"[manifest-parity] Manifest root must be a JSON object: {rel}")
            continue
        loaded[rel] = payload
        result.stats.manifests_checked += 1

    required_shared = ("name", "version", "description", "license", "homepage", "repository")
    for rel, payload in loaded.items():
        for field_name in required_shared:
            val = payload.get(field_name)
            if not isinstance(val, str) or not val.strip():
                result.errors.append(
                    f"[manifest-parity] Manifest {rel} missing non-empty string '{field_name}'"
                )

        author = payload.get("author")
        if isinstance(author, dict):
            if not isinstance(author.get("name"), str) or not str(author.get("name")).strip():
                result.errors.append(
                    f"[manifest-parity] Manifest {rel} author.name must be a non-empty string"
                )
        elif not isinstance(author, str) or not author.strip():
            result.errors.append(
                f"[manifest-parity] Manifest {rel} missing valid 'author'"
            )

        version = payload.get("version")
        if isinstance(version, str) and not SEMVER_RE.match(version):
            result.errors.append(
                f"[manifest-parity] Manifest {rel} version '{version}' is not valid semver"
            )

    root_manifest = loaded.get("plugin.json")
    if root_manifest is not None:
        if not isinstance(root_manifest.get("$schema"), str) or not str(root_manifest["$schema"]).strip():
            result.errors.append("[manifest-parity] plugin.json missing '$schema'")
        keywords = root_manifest.get("keywords")
        if not isinstance(keywords, list) or not keywords or not all(isinstance(k, str) and k.strip() for k in keywords):
            result.errors.append("[manifest-parity] plugin.json must have a non-empty 'keywords' string list")

    claude_manifest = loaded.get(".claude-plugin/plugin.json")
    if claude_manifest is not None:
        if claude_manifest.get("skills") != "./skills/":
            result.errors.append(
                "[manifest-parity] .claude-plugin/plugin.json must declare \"skills\": \"./skills/\""
            )

    cursor_manifest = loaded.get(".cursor-plugin/plugin.json")
    if cursor_manifest is not None:
        if cursor_manifest.get("skills") != "./skills/":
            result.errors.append(
                "[manifest-parity] .cursor-plugin/plugin.json must declare \"skills\": \"./skills/\""
            )
        for cursor_field in ("displayName", "category"):
            val = cursor_manifest.get(cursor_field)
            if not isinstance(val, str) or not val.strip():
                result.errors.append(
                    f"[manifest-parity] .cursor-plugin/plugin.json missing '{cursor_field}'"
                )
        tags = cursor_manifest.get("tags")
        if not isinstance(tags, list) or not tags or not all(isinstance(t, str) and t.strip() for t in tags):
            result.errors.append(
                "[manifest-parity] .cursor-plugin/plugin.json must have a non-empty 'tags' string list"
            )

    if len(loaded) >= 2:
        parity_fields = ("name", "version", "license", "homepage", "repository")
        reference_rel = next(iter(loaded))
        reference = loaded[reference_rel]
        for field_name in parity_fields:
            ref_val = reference.get(field_name)
            for rel, payload in loaded.items():
                if payload.get(field_name) != ref_val:
                    result.errors.append(
                        f"[manifest-parity] Field '{field_name}' mismatch between "
                        f"{reference_rel} ({ref_val!r}) and {rel} ({payload.get(field_name)!r})"
                    )


# @enforces skill-frontmatter
# @enforces codex-policy-parity
def check_skills(root: Path, result: VerifyResult) -> None:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        result.errors.append("[skill-frontmatter] Missing 'skills/' directory")
        return

    skill_dirs = sorted(
        p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith(".")
    )
    if not skill_dirs:
        result.errors.append("[skill-frontmatter] No skill directories found under skills/")
        return

    for skill_dir in skill_dirs:
        rel_dir = f"skills/{skill_dir.name}"
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            result.errors.append(f"[skill-frontmatter] Missing {rel_dir}/SKILL.md")
            continue

        result.stats.skills_checked += 1
        try:
            text = skill_md.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            result.errors.append(f"[skill-frontmatter] Unable to read {rel_dir}/SKILL.md: {exc}")
            continue

        frontmatter, parse_err = parse_frontmatter(text)
        if parse_err is not None or frontmatter is None:
            result.errors.append(
                f"[skill-frontmatter] Invalid YAML frontmatter in {rel_dir}/SKILL.md: {parse_err}"
            )
            continue

        name = frontmatter.get("name", "")
        if not name:
            result.errors.append(
                f"[skill-frontmatter] Missing 'name' in {rel_dir}/SKILL.md frontmatter"
            )
        else:
            if not SKILL_NAME_RE.match(name):
                result.errors.append(
                    f"[skill-frontmatter] Invalid skill name '{name}' in {rel_dir}/SKILL.md "
                    f"(must be lowercase hyphenated)"
                )
            if name != skill_dir.name:
                result.errors.append(
                    f"[skill-frontmatter] Frontmatter name '{name}' does not match folder "
                    f"'{skill_dir.name}' in {rel_dir}/SKILL.md"
                )

        description = frontmatter.get("description", "")
        if not description.strip():
            result.errors.append(
                f"[skill-frontmatter] Missing non-empty 'description' in {rel_dir}/SKILL.md"
            )

        _check_invocation(skill_dir, frontmatter, result)


def _check_invocation(skill: Path, fields: dict[str, str], result: VerifyResult) -> None:
    """Use the same policy read for the skill check and the documentation inventory."""
    path = skill / "agents" / "openai.yaml"
    rel = f"skills/{skill.name}/agents/openai.yaml"
    flag = fields.get("disable-model-invocation", "false").strip().lower()
    if flag not in {"true", "false"}:
        result.errors.append(f"[codex-policy-parity] Invalid disable-model-invocation in {skill.name}")
        return
    if flag == "true":
        result.stats.codex_guarded_skills += 1
    elif not path.is_file():
        return

    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        result.errors.append(f"[codex-policy-parity] Unable to read {rel}: {exc}")
        return
    values = [
        match.group(1).lower()
        for line in content.splitlines()
        if (match := ALLOW_IMPLICIT_RE.match(line))
    ]
    if not content.strip() or len(values) > 1:
        result.errors.append(f"[codex-policy-parity] Empty or ambiguous policy in {rel}")
    elif values == ["false"]:
        result.explicit_skills.add(skill.name)
    elif flag == "true":
        result.errors.append(f"[codex-policy-parity] {rel} must set allow_implicit_invocation: false")


def _strip_fenced_blocks(lines: list[str]) -> list[tuple[int, str]]:
    """Return (1-based lineno, line) pairs excluding fenced code blocks."""
    kept: list[tuple[int, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for lineno, line in enumerate(lines, start=1):
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(2)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
            continue
        if not in_fence:
            kept.append((lineno, line))
    return kept


def _clean_link_target(raw: str) -> str:
    target = raw.strip()
    if target.startswith("<") and ">" in target:
        target = target[1 : target.index(">")].strip()
    else:
        # Strip optional title after whitespace: path "title"
        target = target.split()[0] if target.split() else ""
    return target


# @enforces markdown-links
def check_markdown_links(root: Path, result: VerifyResult) -> None:
    root_resolved = root.resolve()
    md_files: list[Path] = []
    for top in ("README.md", "AGENTS.md"):
        p = root_resolved / top
        if p.is_file():
            md_files.append(p)
        else:
            result.errors.append(f"[markdown-links] Required root markdown file missing: {top}")

    for sub in ("docs", "skills"):
        sub_dir = root_resolved / sub
        if sub_dir.is_dir():
            md_files.extend(sorted(sub_dir.rglob("*.md")))

    for md_file in md_files:
        rel_md = str(md_file.relative_to(root_resolved))
        try:
            lines = md_file.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as exc:
            result.errors.append(f"[markdown-links] Unable to read {rel_md}: {exc}")
            continue

        for lineno, line in _strip_fenced_blocks(lines):
            stripped_line = INLINE_CODE_RE.sub("", line)
            raw_targets: list[str] = [m.group(1) for m in MD_LINK_RE.finditer(stripped_line)]
            ref_match = MD_REF_LINK_RE.match(stripped_line)
            if ref_match:
                raw_targets.append(ref_match.group(1))

            for raw_target in raw_targets:
                dest = _clean_link_target(raw_target)
                if not dest or dest.startswith("#") or EXTERNAL_SCHEME_RE.match(dest):
                    continue

                path_part = unquote(dest.split("#", 1)[0].split("?", 1)[0]).strip()
                if not path_part:
                    continue

                result.stats.links_checked += 1
                if Path(path_part).is_absolute():
                    result.errors.append(
                        f"[markdown-links] Absolute filesystem link forbidden at {rel_md}:{lineno}: {dest}"
                    )
                    continue

                resolved = (md_file.parent / path_part).resolve()
                try:
                    resolved.relative_to(root_resolved)
                except ValueError:
                    result.errors.append(
                        f"[markdown-links] Relative link escapes repository root at {rel_md}:{lineno}: {dest}"
                    )
                    continue

                if not resolved.exists():
                    result.errors.append(
                        f"[markdown-links] Broken relative link at {rel_md}:{lineno}: {dest}"
                    )


def _is_binary_file(path: Path) -> bool:
    try:
        sample = path.read_bytes()[:8192]
    except OSError:
        return True
    return b"\x00" in sample


def _has_ban_context(lines: list[str], index: int) -> bool:
    start = max(0, index - 3)
    window = " ".join(lines[start : index + 1])
    return bool(BAN_CONTEXT_RE.search(window))


# @enforces no-private-leaks
def check_private_leaks(root: Path, result: VerifyResult) -> None:
    root_resolved = root.resolve()

    for path in sorted(root_resolved.rglob("*")):
        if any(part in SKIP_DIRS for part in path.relative_to(root_resolved).parts):
            continue
        if not path.is_file() or path.is_symlink() or _is_binary_file(path):
            continue

        rel = str(path.relative_to(root_resolved))
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue

        result.stats.files_scanned += 1
        _check_lines(lines, rel, path.suffix.lower() == ".md", result)


def _check_lines(lines: list[str], rel: str, is_md: bool, result: VerifyResult) -> None:
    for idx, line in enumerate(lines):
        lineno = idx + 1

        for pattern, label in ((UNIX_HOME_RE, "Unix home"), (WIN_HOME_RE, "Windows user")):
            for match in pattern.finditer(line):
                if is_md and match.group(1).lower() in PLACEHOLDER_USERS and _has_ban_context(lines, idx):
                    continue
                result.errors.append(
                    f"[no-private-leaks] Private {label} path at {rel}:{lineno}: {match.group(0)}"
                )

        for secret_name, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                result.errors.append(
                    f"[no-private-leaks] Potential {secret_name} at {rel}:{lineno}"
                )

        for attr_name, pattern in AI_ATTR_PATTERNS:
            if pattern.search(line):
                if is_md and _has_ban_context(lines, idx):
                    continue
                result.errors.append(
                    f"[no-private-leaks] Unauthorized {attr_name} at {rel}:{lineno}"
                )


def verify_repo(root: Path) -> VerifyResult:
    """Run the full milpa-stack verification suite against root."""
    root_resolved = root.resolve()
    result = VerifyResult(root=root_resolved)

    check_manifests(root_resolved, result)
    check_skills(root_resolved, result)
    check_markdown_links(root_resolved, result)

    rc_mod = _load_rule_coverage_module(root_resolved)
    rc_res = rc_mod.verify_rule_coverage(root_resolved, root_resolved / "AGENTS.md")
    result.stats.rules_checked = rc_res.total_rules
    result.errors.extend(rc_res.errors)

    check_private_leaks(root_resolved, result)
    check_seal_bundle_layout(root_resolved, result)
    check_codex_doc_parity(root_resolved, result)
    return result


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or f"git {args[0]} failed")
    return proc.stdout.strip()


def _fixture_repo(repo: Path) -> str:
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "seal-check@example.com")
    _git(repo, "config", "user.name", "Seal Check")
    _git(repo, "config", "commit.gpgsign", "false")
    (repo / "README.md").write_text("seed\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "Seed the fixture")
    return _git(repo, "rev-parse", "HEAD")


def _seal(root: Path, repo: Path, base: str, out: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(root / "scripts" / "seal-review.py"),
         "--repo", str(repo), "--base", base, "--out", str(out)],
        capture_output=True, text=True,
    )


def _check_bundle(repo: Path, bundle: Path, base: str) -> None:
    head = _git(repo, "rev-parse", "HEAD")
    commits = _git(repo, "rev-list", "--reverse", f"{base}..{head}").splitlines()
    width = max(2, len(str(len(commits))))
    expected = {
        f"{i:0{width}d}-{_git(repo, 'rev-parse', '--short=7', sha)}.patch"
        for i, sha in enumerate(commits, start=1)
    }
    if {p.name for p in (bundle / "diffs").iterdir()} != expected:
        raise RuntimeError("Expected one chronological patch per commit")

    required = {"REVIEW.md", "total.diff", "commits.txt", "verify-bundle.py"}
    required.update(f"diffs/{name}" for name in expected)
    for name in sorted(required | {"SHA256SUMS"}):
        if not (bundle / name).is_file():
            raise RuntimeError(f"Bundle missing {name}")
    review = (bundle / "REVIEW.md").read_text(encoding="utf-8")
    for needle in (base, head, "Commit count", "File stat", "verify-bundle.py --controls"):
        if needle not in review:
            raise RuntimeError(f"REVIEW.md missing {needle}")
    if b"GIT binary patch" not in (bundle / "total.diff").read_bytes():
        raise RuntimeError("The total diff lost the binary change")
    sums = (bundle / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    if {row.partition("  ")[2] for row in sums} != required or len(sums) != len(required):
        raise RuntimeError("SHA256SUMS must cover each review artifact exactly once")

    verified = subprocess.run(
        [sys.executable, "-B", "verify-bundle.py", "--controls"],
        cwd=bundle, capture_output=True, text=True,
    )
    if verified.returncode or "5/5 negative controls passed" not in verified.stdout:
        raise RuntimeError(verified.stderr.strip() or "The bundle controls did not run")


# @enforces seal-bundle-layout
def check_seal_bundle_layout(root: Path, result: VerifyResult) -> None:
    """Exercise the public commands, including text and binary patches."""
    try:
        with tempfile.TemporaryDirectory(prefix="milpa-seal-") as tmp:
            repo, bundle = Path(tmp) / "repo", Path(tmp) / "bundle"
            base = _fixture_repo(repo)
            for name, data in [("feature.txt", b"feature\n"), ("blob.bin", b"\x00\x01\x02")]:
                (repo / name).write_bytes(data)
                _git(repo, "add", name)
                _git(repo, "commit", "-m", f"Add {name}")
            sealed = _seal(root, repo, base, bundle)
            if sealed.returncode:
                raise RuntimeError(sealed.stderr.strip() or "seal-review.py failed")
            _check_bundle(repo, bundle, base)
    except (OSError, RuntimeError, UnicodeError) as exc:
        result.errors.append(f"[seal-bundle-layout] {exc}")


def _reject_empty_range(root: Path, tmp: Path) -> bool:
    repo, out = tmp / "single", tmp / "empty-bundle"
    head = _fixture_repo(repo)
    rejected = _seal(root, repo, head, out)
    if (
        rejected.returncode != 1
        or "0 commits" not in rejected.stderr
        or "Traceback" in rejected.stderr
        or out.exists()
    ):
        print("FAIL: expected a clean refusal of a zero-commit range", file=sys.stderr)
        return False
    print("CONTROL PASS: empty-range -> 0 commits rejected before writing a bundle")
    return True


# @enforces codex-doc-parity
def check_codex_doc_parity(root: Path, result: VerifyResult) -> None:
    """Require docs/harness/codex.md to list exactly the explicit-invocation skills."""
    expected = result.explicit_skills
    doc_path = root / "docs" / "harness" / "codex.md"
    if not doc_path.is_file():
        result.errors.append("[codex-doc-parity] Missing docs/harness/codex.md")
        return
    try:
        doc_text = doc_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        result.errors.append(f"[codex-doc-parity] Unable to read docs/harness/codex.md: {exc}")
        return

    prose = "\n".join(line for _, line in _strip_fenced_blocks(doc_text.splitlines()))
    links = re.findall(r"\]\(\.\./\.\./skills/([a-z0-9-]+)/agents/openai\.yaml\)", prose)
    documented = set(links)
    if len(links) != len(documented):
        result.errors.append("[codex-doc-parity] Duplicate explicit-invocation policy link")
    for name in sorted(expected - documented):
        result.errors.append(
            f"[codex-doc-parity] docs/harness/codex.md omits explicit-invocation skill '{name}'"
        )
    for name in sorted(documented - expected):
        result.errors.append(
            f"[codex-doc-parity] docs/harness/codex.md lists '{name}' but that skill "
            f"does not set allow_implicit_invocation: false"
        )


def _copy_repo(src: Path, dst: Path) -> None:
    def _ignore(_directory: str, names: list[str]) -> set[str]:
        return {name for name in names if name in SKIP_DIRS}

    shutil.copytree(src, dst, ignore=_ignore)


def _find_skill_dirs(root: Path) -> list[Path]:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(p for p in skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def _mutate_missing_frontmatter_name(work: Path) -> None:
    skill_dirs = _find_skill_dirs(work)
    if not skill_dirs:
        raise RuntimeError("No skill directory available for missing-frontmatter-name control")
    skill_md = skill_dirs[0] / "SKILL.md"
    lines = skill_md.read_text(encoding="utf-8").splitlines(keepends=True)
    new_lines = [ln for ln in lines if not ln.lstrip().startswith("name:")]
    skill_md.write_text("".join(new_lines), encoding="utf-8")


def _mutate_mismatched_openai_yaml(work: Path) -> None:
    skill_dirs = _find_skill_dirs(work)
    if not skill_dirs:
        raise RuntimeError("No skill directory available for mismatched-openai-yaml control")

    for skill_dir in skill_dirs:
        skill_md = skill_dir / "SKILL.md"
        fm, _ = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        if fm and fm.get("disable-model-invocation", "").strip().lower() == "true":
            openai_yaml = skill_dir / "agents" / "openai.yaml"
            text = openai_yaml.read_text(encoding="utf-8")
            mutated = re.sub(
                r"(allow_implicit_invocation\s*:\s*)false",
                r"\1true",
                text,
                count=1,
                flags=re.IGNORECASE,
            )
            if mutated == text:
                mutated = "policy:\n  allow_implicit_invocation: true\n"
            openai_yaml.write_text(mutated, encoding="utf-8")
            return

    # Fallback when no skill sets disable-model-invocation: true yet
    target = skill_dirs[0]
    skill_md = target / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8")
    mutated = text.replace("---\n", "---\ndisable-model-invocation: true\n", 1)
    skill_md.write_text(mutated, encoding="utf-8")
    openai_yaml = target / "agents" / "openai.yaml"
    if openai_yaml.is_file():
        openai_yaml.unlink()


def _mutate_broken_relative_link(work: Path) -> None:
    readme = work / "README.md"
    with readme.open("a", encoding="utf-8") as fh:
        fh.write("\nSee [broken control target](docs/does-not-exist-control.md).\n")


def _mutate_invalid_json_manifest(work: Path) -> None:
    (work / "plugin.json").write_text('{"name": "milpa-stack", invalid-json}\n', encoding="utf-8")


def _mutate_manifest_version_drift(work: Path) -> None:
    claude_path = work / ".claude-plugin" / "plugin.json"
    payload = json.loads(claude_path.read_text(encoding="utf-8"))
    payload["version"] = "9.9.9"
    claude_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _mutate_untagged_agents_rule(work: Path) -> None:
    agents = work / "AGENTS.md"
    with agents.open("a", encoding="utf-8") as fh:
        fh.write("\n- Always write clean and maintainable code.\n")


def _mutate_untagged_standalone_directive(work: Path) -> None:
    agents = work / "AGENTS.md"
    with agents.open("a", encoding="utf-8") as fh:
        fh.write("\nContributors must run the verifier before merging.\n")


def _mutate_expired_exception(work: Path) -> None:
    path = work / "AGENTS.md"
    rule = "- Exceptions must end. [prose: seeded control | on: 2000-01-01 | ttl: 1d]\n"
    path.write_text(path.read_text(encoding="utf-8") + rule, encoding="utf-8")


def _mutate_agents_table_row(work: Path) -> None:
    agents = work / "AGENTS.md"
    with agents.open("a", encoding="utf-8") as fh:
        fh.write("\n| Rule | Enforcement |\n| --- | --- |\n| Hidden table | Untracked |\n")


def _mutate_private_path_leak(work: Path) -> None:
    doctrine = work / "docs" / "doctrine.md"
    leak_path = "".join(["/", "home", "/privateuser/workspace/secret.env"])
    with doctrine.open("a", encoding="utf-8") as fh:
        fh.write(f"\nWorkspace note: see {leak_path}\n")


def _mutate_ai_attribution_leak(work: Path) -> None:
    doctrine = work / "docs" / "doctrine.md"
    trailer = "".join(["Co-Authored", "-By: Claude <noreply", "@anthropic.com>"])
    with doctrine.open("a", encoding="utf-8") as fh:
        fh.write(f"\n{trailer}\n")


def _mutate_codex_doc_omits_skill(work: Path) -> None:
    path = work / "docs" / "harness" / "codex.md"
    text = path.read_text(encoding="utf-8")
    needle = "../../skills/sealed-review/agents/openai.yaml"
    if needle not in text:
        raise RuntimeError("codex.md does not link sealed-review for the parity control")
    path.write_text(text.replace(needle, "../../skills/sealed-review/SKILL.md", 1), encoding="utf-8")


def _mutate_seal_omits_review(work: Path) -> None:
    path = work / "scripts" / "seal-review.py"
    text = path.read_text(encoding="utf-8")
    needle = 'REVIEW_FILENAME = "REVIEW.md"'
    if needle not in text:
        raise RuntimeError("seal-review.py is missing REVIEW_FILENAME for the layout control")
    path.write_text(
        text.replace(needle, 'REVIEW_FILENAME = "REVIEW-OMITTED.md"', 1),
        encoding="utf-8",
    )


def _shared_gate_controls(root: Path, work: Path) -> bool:
    """Run the CLI with a gate whose claims are split across two documents."""
    work.mkdir()
    gate = work / "check.py"
    markers = "# @enforces first\n# @enforces second\n"
    gate.write_text(markers, encoding="utf-8")
    (work / "AGENTS.md").write_text(
        "## Rules\n- Check the first rule. [gate: check.py#first]\n", encoding="utf-8"
    )
    (work / "CLAUDE.md").write_text(
        "## Rules\nYou must check the second rule. [gate: ./check.py#second]\n", encoding="utf-8"
    )
    command = [
        sys.executable, "-B", str(root / "scripts" / "verify-rule-coverage.py"),
        "--root", str(work), "--files", "AGENTS.md", "CLAUDE.md",
    ]
    ok = subprocess.run(command, capture_output=True, text=True)
    if ok.returncode or "2 rule files verified" not in ok.stdout:
        print(f"FAIL: shared gate claims were rejected: {ok.stderr}", file=sys.stderr)
        return False
    print("CONTROL PASS: shared-gate-claims -> both rule files accepted")

    gate.write_text(markers + "# @enforces orphan\n", encoding="utf-8")
    bad = subprocess.run(command, capture_output=True, text=True)
    gap = "Reverse coverage gap: '@enforces orphan' in check.py"
    if bad.returncode != 1 or gap not in bad.stderr or bad.stderr.count("[rule-coverage]") != 1:
        print(f"FAIL: expected only the unclaimed shared marker: {bad.stderr}", file=sys.stderr)
        return False
    print("CONTROL PASS: orphan-shared-marker -> unclaimed marker rejected once")
    return True


# @enforces negative-controls
def run_negative_controls(root: Path) -> int:
    baseline = verify_repo(root)
    if not baseline.ok:
        print(
            f"FAIL: baseline verification failed ({len(baseline.errors)} error(s)); "
            f"refusing to run negative controls on a red baseline.",
            file=sys.stderr,
        )
        for err in baseline.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    controls = [
        ("missing-frontmatter-name", _mutate_missing_frontmatter_name, "[skill-frontmatter]"),
        ("mismatched-openai-yaml", _mutate_mismatched_openai_yaml, "[codex-policy-parity]"),
        ("broken-relative-link", _mutate_broken_relative_link, "[markdown-links]"),
        ("invalid-json-manifest", _mutate_invalid_json_manifest, "[manifest-parity]"),
        ("manifest-version-drift", _mutate_manifest_version_drift, "[manifest-parity]"),
        ("untagged-agents-rule", _mutate_untagged_agents_rule, "[rule-coverage]"),
        ("untagged-standalone-directive", _mutate_untagged_standalone_directive, "[rule-coverage]"),
        ("codex-doc-omits-skill", _mutate_codex_doc_omits_skill, "[codex-doc-parity]"),
        ("seal-omits-review", _mutate_seal_omits_review, "[seal-bundle-layout]"),
        ("expired-exception", _mutate_expired_exception, "[rule-coverage] Expired exception"),
        ("agents-table-row", _mutate_agents_table_row, "[rule-coverage]"),
        ("private-path-leak", _mutate_private_path_leak, "[no-private-leaks]"),
        ("ai-attribution-leak", _mutate_ai_attribution_leak, "[no-private-leaks]"),
    ]

    passed_controls = 0
    with tempfile.TemporaryDirectory(prefix="milpa-stack-controls-") as tmp:
        tmp_root = Path(tmp)
        if not _shared_gate_controls(root.resolve(), tmp_root / "shared-gate"):
            return 1
        if not _reject_empty_range(root.resolve(), tmp_root):
            return 1
        passed_controls += 3
        clean_snapshot = tmp_root / "clean"
        _copy_repo(root, clean_snapshot)

        for control_name, mutator, expected_tag in controls:
            work = tmp_root / f"ctrl-{control_name}"
            shutil.copytree(clean_snapshot, work)
            mutator(work)
            res = verify_repo(work)
            matching = [err for err in res.errors if expected_tag in err]
            if not matching:
                print(
                    f"FAIL: negative control '{control_name}' was NOT rejected with {expected_tag} "
                    f"(observed errors: {res.errors})",
                    file=sys.stderr,
                )
                return 1
            passed_controls += 1
            print(f"CONTROL PASS: {control_name:<26} -> {matching[0]}")

    s = baseline.stats
    print(
        f"PASS: baseline verified "
        f"(manifests={s.manifests_checked}, skills={s.skills_checked}, "
        f"codex_guarded={s.codex_guarded_skills}, links={s.links_checked}, "
        f"rules={s.rules_checked}, files_scanned={s.files_scanned}) + "
        f"controls={passed_controls}/{len(controls) + 3}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Self-verify milpa-stack manifests, skills, links, rule coverage, and hygiene."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Path to the milpa-stack repository root.",
    )
    parser.add_argument(
        "--controls",
        action="store_true",
        help="Run single-fault negative controls in a disposable temp copy after baseline passes.",
    )
    args = parser.parse_args(argv)

    if args.controls:
        return run_negative_controls(args.root)

    res = verify_repo(args.root)
    if res.ok:
        s = res.stats
        print(
            f"PASS: milpa-stack verified "
            f"(manifests={s.manifests_checked}, skills={s.skills_checked}, "
            f"codex_guarded={s.codex_guarded_skills}, links={s.links_checked}, "
            f"rules={s.rules_checked}, files_scanned={s.files_scanned})"
        )
        return 0

    print(f"FAIL: milpa-stack verification failed ({len(res.errors)} error(s))", file=sys.stderr)
    for err in res.errors:
        print(f"  - {err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
