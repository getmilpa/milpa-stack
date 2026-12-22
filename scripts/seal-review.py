#!/usr/bin/env python3
"""Seal a local git branch range into a verifiable review bundle.

Writes into --out:
  - REVIEW.md         Structured summary of repo, base/head SHAs, commit count,
                      file stat, and verification commands
  - diffs/<nn>-<short-sha>.patch
                      One binary-safe patch per commit, chronological order
  - total.diff        Exact binary-safe diff for merge-base(base, head)..head
  - commits.txt       Exact commit metadata and log for the sealed range
  - verify-bundle.py  Standalone verifier (checksums, leak/attribution scan, --controls)
  - SHA256SUMS        SHA-256 manifest covering every bundle artifact
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys


REVIEW_FILENAME = "REVIEW.md"

VERIFY_BUNDLE_TEMPLATE = r'''#!/usr/bin/env python3
"""Standalone verifier for a sealed milpa-stack review bundle.

Verifies:
  1. SHA256SUMS integrity for every listed artifact, including REVIEW.md,
     diffs/*.patch, total.diff, commits.txt, and verify-bundle.py.
  2. Zero private workstation home paths, secrets, or unauthorized AI attribution
     in commits.txt, REVIEW.md, diffs/*.patch, and total.diff.
  3. Per-commit patch names match commit_count and the chronological commit list.
  4. Optional --controls mode injecting single-fault negative controls in a temp copy.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
import shutil
import sys
import tempfile

CHECKSUM_LINE_RE = re.compile(r"^([0-9a-f]{64})  (.+)$")
REQUIRED_FILES = ("REVIEW.md", "commits.txt", "total.diff", "verify-bundle.py")
PATCH_NAME_RE = re.compile(r"^(\d+)-([0-9a-f]{7,40})\.patch$")
COMMIT_SHA_RE = re.compile(r"^commit ([0-9a-f]{40})$")
COMMIT_COUNT_RE = re.compile(r"^commit_count:\s*(\d+)\s*$")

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
        "AI noreply address",
        re.compile(r"noreply@(?:anthropic|openai)\.com", re.IGNORECASE),
    ),
]

BAN_CONTEXT_RE = re.compile(
    r"\b(?:ban|forbid|forbidden|never|zero|prohibit|reject|strip|disallow|"
    r"not allowed|must not|do not|don't|bad|wrong|anti-pattern|remove|detect|scan|leak)\b",
    re.IGNORECASE,
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _has_ban_context(lines: list[str], index: int) -> bool:
    start = max(0, index - 3)
    window = " ".join(lines[start : index + 1])
    return bool(BAN_CONTEXT_RE.search(window))


def _scan_line(
    line: str,
    context_lines: list[str],
    index: int,
    label: str,
    is_markdown: bool,
) -> list[str]:
    findings: list[str] = []

    for match in UNIX_HOME_RE.finditer(line):
        username = match.group(1)
        if is_markdown and username.lower() in PLACEHOLDER_USERS and _has_ban_context(context_lines, index):
            continue
        findings.append(f"[leak] Private Unix home path at {label}: {match.group(0)}")

    for match in WIN_HOME_RE.finditer(line):
        username = match.group(1)
        if is_markdown and username.lower() in PLACEHOLDER_USERS and _has_ban_context(context_lines, index):
            continue
        findings.append(f"[leak] Private Windows user path at {label}: {match.group(0)}")

    for secret_name, pattern in SECRET_PATTERNS:
        if pattern.search(line):
            findings.append(f"[secret] Potential {secret_name} at {label}")

    for attr_name, pattern in AI_ATTR_PATTERNS:
        if pattern.search(line):
            if is_markdown and _has_ban_context(context_lines, index):
                continue
            findings.append(f"[attribution] Forbidden {attr_name} at {label}")

    return findings


def _scan_text_file(path: Path, label_prefix: str, is_markdown: bool) -> list[str]:
    errors: list[str] = []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for idx, line in enumerate(lines):
        errors.extend(
            _scan_line(
                line=line,
                context_lines=lines,
                index=idx,
                label=f"{label_prefix}:{idx + 1}",
                is_markdown=is_markdown,
            )
        )
    return errors


def _scan_diff_file(path: Path, label_prefix: str) -> list[str]:
    errors: list[str] = []
    diff_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    current_file = ""
    added_buffer: list[str] = []
    for lineno, line in enumerate(diff_lines, start=1):
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
            added_buffer = []
            continue
        if line.startswith("+++ "):
            current_file = ""
            added_buffer = []
            continue
        if line.startswith("+"):
            added_content = line[1:]
            added_buffer.append(added_content)
            is_md = current_file.lower().endswith(".md")
            errors.extend(
                _scan_line(
                    line=added_content,
                    context_lines=added_buffer,
                    index=len(added_buffer) - 1,
                    label=f"{label_prefix}:{lineno} ({current_file or 'unknown'})",
                    is_markdown=is_md,
                )
            )
    return errors


def _listed_patch_names(root: Path) -> list[str]:
    diffs_dir = root / "diffs"
    if not diffs_dir.is_dir():
        return []
    names = [f"diffs/{path.name}" for path in diffs_dir.iterdir() if path.is_file() and path.suffix == ".patch"]
    return sorted(names)


def _bundle_artifact_names(root: Path) -> list[str]:
    names = list(REQUIRED_FILES)
    names.extend(_listed_patch_names(root))
    return names


def _check_patch_parity(root: Path, commits_text: str) -> list[str]:
    errors: list[str] = []
    commit_count: int | None = None
    commit_shas: list[str] = []
    for line in commits_text.splitlines():
        count_match = COMMIT_COUNT_RE.match(line)
        if count_match and commit_count is None:
            commit_count = int(count_match.group(1))
        sha_match = COMMIT_SHA_RE.match(line)
        if sha_match:
            commit_shas.append(sha_match.group(1))

    if commit_count is None:
        errors.append("[layout] commits.txt is missing a commit_count header")
        return errors

    if len(commit_shas) != commit_count:
        errors.append(
            f"[layout] commits.txt lists {len(commit_shas)} commit SHA(s) "
            f"but commit_count is {commit_count}"
        )

    patches: list[tuple[int, str, Path]] = []
    diffs_dir = root / "diffs"
    if commit_count > 0 and not diffs_dir.is_dir():
        errors.append("[layout] Missing diffs/ directory for sealed commits")
        return errors

    if diffs_dir.is_dir():
        for path in diffs_dir.iterdir():
            if not path.is_file():
                continue
            match = PATCH_NAME_RE.match(path.name)
            if match is None:
                errors.append(f"[layout] Unexpected file in diffs/: {path.name}")
                continue
            patches.append((int(match.group(1)), match.group(2), path))

    patches.sort(key=lambda item: item[0])
    if len(patches) != commit_count:
        errors.append(
            f"[layout] Expected {commit_count} patch file(s) in diffs/, found {len(patches)}"
        )

    for index, (number, short_sha, _path) in enumerate(patches, start=1):
        if number != index:
            errors.append(
                f"[layout] Patch sequence is not chronological at diffs/{number:02d}-{short_sha}.patch"
            )
        if index <= len(commit_shas) and not commit_shas[index - 1].startswith(short_sha):
            errors.append(
                f"[layout] Patch short SHA {short_sha} does not match commit {index} in commits.txt"
            )

    return errors


def verify_bundle(bundle_dir: Path) -> list[str]:
    errors: list[str] = []
    root = bundle_dir.resolve()
    sums_path = root / "SHA256SUMS"

    if not sums_path.is_file():
        return ["[checksum] Missing SHA256SUMS manifest"]

    raw_lines = [ln for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not raw_lines:
        return ["[checksum] SHA256SUMS is empty"]

    listed: dict[str, str] = {}
    for lineno, raw in enumerate(raw_lines, start=1):
        match = CHECKSUM_LINE_RE.match(raw)
        if not match:
            errors.append(f"[checksum] Malformed SHA256SUMS line {lineno}: {raw}")
            continue
        expected_hash, rel_name = match.group(1), match.group(2)
        if rel_name in listed:
            errors.append(f"[checksum] Duplicate entry in SHA256SUMS: {rel_name}")
            continue
        listed[rel_name] = expected_hash

    for req in REQUIRED_FILES:
        if req not in listed:
            errors.append(f"[checksum] Required bundle artifact missing from SHA256SUMS: {req}")

    for patch_name in _listed_patch_names(root):
        if patch_name not in listed:
            errors.append(f"[checksum] Patch missing from SHA256SUMS: {patch_name}")

    for rel_name, expected_hash in listed.items():
        candidate = Path(rel_name)
        if candidate.is_absolute():
            errors.append(f"[checksum] Absolute path forbidden in SHA256SUMS: {rel_name}")
            continue
        resolved = (root / candidate).resolve()
        try:
            resolved.relative_to(root)
        except ValueError:
            errors.append(f"[checksum] Path escapes bundle directory: {rel_name}")
            continue
        if not resolved.is_file():
            errors.append(f"[checksum] Listed file missing: {rel_name}")
            continue
        actual_hash = sha256_file(resolved)
        if actual_hash != expected_hash:
            errors.append(
                f"[checksum] SHA-256 mismatch for {rel_name}: "
                f"expected {expected_hash}, got {actual_hash}"
            )

    commits_path = root / "commits.txt"
    if commits_path.is_file():
        commits_text = commits_path.read_text(encoding="utf-8", errors="replace")
        errors.extend(_scan_text_file(commits_path, "commits.txt", is_markdown=False))
        errors.extend(_check_patch_parity(root, commits_text))

    review_path = root / "REVIEW.md"
    if review_path.is_file():
        errors.extend(_scan_text_file(review_path, "REVIEW.md", is_markdown=True))

    diff_path = root / "total.diff"
    if diff_path.is_file():
        errors.extend(_scan_diff_file(diff_path, "total.diff"))

    diffs_dir = root / "diffs"
    if diffs_dir.is_dir():
        for patch in sorted(diffs_dir.glob("*.patch")):
            errors.extend(_scan_diff_file(patch, f"diffs/{patch.name}"))

    return errors


def _rewrite_sums(bundle_dir: Path) -> None:
    lines = []
    for name in sorted(_bundle_artifact_names(bundle_dir)):
        digest = sha256_file(bundle_dir / name)
        lines.append(f"{digest}  {name}\n")
    (bundle_dir / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")


def run_controls(bundle_dir: Path) -> int:
    baseline = verify_bundle(bundle_dir)
    if baseline:
        print("FAIL: baseline bundle verification failed before controls", file=sys.stderr)
        for err in baseline:
            print(f"  - {err}", file=sys.stderr)
        return 1

    controls: list[tuple[str, str]] = [
        ("tampered-diff-checksum", "[checksum]"),
        ("leaked-private-path", "[leak]"),
        ("leaked-review-path", "[leak]"),
        ("leaked-patch-path", "[leak]"),
        ("forbidden-ai-attribution", "[attribution]"),
    ]

    with tempfile.TemporaryDirectory(prefix="milpa-bundle-controls-") as tmp:
        tmp_root = Path(tmp)
        for name, expected_token in controls:
            work = tmp_root / name
            shutil.copytree(bundle_dir, work)

            if name == "tampered-diff-checksum":
                with (work / "total.diff").open("a", encoding="utf-8") as fh:
                    fh.write("\n# tampered byte\n")
            elif name == "leaked-private-path":
                leak = "".join(["/", "home", "/privateuser/workspace/token.txt"])
                with (work / "total.diff").open("a", encoding="utf-8") as fh:
                    fh.write(f"\n+++ b/src/app.py\n+PATH = '{leak}'\n")
                _rewrite_sums(work)
            elif name == "leaked-review-path":
                leak = "".join(["/", "home", "/privateuser/workspace/token.txt"])
                with (work / "REVIEW.md").open("a", encoding="utf-8") as fh:
                    fh.write(f"\nWorkspace note: {leak}\n")
                _rewrite_sums(work)
            elif name == "leaked-patch-path":
                leak = "".join(["/", "home", "/privateuser/workspace/token.txt"])
                patches = sorted((work / "diffs").glob("*.patch"))
                if not patches:
                    print("FAIL: leaked-patch-path control needs at least one patch", file=sys.stderr)
                    return 1
                with patches[0].open("a", encoding="utf-8") as fh:
                    fh.write(f"\n+++ b/src/app.py\n+PATH = '{leak}'\n")
                _rewrite_sums(work)
            elif name == "forbidden-ai-attribution":
                trailer = "".join(["Co-Authored", "-By: Claude <noreply", "@anthropic.com>"])
                with (work / "commits.txt").open("a", encoding="utf-8") as fh:
                    fh.write(f"\n    {trailer}\n")
                _rewrite_sums(work)

            fault_errors = verify_bundle(work)
            if not any(expected_token in err for err in fault_errors):
                print(
                    f"FAIL: control '{name}' was not rejected with {expected_token} "
                    f"(got {fault_errors})",
                    file=sys.stderr,
                )
                return 1
            print(f"CONTROL PASS: {name} rejected as expected ({expected_token})")

    print(f"PASS: bundle verified + {len(controls)}/{len(controls)} negative controls passed")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify sealed review bundle checksums and hygiene.")
    parser.add_argument(
        "--bundle",
        type=Path,
        default=Path(__file__).resolve().parent,
        help="Path to the sealed review bundle directory (default: directory of this script).",
    )
    parser.add_argument(
        "--controls",
        action="store_true",
        help="Run single-fault negative controls in an isolated temp copy.",
    )
    args = parser.parse_args(argv)

    if args.controls:
        return run_controls(args.bundle)

    errors = verify_bundle(args.bundle)
    if not errors:
        print(f"PASS: sealed bundle verified ({args.bundle.resolve().name})")
        return 0

    print(f"FAIL: sealed bundle rejected ({len(errors)} error(s))", file=sys.stderr)
    for err in errors:
        print(f"  - {err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _run_git(repo: Path, args: list[str], *, binary: bool = False) -> bytes | str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        err_msg = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {err_msg or f'exit {proc.returncode}'}")
    if binary:
        return proc.stdout
    return proc.stdout.decode("utf-8", errors="replace")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _commit_shas(repo: Path, rev_range: str) -> list[str]:
    raw = str(_run_git(repo, ["rev-list", "--reverse", rev_range])).strip()
    if not raw:
        return []
    return [line.strip() for line in raw.splitlines() if line.strip()]


def _commit_patch(repo: Path, sha: str) -> bytes:
    parent_line = str(_run_git(repo, ["rev-list", "--parents", "-n", "1", sha])).strip()
    parents = parent_line.split()
    if len(parents) <= 1:
        diff_bytes = _run_git(
            repo,
            ["diff", "--binary", "--full-index", "--root", sha],
            binary=True,
        )
    else:
        diff_bytes = _run_git(
            repo,
            ["diff", "--binary", "--full-index", f"{sha}^!"],
            binary=True,
        )
    assert isinstance(diff_bytes, bytes)
    return diff_bytes


def _write_review(
    path: Path,
    *,
    repo_name: str,
    base_ref: str,
    base_sha: str,
    merge_base: str,
    head_ref: str,
    head_sha: str,
    commit_count: str,
    sealed_at: str,
    file_stat: str,
) -> None:
    stat_body = file_stat.rstrip() + "\n" if file_stat.strip() else "(no file changes)\n"
    review = (
        "# Review Bundle\n"
        "\n"
        f"- **Repo:** {repo_name}\n"
        f"- **Base ref:** {base_ref}\n"
        f"- **Base SHA:** {base_sha}\n"
        f"- **Merge base:** {merge_base}\n"
        f"- **Head ref:** {head_ref}\n"
        f"- **Head SHA:** {head_sha}\n"
        f"- **Commit count:** {commit_count}\n"
        f"- **Sealed at (UTC):** {sealed_at}\n"
        "\n"
        "## File stat\n"
        "\n"
        "```text\n"
        f"{stat_body}"
        "```\n"
        "\n"
        "## Verification commands\n"
        "\n"
        "Run from this bundle directory:\n"
        "\n"
        "```bash\n"
        "sha256sum -c SHA256SUMS\n"
        "python3 -B verify-bundle.py\n"
        "python3 -B verify-bundle.py --controls\n"
        "```\n"
    )
    path.write_text(review, encoding="utf-8")


def seal_review(
    repo: Path,
    base: str,
    out: Path,
    *,
    head: str = "HEAD",
    allow_dirty: bool = False,
) -> Path:
    repo_resolved = repo.resolve()
    if not repo_resolved.is_dir():
        raise RuntimeError(f"Repository directory does not exist: {repo_resolved}")

    inside = str(_run_git(repo_resolved, ["rev-parse", "--is-inside-work-tree"])).strip()
    if inside != "true":
        raise RuntimeError(f"Not a git work tree: {repo_resolved}")

    porcelain = str(_run_git(repo_resolved, ["status", "--porcelain"])).strip()
    if porcelain and not allow_dirty:
        raise RuntimeError(
            "Working tree has uncommitted changes; commit or stash first, "
            "or pass --allow-dirty explicitly."
        )

    base_sha = str(_run_git(repo_resolved, ["rev-parse", "--verify", f"{base}^{{commit}}"])).strip()
    head_sha = str(_run_git(repo_resolved, ["rev-parse", "--verify", f"{head}^{{commit}}"])).strip()
    merge_base = str(_run_git(repo_resolved, ["merge-base", base_sha, head_sha])).strip()
    rev_range = f"{merge_base}..{head_sha}"

    diff_bytes = _run_git(
        repo_resolved,
        ["diff", "--binary", "--full-index", rev_range],
        binary=True,
    )
    assert isinstance(diff_bytes, bytes)

    commit_shas = _commit_shas(repo_resolved, rev_range)
    commit_count = str(len(commit_shas))
    commit_log = str(
        _run_git(
            repo_resolved,
            ["log", "--reverse", "--stat", "--format=fuller", rev_range],
        )
    )
    file_stat = str(_run_git(repo_resolved, ["diff", "--stat", rev_range]))

    out_resolved = out.resolve()
    out_resolved.mkdir(parents=True, exist_ok=True)

    diffs_dir = out_resolved / "diffs"
    if diffs_dir.exists():
        for stale in diffs_dir.glob("*.patch"):
            stale.unlink()
    else:
        diffs_dir.mkdir(parents=True, exist_ok=True)

    width = max(2, len(commit_count))
    for index, sha in enumerate(commit_shas, start=1):
        short_sha = str(_run_git(repo_resolved, ["rev-parse", "--short=7", sha])).strip()
        patch_name = f"{index:0{width}d}-{short_sha}.patch"
        (diffs_dir / patch_name).write_bytes(_commit_patch(repo_resolved, sha))

    diff_path = out_resolved / "total.diff"
    diff_path.write_bytes(diff_bytes)

    sealed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    commits_header = (
        f"repo: {repo_resolved.name}\n"
        f"base_ref: {base}\n"
        f"base_sha: {base_sha}\n"
        f"merge_base: {merge_base}\n"
        f"head_ref: {head}\n"
        f"head_sha: {head_sha}\n"
        f"commit_count: {commit_count}\n"
        f"sealed_at_utc: {sealed_at}\n"
        f"dirty_tree_allowed: {'true' if allow_dirty else 'false'}\n"
        f"\n"
    )
    commits_path = out_resolved / "commits.txt"
    commits_path.write_text(commits_header + commit_log, encoding="utf-8")

    review_path = out_resolved / REVIEW_FILENAME
    _write_review(
        review_path,
        repo_name=repo_resolved.name,
        base_ref=base,
        base_sha=base_sha,
        merge_base=merge_base,
        head_ref=head,
        head_sha=head_sha,
        commit_count=commit_count,
        sealed_at=sealed_at,
        file_stat=file_stat,
    )

    verifier_path = out_resolved / "verify-bundle.py"
    verifier_path.write_text(VERIFY_BUNDLE_TEMPLATE, encoding="utf-8")
    current_mode = verifier_path.stat().st_mode
    verifier_path.chmod(current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    artifact_names = [REVIEW_FILENAME, "commits.txt", "total.diff", "verify-bundle.py"]
    artifact_names.extend(
        f"diffs/{path.name}" for path in sorted(diffs_dir.glob("*.patch"))
    )
    checksum_lines = [
        f"{_sha256_file(out_resolved / name)}  {name}\n" for name in sorted(artifact_names)
    ]
    sums_path = out_resolved / "SHA256SUMS"
    sums_path.write_text("".join(checksum_lines), encoding="utf-8")

    return out_resolved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Seal a local git range into REVIEW.md, diffs/, total.diff, commits.txt, "
            "SHA256SUMS, and verify-bundle.py."
        )
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path.cwd(),
        help="Path to the git repository to seal (default: current working directory).",
    )
    parser.add_argument(
        "--base",
        required=True,
        help="Base git ref or commit SHA (e.g. main, origin/main, v0.2.0).",
    )
    parser.add_argument(
        "--head",
        default="HEAD",
        help="Head git ref or commit SHA to seal (default: HEAD).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Output directory for the sealed review bundle.",
    )
    parser.add_argument(
        "--allow-dirty",
        action="store_true",
        help="Allow sealing even when uncommitted changes exist in the working tree.",
    )
    args = parser.parse_args(argv)

    try:
        bundle_dir = seal_review(
            repo=args.repo,
            base=args.base,
            out=args.out,
            head=args.head,
            allow_dirty=args.allow_dirty,
        )
    except RuntimeError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    print(f"PASS: sealed review bundle at {bundle_dir}")
    print(
        "  Artifacts: REVIEW.md, diffs/<nn>-<short-sha>.patch, total.diff, "
        "commits.txt, verify-bundle.py, SHA256SUMS"
    )
    print(f"  Verify:    python3 -B {os.fspath(bundle_dir / 'verify-bundle.py')} --controls")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
