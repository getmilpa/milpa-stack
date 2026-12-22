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
     claimed by at least one rule in the target file.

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
    markers: set[str] = set()
    content = gate_file.read_text(encoding="utf-8")
    for line in content.splitlines():
        for match in MARKER_DECL_RE.finditer(line):
            markers.add(match.group(1))
    return markers


def _is_continuation_line(line: str, item_indent: int) -> bool:
    if not line.strip():
        return False
    if FENCE_RE.match(line) or HEADING_H2_RE.match(line):
        return False
    if line.lstrip().startswith("#"):
        return False
    if LIST_ITEM_RE.match(line):
        return False
    if TABLE_ROW_RE.match(line) or TABLE_SEP_RE.match(line):
        return False
    leading_spaces = len(line) - len(line.lstrip(" "))
    return leading_spaces > item_indent and leading_spaces >= 2


def _record_rule(
    result: CoverageResult,
    target_label: str,
    lineno: int,
    full_item: str,
    *,
    standalone: bool,
) -> None:
    """Count one normative rule and require a trailing gate or prose tag."""
    result.total_rules += 1
    body, gates, proses = _extract_trailing_tags(full_item)
    kind = "standalone normative directive" if standalone else "rule"
    if not gates and not proses:
        result.errors.append(
            f"[rule-coverage] Untagged {kind} at {target_label}:{lineno}: "
            f"must end with [gate: path#id] or [prose: <reason>]"
        )
    elif not body.strip():
        result.errors.append(
            f"[rule-coverage] Rule at {target_label}:{lineno} has tags but empty rule body"
        )
    else:
        if gates:
            result.gate_rules += 1
            for gate_path, gate_id in gates:
                result.referenced_gates.append((gate_path, gate_id, lineno))
        if proses:
            result.prose_rules += 1


def verify_rule_coverage(root: Path, file_path: Path | None = None) -> CoverageResult:
    """Validate rule-coverage tags and bidirectional gate markers."""
    root_resolved = root.resolve()
    target = (
        (root_resolved / "AGENTS.md")
        if file_path is None
        else (file_path if file_path.is_absolute() else (root_resolved / file_path))
    )
    target_resolved = target.resolve()
    result = CoverageResult(file_path=target_resolved, root=root_resolved)

    try:
        target_label = str(target_resolved.relative_to(root_resolved))
    except ValueError:
        target_label = str(target_resolved)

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
            _record_rule(result, target_label, lineno, full_item, standalone=False)
            idx = next_idx
            continue

        if (
            not line.strip()
            or line.lstrip().startswith("#")
            or THEMATIC_BREAK_RE.match(line)
            or line.startswith("    ")
            or line.startswith("\t")
        ):
            idx += 1
            continue

        parts = [line.strip().lstrip(">").strip()]
        next_idx = idx + 1
        while next_idx < len(lines):
            nxt = lines[next_idx]
            if (
                not nxt.strip()
                or FENCE_RE.match(nxt)
                or HEADING_H2_RE.match(nxt)
                or nxt.lstrip().startswith("#")
                or LIST_ITEM_RE.match(nxt)
                or TABLE_ROW_RE.match(nxt)
                or TABLE_SEP_RE.match(nxt)
                or THEMATIC_BREAK_RE.match(nxt)
                or nxt.startswith("    ")
                or nxt.startswith("\t")
            ):
                break
            parts.append(nxt.strip().lstrip(">").strip())
            next_idx += 1

        paragraph = " ".join(part for part in parts if part)
        searchable = INLINE_CODE_RE.sub("", paragraph)
        _body, gates, proses = _extract_trailing_tags(paragraph)
        if gates or proses or NORMATIVE_RE.search(searchable):
            _record_rule(result, target_label, lineno, paragraph, standalone=True)
        idx = next_idx
        continue

    if not seen_h2:
        result.errors.append(
            f"[rule-coverage] No '##' normative section heading found in {target_label}"
        )
        return result

    if result.total_rules == 0:
        result.errors.append(
            f"[rule-coverage] No normative list items found after first '##' heading in {target_label}"
        )
        return result

    declared_by_file: dict[Path, set[str]] = {}
    claimed_by_file: dict[Path, set[str]] = {}
    rel_label_by_file: dict[Path, str] = {}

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

        if gate_resolved not in declared_by_file:
            try:
                declared_by_file[gate_resolved] = extract_declared_markers(gate_resolved)
            except (OSError, UnicodeDecodeError) as exc:
                result.errors.append(
                    f"[rule-coverage] Unable to read gate file {rel_inside}: {exc}"
                )
                declared_by_file[gate_resolved] = set()
            claimed_by_file[gate_resolved] = set()
            rel_label_by_file[gate_resolved] = rel_inside

        if gate_id not in declared_by_file[gate_resolved]:
            result.errors.append(
                f"[rule-coverage] Missing '@enforces {gate_id}' marker in {rel_inside} "
                f"(referenced at {target_label}:{lineno})"
            )
        else:
            claimed_by_file[gate_resolved].add(gate_id)

    result.gate_files_checked = len(declared_by_file)

    for gate_resolved in sorted(declared_by_file, key=lambda p: rel_label_by_file[p]):
        unclaimed = sorted(declared_by_file[gate_resolved] - claimed_by_file[gate_resolved])
        for marker in unclaimed:
            result.errors.append(
                f"[rule-coverage] Reverse coverage gap: '@enforces {marker}' in "
                f"{rel_label_by_file[gate_resolved]} is not claimed by any rule in {target_label}"
            )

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

    if args.files:
        targets = list(args.files)
    elif args.file:
        targets = [args.file]
    else:
        targets = ["AGENTS.md"]

    root = args.root.resolve() if args.root is not None else _infer_default_root(targets[0])
    exit_code = 0
    for target in targets:
        result = verify_rule_coverage(root=root, file_path=Path(target))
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

    if exit_code == 0 and len(targets) > 1:
        print(f"PASS: {len(targets)} rule files verified")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
