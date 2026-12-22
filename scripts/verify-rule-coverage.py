#!/usr/bin/env python3
"""Verify AGENTS.md / CLAUDE.md rule-coverage tags against executable gates.

Enforces the "Enforce or Admit It" law:
  1. Every list item after the first '##' heading must end with one or more
     [gate: path#id] and/or [prose: <reason>] tags.
  2. Every standalone normative directive after the first '##' heading must
     carry the same trailing tags. A directive is a non-list paragraph whose
     prose (outside inline code) contains must, never, always, required,
     forbidden, shall, do not, or don't.
  3. Markdown tables are forbidden after the first '##' heading.
  4. Every referenced gate path must stay inside --root, exist, and declare
     the corresponding marker.
  5. Reverse coverage: every marker declared in a referenced gate file must be
     claimed by at least one rule across the files under audit.

Audit one file with --file, or several with --files. With neither flag, the
checker defaults to AGENTS.md.
"""

# @enforces rule-coverage

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path
import re
import sys

HEADING_H2_RE = re.compile(r"^##\s+\S")
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})")
LIST_ITEM_RE = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$")
TABLE_ROW_RE = re.compile(r"^\s*\|.*\|\s*$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$")

TRAILING_GATE_RE = re.compile(
    r"(?:^|\s+)`?\[gate:\s*([^\s#\]]+)#([a-z0-9][a-z0-9._-]*)\s*\]`?\s*$"
)
TRAILING_PROSE_RE = re.compile(
    r"(?:^|\s+)`?\[prose:\s*([^\]]+?)\s*\]`?\s*$"
)

MARKER_DECL_RE = re.compile(
    r"(?:^|\s)(?:#|//|/\*|--|;)\s*@enforces\s+([a-z0-9][a-z0-9._-]*)\b"
)
INLINE_CODE_RE = re.compile(r"`[^`]*`")
NORMATIVE_RE = re.compile(
    r"\b(?:must(?:\s+not)?|never|always|required|forbidden|shall(?:\s+not)?|do\s+not|don't)\b",
    re.IGNORECASE,
)
THEMATIC_BREAK_RE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")


@dataclass
class CoverageResult:
    file_path: Path
    root: Path
    total_rules: int = 0
    gate_rules: int = 0
    prose_rules: int = 0
    gate_files_checked: int = 0
    referenced_gates: list[tuple[str, str, int]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def _extract_trailing_tags(text: str) -> tuple[str, list[tuple[str, str]], list[str]]:
    """Peel all valid trailing [gate: path#id] and [prose: reason] tags."""
    remaining = text.rstrip()
    gates: list[tuple[str, str]] = []
    proses: list[str] = []

    while True:
        gate_match = TRAILING_GATE_RE.search(remaining)
        if gate_match:
            gate_path = gate_match.group(1).strip()
            gate_id = gate_match.group(2).strip()
            gates.append((gate_path, gate_id))
            remaining = remaining[: gate_match.start()].rstrip()
            continue

        prose_match = TRAILING_PROSE_RE.search(remaining)
        if prose_match:
            reason = prose_match.group(1).strip()
            if not reason:
                break
            proses.append(reason)
            remaining = remaining[: prose_match.start()].rstrip()
            continue

        break

    gates.reverse()
    proses.reverse()
    return remaining, gates, proses


def extract_declared_markers(gate_file: Path) -> set[str]:
    """Return all comment-declared enforcement markers inside gate_file."""
    text = gate_file.read_text(encoding="utf-8")
    return {marker for line in text.splitlines() for marker in MARKER_DECL_RE.findall(line)}


def _is_continuation_line(line: str, item_indent: int) -> bool:
    indent = len(line) - len(line.lstrip(" "))
    if indent <= item_indent or indent < 2 or not line.strip() or line.lstrip().startswith("#"):
        return False
    return not any(p.match(line) for p in (FENCE_RE, LIST_ITEM_RE, TABLE_ROW_RE, TABLE_SEP_RE))


def _record_rule(
    result: CoverageResult, label: str, lineno: int, text: str, *, standalone: bool = False
) -> None:
    result.total_rules += 1
    body, gates, proses = _extract_trailing_tags(text)
    kind = "standalone normative directive" if standalone else "rule"
    if not gates and not proses:
        result.errors.append(
            f"[rule-coverage] Untagged {kind} at {label}:{lineno}: "
            f"must end with [gate: path#id] or [prose: <reason>]"
        )
    elif not body.strip():
        result.errors.append(
            f"[rule-coverage] Rule at {label}:{lineno} has tags but empty rule body"
        )
    else:
        result.gate_rules += int(bool(gates))
        result.prose_rules += int(bool(proses))
        result.referenced_gates.extend((path, key, lineno) for path, key in gates)


def _label(result: CoverageResult) -> str:
    path = result.file_path
    return str(path.relative_to(result.root) if path.is_relative_to(result.root) else path)


def _is_prose(line: str) -> bool:
    if not line.strip() or line.lstrip().startswith("#") or line.startswith(("    ", "\t")):
        return False
    boundaries = (FENCE_RE, LIST_ITEM_RE, TABLE_ROW_RE, TABLE_SEP_RE, THEMATIC_BREAK_RE)
    return not any(pattern.match(line) for pattern in boundaries)


def _paragraph(lines: list[str], idx: int) -> tuple[str, int]:
    parts = []
    while idx < len(lines) and _is_prose(lines[idx]):
        parts.append(lines[idx].strip().lstrip(">").strip())
        idx += 1
    return " ".join(filter(None, parts)), idx


def _read_rules(root: Path, file_path: Path) -> CoverageResult:
    target_resolved = (root / file_path).resolve()
    result = CoverageResult(file_path=target_resolved, root=root)
    target_label = _label(result)
    if not target_resolved.is_file():
        result.errors.append(f"[rule-coverage] Rules file not found: {target_label}")
        return result

    try:
        lines = target_resolved.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        result.errors.append(f"[rule-coverage] Unable to read {target_label}: {exc}")
        return result

    in_fence = False
    fence_char = ""
    fence_len = 0
    seen_h2 = False

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        lineno = idx + 1

        fence_match = FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(2)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
            idx += 1
            continue

        if in_fence:
            idx += 1
            continue

        if not seen_h2:
            if HEADING_H2_RE.match(line):
                seen_h2 = True
            idx += 1
            continue

        if TABLE_ROW_RE.match(line) or TABLE_SEP_RE.match(line):
            result.errors.append(
                f"[rule-coverage] Markdown table row forbidden after first '##' heading "
                f"at {target_label}:{lineno}"
            )
            idx += 1
            continue

        item_match = LIST_ITEM_RE.match(line)
        if item_match:
            item_indent = len(item_match.group(1))
            parts = [item_match.group(2).strip()]
            next_idx = idx + 1
            while next_idx < len(lines) and _is_continuation_line(
                lines[next_idx], item_indent
            ):
                parts.append(lines[next_idx].strip())
                next_idx += 1

            full_item = " ".join(part for part in parts if part)
            _record_rule(result, target_label, lineno, full_item)
            idx = next_idx
            continue

        if not _is_prose(line):
            idx += 1
            continue
        paragraph, idx = _paragraph(lines, idx)
        _, gates, prose = _extract_trailing_tags(paragraph)
        if gates or prose or NORMATIVE_RE.search(INLINE_CODE_RE.sub("", paragraph)):
            _record_rule(result, target_label, lineno, paragraph, standalone=True)

    if not seen_h2:
        result.errors.append(
            f"[rule-coverage] No '##' normative section heading found in {target_label}"
        )
        return result

    if result.total_rules == 0:
        result.errors.append(
            f"[rule-coverage] No normative rules found after first '##' heading in {target_label}"
        )
        return result

    return result


def _gate_paths(result: CoverageResult):
    root_resolved = result.root
    target_label = _label(result)
    for gate_rel, gate_id, lineno in result.referenced_gates:
        gate_candidate = Path(gate_rel)
        if gate_candidate.is_absolute():
            result.errors.append(
                f"[rule-coverage] Gate path must be relative to repo root at "
                f"{target_label}:{lineno}: {gate_rel}"
            )
            continue

        gate_resolved = (root_resolved / gate_candidate).resolve()
        try:
            rel_inside = str(gate_resolved.relative_to(root_resolved))
        except ValueError:
            result.errors.append(
                f"[rule-coverage] Gate path escapes repository root at "
                f"{target_label}:{lineno}: {gate_rel}"
            )
            continue

        if not gate_resolved.is_file():
            result.errors.append(
                f"[rule-coverage] Gate file does not exist at {target_label}:{lineno}: {gate_rel}"
            )
            continue

        yield rel_inside, gate_id, lineno


def _check_claims(results: list[CoverageResult]) -> list[str]:
    """Resolve forward references per file, then reconcile each script exactly once."""
    declared: dict[str, set[str]] = {}
    claimed: dict[str, set[str]] = {}
    for result in results:
        seen = set()
        for path, gate_id, lineno in _gate_paths(result):
            seen.add(path)
            if path not in declared:
                claimed[path] = set()
                try:
                    declared[path] = extract_declared_markers(result.root / path)
                except (OSError, UnicodeDecodeError) as exc:
                    result.errors.append(f"[rule-coverage] Unable to read gate file {path}: {exc}")
                    declared[path] = set()
            if gate_id not in declared[path]:
                result.errors.append(
                    f"[rule-coverage] Missing '@enforces {gate_id}' marker in {path} "
                    f"(referenced at {_label(result)}:{lineno})"
                )
            claimed[path].add(gate_id)
        result.gate_files_checked = len(seen)

    scope = ", ".join(_label(r) for r in results)
    return [
        f"[rule-coverage] Reverse coverage gap: '@enforces {marker}' in "
        f"{path} is not claimed by any rule in {scope}"
        for path in sorted(declared)
        for marker in sorted(declared[path] - claimed[path])
    ]


def verify_rule_coverage(root: Path, file_path: Path | None = None) -> CoverageResult:
    """Preserve the single-document contract used by verify-stack.py."""
    result = _read_rules(root.resolve(), file_path or Path("AGENTS.md"))
    result.errors.extend(_check_claims([result]))
    return result


def _infer_default_root(file_arg: str | None) -> Path:
    if file_arg is not None:
        candidate = Path(file_arg)
        if candidate.is_absolute():
            return candidate.resolve().parent
        return Path.cwd().resolve()
    cwd = Path.cwd().resolve()
    if (cwd / "AGENTS.md").is_file():
        return cwd
    return Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify AGENTS.md / CLAUDE.md rule-coverage tags and bidirectional gate markers."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root directory (defaults to CWD or repository containing this script).",
    )
    parser.add_argument(
        "--file",
        default=None,
        help="Single rules markdown file to check, relative to --root or absolute. "
        "Defaults to AGENTS.md when --files is omitted.",
    )
    parser.add_argument(
        "--files",
        nargs="+",
        default=None,
        help="One or more rules files to audit, for example: --files AGENTS.md CLAUDE.md.",
    )
    args = parser.parse_args(argv)

    if args.file and args.files:
        print("FAIL: pass either --file or --files, not both", file=sys.stderr)
        return 1

    targets = args.files or [args.file or "AGENTS.md"]
    root = args.root.resolve() if args.root is not None else _infer_default_root(targets[0])
    results = [_read_rules(root, Path(target)) for target in targets]
    gaps = _check_claims(results)
    if len(results) == 1:
        results[0].errors.extend(gaps)
        gaps = []

    exit_code = 0
    for result in results:
        if result.ok and gaps:
            continue
        if result.ok:
            print(
                f"PASS: {result.file_path.name} "
                f"({result.total_rules} rules: {result.gate_rules} gated, "
                f"{result.prose_rules} prose; {result.gate_files_checked} gate files verified)"
            )
            continue
        exit_code = 1
        print(f"FAIL: {result.file_path.name} ({len(result.errors)} error(s))", file=sys.stderr)
        for err in result.errors:
            print(f"  - {err}", file=sys.stderr)

    if gaps:
        print(f"FAIL: {len(gaps)} reverse coverage gap(s) across {len(results)} files", file=sys.stderr)
        for gap in gaps:
            print(f"  - {gap}", file=sys.stderr)
        return 1
    if exit_code == 0 and len(targets) > 1:
        print(f"PASS: {len(targets)} rule files verified")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
