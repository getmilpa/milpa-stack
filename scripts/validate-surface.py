#!/usr/bin/env python3
"""Validate milpa-stack surface discipline.

INV checks for harness, tooling, budget, routing, and script machinery:
  - AGENTS.md stays within a configurable line and byte budget
  - every skills/<name>/SKILL.md has valid frontmatter and is referenced by
    the milpa-mode router and by skill manifests that declare a skills path
  - every Python script under scripts/ compiles, and every script path
    referenced from skills/ or docs/ exists
  - Git hooks are executable and hook scripts and local references are checked
  - zero private workstation paths and zero secret-token patterns

--controls runs single-fault negative controls in an isolated temp copy
and writes nothing to the live working tree.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
import shlex
import subprocess
import re
import shutil
import sys
import tempfile

# Frozen AGENTS.md text budget. The committed file must fit. Raising either
# limit requires a reviewed change. CLI flags can only tighten the caps.
MAX_AGENTS_LINES = 39
MAX_AGENTS_BYTES = 5123

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})")
SCRIPT_REF_RE = re.compile(
    r"(?:^|[^A-Za-z0-9_-])((?:\.\./)*scripts/[A-Za-z0-9_.-]+\.(?:py|sh))\b"
)
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MANIFEST_PATHS = (
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".cursor-plugin/plugin.json",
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
BAN_CONTEXT_RE = re.compile(
    r"\b(?:ban|forbid|forbidden|never|zero|prohibit|reject|strip|disallow|"
    r"not allowed|must not|do not|don't|bad|wrong|anti-pattern|remove|detect|scan|leak)\b",
    re.IGNORECASE,
)
SKIP_DIRS = {".git", "__pycache__", ".tmp", ".review-bundle", "node_modules"}


@dataclass
class SurfaceResult:
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _unquote(value: str) -> str:
    stripped = value.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in ("'", '"'):
        return stripped[1:-1]
    return stripped


def _frontmatter(text: str) -> dict[str, str] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = index
            break
    if end is None:
        return None
    data: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" not in line or line[:1].isspace():
            continue
        key, rest = line.split(":", 1)
        data[key.strip()] = _unquote(rest)
    return data


def _strip_fenced_lines(text: str) -> list[tuple[int, str]]:
    kept: list[tuple[int, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for lineno, line in enumerate(text.splitlines(), start=1):
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(2)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
            continue
        if not in_fence:
            kept.append((lineno, line))
    return kept


def _has_ban_context(lines: list[str], index: int) -> bool:
    start = max(0, index - 3)
    window = " ".join(lines[start : index + 1])
    return bool(BAN_CONTEXT_RE.search(window))


# @enforces agents-budget
def check_agents_budget(root: Path, result: SurfaceResult, max_lines: int, max_bytes: int) -> None:
    path = root / "AGENTS.md"
    if not path.is_file():
        result.errors.append("[agents-budget] Missing AGENTS.md")
        return
    try:
        raw = path.read_bytes()
        line_count = len(raw.decode("utf-8").splitlines())
    except (OSError, UnicodeDecodeError) as exc:
        result.errors.append(f"[agents-budget] Unreadable AGENTS.md: {exc}")
        return
    max_lines = min(MAX_AGENTS_LINES, max_lines)
    max_bytes = min(MAX_AGENTS_BYTES, max_bytes)
    if line_count > max_lines:
        result.errors.append(
            f"[agents-budget] AGENTS.md has {line_count} lines, above the cap of {max_lines}"
        )
    if len(raw) > max_bytes:
        result.errors.append(
            f"[agents-budget] AGENTS.md has {len(raw)} bytes, above the cap of {max_bytes}"
        )


# @enforces orphan-skills
def check_orphan_skills(root: Path, result: SurfaceResult) -> None:
    skills_dir = root / "skills"
    router = skills_dir / "milpa-mode" / "SKILL.md"
    if not skills_dir.is_dir():
        result.errors.append("[orphan-skills] Missing skills/ directory")
        return
    if not router.is_file():
        result.errors.append("[orphan-skills] Missing skills/milpa-mode/SKILL.md router")
        return
    try:
        router_text = router.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        result.errors.append(f"[orphan-skills] Unable to read milpa-mode router: {exc}")
        return

    links = set()
    for _, line in _strip_fenced_lines(router_text):
        links.update(re.findall(r"\]\((?:\.\./|skills/)([a-z0-9-]+)/SKILL\.md\)", line))

    skill_dirs = sorted(
        path for path in skills_dir.iterdir() if path.is_dir() and not path.name.startswith(".")
    )
    for skill_dir in skill_dirs:
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            result.errors.append(f"[orphan-skills] Missing skills/{skill_dir.name}/SKILL.md")
            continue
        try:
            text = skill_md.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            result.errors.append(
                f"[orphan-skills] Unable to read skills/{skill_dir.name}/SKILL.md: {exc}"
            )
            continue
        fields = _frontmatter(text)
        if fields is None:
            result.errors.append(
                f"[orphan-skills] Invalid frontmatter in skills/{skill_dir.name}/SKILL.md"
            )
            continue
        name = fields.get("name", "")
        description = fields.get("description", "")
        if not SKILL_NAME_RE.match(name) or name != skill_dir.name or not description.strip():
            result.errors.append(
                f"[orphan-skills] skills/{skill_dir.name}/SKILL.md needs a matching "
                f"hyphenated name and a non-empty description"
            )
        if skill_dir.name == "milpa-mode":
            continue
        if skill_dir.name not in links:
            result.errors.append(
                f"[orphan-skills] Skill '{skill_dir.name}' is not referenced by "
                f"skills/milpa-mode/SKILL.md"
            )

    for rel in MANIFEST_PATHS:
        manifest = root / rel
        if not manifest.is_file():
            continue
        try:
            payload = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            result.errors.append(f"[orphan-skills] Unable to read manifest {rel}: {exc}")
            continue
        if not isinstance(payload, dict) or "skills" not in payload:
            continue
        if payload.get("skills") != "./skills/":
            result.errors.append(
                f"[orphan-skills] Manifest {rel} must declare \"skills\": \"./skills/\" "
                f"so every skill directory is packaged"
            )


# @enforces script-surface
def check_script_surface(root: Path, result: SurfaceResult) -> None:
    scripts_dir = root / "scripts"
    if not scripts_dir.is_dir():
        result.errors.append("[script-surface] Missing scripts/ directory")
        return

    for path in sorted(scripts_dir.rglob("*")):
        rel = path.relative_to(root)
        if path.suffix not in {".py", ".sh", ".bash"} or SKIP_DIRS.intersection(rel.parts):
            continue
        try:
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError("expected a regular file inside scripts/")
            _syntax(path, str(rel))
        except (SyntaxError, ValueError, OSError) as exc:
            result.errors.append(f"[script-surface] {rel} failed to compile: {exc}")

    md_files: list[Path] = []
    for sub in ("skills", "docs"):
        sub_dir = root / sub
        if sub_dir.is_dir():
            md_files.extend(sorted(sub_dir.rglob("*.md")))

    root_resolved = root.resolve()
    for md_file in md_files:
        rel_md = str(md_file.relative_to(root_resolved))
        try:
            text = md_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            result.errors.append(f"[script-surface] Unable to read {rel_md}: {exc}")
            continue
        for lineno, line in _strip_fenced_lines(text):
            for match in SCRIPT_REF_RE.finditer(line):
                raw = match.group(1)
                if raw.startswith("scripts/"):
                    candidate = (root_resolved / raw).resolve()
                else:
                    candidate = (md_file.parent / raw).resolve()
                try:
                    candidate.relative_to(root_resolved)
                except ValueError:
                    result.errors.append(
                        f"[script-surface] Script path escapes the repository at {rel_md}:{lineno}: {raw}"
                    )
                    continue
                if not candidate.is_file():
                    result.errors.append(
                        f"[script-surface] Referenced script does not exist at {rel_md}:{lineno}: {raw}"
                    )


def _syntax(path: Path, relative: str) -> None:
    """Parse source only. Never run a checked-in hook to decide whether it is valid."""
    data = path.read_bytes()
    first = data.partition(b"\n")[0]
    if path.suffix == ".py" or (first.startswith(b"#!") and b"python" in first):
        compile(data, relative, "exec")
        return
    shell_line = first.startswith(b"#!") and re.search(rb"(?:/|\s)(?:ba)?sh(?:\s|$)", first)
    if path.suffix in {".sh", ".bash"} or shell_line:
        shell = "sh" if re.search(rb"(?:/|\s)sh(?:\s|$)", first) else "bash"
        checked = subprocess.run(
            [shell, "-n"], input=data, capture_output=True, env={"PATH": "/usr/bin:/bin"}
        )
        if checked.returncode:
            raise ValueError(checked.stderr.decode("utf-8", errors="replace").strip())


def _hook_script(root: Path, path: Path, *, executable: bool) -> None:
    if not path.resolve().is_relative_to(root) or not path.is_file() or path.is_symlink():
        raise ValueError(f"missing or external script: {path.relative_to(root)}")
    if executable:
        if not path.stat().st_mode & 0o111:
            raise ValueError("hook is not executable")
        first = path.read_bytes().partition(b"\n")[0]
        if not re.match(rb"^#!\s*/\S+", first):
            raise ValueError("missing interpreter line")
    _syntax(path, str(path.relative_to(root)))


def _hook_commands(entries: object):
    if not isinstance(entries, list):
        raise ValueError("expected a list of hooks for each event")
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("expected a hook object")
        if "hooks" in entry:
            yield from _hook_commands(entry["hooks"])
        elif entry.get("type", "command") == "command":
            command = entry.get("command")
            if not isinstance(command, str) or not command.strip():
                raise ValueError("missing hook command")
            yield shlex.split(command)


def _hook_config(root: Path, path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("hooks"), dict):
        raise ValueError("missing hooks mapping")
    for entries in data["hooks"].values():
        for argv in _hook_commands(entries):
            for i, arg in enumerate(argv):
                local = arg.removeprefix("${CLAUDE_PLUGIN_ROOT}/").removeprefix("$CLAUDE_PLUGIN_ROOT/")
                if local.startswith(("./", "../", "hooks/", "scripts/", ".claude/", ".cursor/")):
                    _hook_script(root, root / local, executable=i == 0)
                    break


# @enforces hook-surface
def check_hooks(root: Path, result: SurfaceResult) -> None:
    """Validate optional tracked hooks without inspecting the developer's .git directory."""
    for folder in (".githooks", "hooks", ".claude/hooks", ".cursor/hooks"):
        base = root / folder
        if base.is_symlink() or (base.exists() and not base.is_dir()):
            result.errors.append(f"[hook-surface] Invalid hook directory: {folder}")
            continue
        for path in sorted(base.rglob("*")):
            if path.is_dir() or path.name.startswith(".") or path.suffix in {".md", ".sample", ".json"}:
                continue
            try:
                _hook_script(root, path, executable=folder == ".githooks" and path.parent == base)
            except (OSError, SyntaxError, ValueError) as exc:
                result.errors.append(f"[hook-surface] {path.relative_to(root)}: {exc}")
    for rel in ("hooks/hooks.json", ".claude/hooks.json", ".cursor/hooks.json"):
        path = root / rel
        if not path.exists() and not path.is_symlink():
            continue
        try:
            if path.is_symlink() or not path.resolve().is_relative_to(root):
                raise ValueError("expected a local hook configuration")
            _hook_config(root, path)
        except (OSError, SyntaxError, ValueError) as exc:
            result.errors.append(f"[hook-surface] {rel}: {exc}")


# @enforces surface-leaks
def check_surface_leaks(root: Path, result: SurfaceResult) -> None:
    root_resolved = root.resolve()
    for path in sorted(root_resolved.rglob("*")):
        if any(part in SKIP_DIRS for part in path.relative_to(root_resolved).parts):
            continue
        if not path.is_file() or path.is_symlink():
            continue
        try:
            sample = path.read_bytes()[:8192]
        except OSError:
            continue
        if b"\x00" in sample:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        rel = str(path.relative_to(root_resolved))
        is_md = path.suffix.lower() == ".md"
        for index, line in enumerate(lines):
            lineno = index + 1
            for match in UNIX_HOME_RE.finditer(line):
                username = match.group(1)
                if is_md and username.lower() in PLACEHOLDER_USERS and _has_ban_context(lines, index):
                    continue
                result.errors.append(
                    f"[surface-leaks] Private Unix home path at {rel}:{lineno}: {match.group(0)}"
                )
            for match in WIN_HOME_RE.finditer(line):
                username = match.group(1)
                if is_md and username.lower() in PLACEHOLDER_USERS and _has_ban_context(lines, index):
                    continue
                result.errors.append(
                    f"[surface-leaks] Private Windows user path at {rel}:{lineno}: {match.group(0)}"
                )
            for secret_name, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    result.errors.append(
                        f"[surface-leaks] Potential {secret_name} at {rel}:{lineno}"
                    )


def validate_surface(
    root: Path,
    *,
    max_lines: int = MAX_AGENTS_LINES,
    max_bytes: int = MAX_AGENTS_BYTES,
) -> SurfaceResult:
    result = SurfaceResult()
    root_resolved = root.resolve()
    check_agents_budget(root_resolved, result, max_lines, max_bytes)
    check_orphan_skills(root_resolved, result)
    check_script_surface(root_resolved, result)
    check_hooks(root_resolved, result)
    check_surface_leaks(root_resolved, result)
    return result


def _copy_repo(src: Path, dst: Path) -> None:
    def _ignore(_directory: str, names: list[str]) -> set[str]:
        return {name for name in names if name in SKIP_DIRS}

    shutil.copytree(src, dst, ignore=_ignore)


def _mutate_agents_budget(work: Path) -> None:
    (work / "AGENTS.md").write_text("x\n" * (MAX_AGENTS_LINES + 1), encoding="utf-8")


def _mutate_agent_bytes(work: Path) -> None:
    (work / "AGENTS.md").write_bytes(b"x" * (MAX_AGENTS_BYTES + 1))


def _mutate_hook_syntax(work: Path) -> None:
    path = work / ".githooks" / "pre-commit"
    path.parent.mkdir(exist_ok=True)
    path.write_text("#!/bin/sh\nif true; then\n", encoding="utf-8")
    path.chmod(0o755)


def _mutate_hook_mode(work: Path) -> None:
    path = work / ".githooks" / "pre-push"
    path.parent.mkdir(exist_ok=True)
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    path.chmod(0o644)


def _mutate_hook_json(work: Path) -> None:
    path = work / "hooks" / "hooks.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text('{"hooks": []}', encoding="utf-8")


def _mutate_hook_reference(work: Path) -> None:
    path = work / "hooks" / "hooks.json"
    path.parent.mkdir(exist_ok=True)
    action = {"command": "python3 hooks/missing-check.py"}
    path.write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [action]}]}}), encoding="utf-8")


def _mutate_orphan_skill(work: Path) -> None:
    skill_dir = work / "skills" / "orphan-skill"
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: orphan-skill\n"
        "description: Temporary control skill that the router does not reference.\n"
        "---\n"
        "\n"
        "# Orphan Skill\n",
        encoding="utf-8",
    )


def _mutate_script_syntax(work: Path) -> None:
    path = work / "scripts" / "seal-review.py"
    with path.open("a", encoding="utf-8") as fh:
        fh.write("\nthis is not valid python (\n")


def _mutate_missing_script_ref(work: Path) -> None:
    doc = work / "docs" / "doctrine.md"
    with doc.open("a", encoding="utf-8") as fh:
        fh.write("\nSee scripts/missing-surface-check.py for the control fixture.\n")


def _mutate_surface_leak(work: Path) -> None:
    doc = work / "docs" / "doctrine.md"
    leak = "".join(["/", "home", "/privateuser/workspace/token.txt"])
    with doc.open("a", encoding="utf-8") as fh:
        fh.write(f"\nWorkspace note: see {leak}\n")


# @enforces surface-controls
def run_negative_controls(root: Path, max_lines: int, max_bytes: int) -> int:
    baseline = validate_surface(root, max_lines=max_lines, max_bytes=max_bytes)
    if not baseline.ok:
        print(
            f"FAIL: baseline surface validation failed ({len(baseline.errors)} error(s)); "
            "refusing to run negative controls on a red baseline.",
            file=sys.stderr,
        )
        for err in baseline.errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    controls = [
        ("agents-budget-overflow", _mutate_agents_budget, "[agents-budget]"),
        ("agents-byte-overflow", _mutate_agent_bytes, "[agents-budget]"),
        ("hook-config", _mutate_hook_json, "[hook-surface]"),
        ("hook-syntax", _mutate_hook_syntax, "[hook-surface]"),
        ("hook-executable", _mutate_hook_mode, "[hook-surface]"),
        ("missing-hook-script", _mutate_hook_reference, "[hook-surface]"),
        ("orphan-skill", _mutate_orphan_skill, "[orphan-skills]"),
        ("script-syntax-error", _mutate_script_syntax, "[script-surface]"),
        ("missing-script-ref", _mutate_missing_script_ref, "[script-surface]"),
        ("surface-private-path", _mutate_surface_leak, "[surface-leaks]"),
    ]

    passed = 0
    with tempfile.TemporaryDirectory(prefix="milpa-surface-controls-") as tmp:
        tmp_root = Path(tmp)
        clean = tmp_root / "clean"
        _copy_repo(root, clean)
        for name, mutator, expected in controls:
            work = tmp_root / f"ctrl-{name}"
            shutil.copytree(clean, work)
            mutator(work)
            result = validate_surface(work, max_lines=max_lines, max_bytes=max_bytes)
            matching = [err for err in result.errors if expected in err]
            if not matching:
                print(
                    f"FAIL: negative control '{name}' was NOT rejected with {expected} "
                    f"(observed errors: {result.errors})",
                    file=sys.stderr,
                )
                return 1
            passed += 1
            print(f"CONTROL PASS: {name:<24} -> {matching[0]}")

    print(f"PASS: surface validated + controls={passed}/{len(controls)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate AGENTS.md budget, skill routing, script surface, and leak hygiene."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root.",
    )
    parser.add_argument(
        "--max-agents-lines",
        type=int,
        default=MAX_AGENTS_LINES,
        help=f"Maximum AGENTS.md line count (default: {MAX_AGENTS_LINES}).",
    )
    parser.add_argument(
        "--max-agents-bytes",
        type=int,
        default=MAX_AGENTS_BYTES,
        help=f"Maximum AGENTS.md byte count (default: {MAX_AGENTS_BYTES}).",
    )
    parser.add_argument(
        "--controls",
        action="store_true",
        help="Run single-fault negative controls in an isolated temp copy.",
    )
    args = parser.parse_args(argv)

    if args.max_agents_lines > MAX_AGENTS_LINES or args.max_agents_bytes > MAX_AGENTS_BYTES:
        parser.error("AGENTS.md budget flags can only lower the frozen limits")
    if args.controls:
        return run_negative_controls(args.root, args.max_agents_lines, args.max_agents_bytes)

    result = validate_surface(
        args.root,
        max_lines=args.max_agents_lines,
        max_bytes=args.max_agents_bytes,
    )
    if result.ok:
        print("PASS: surface discipline validated")
        return 0
    print(f"FAIL: surface validation failed ({len(result.errors)} error(s))", file=sys.stderr)
    for err in result.errors:
        print(f"  - {err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
