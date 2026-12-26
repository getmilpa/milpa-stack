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
  6. A human exception may carry a term, and it fails the day after its last day:
       [prose: <reason> | on: YYYY-MM-DD | ttl: 180d]
       [prose: <reason> | expires: YYYY-MM-DD]
     A [hold: <reason> | ...] tag suspends a rule for a while, so it always needs
     a term. [prose: <reason>] without a term stays valid; --require-ttl refuses it.
     Dates are UTC. --as-of=YYYY-MM-DD replaces today for a repeatable run.

Audit one file with --file, or several with --files. With neither flag, the
checker defaults to AGENTS.md.
"""

# @enforces rule-coverage

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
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
TRAILING_EXCEPTION_RE = re.compile(
    r"(?:^|\s+)`?\[(prose|hold|HOLD):\s*([^\]]+?)\s*\]`?\s*$"
)
TERM_FIELD_RE = re.compile(r"(on|ttl|expires)\s*:\s*(.*)", re.IGNORECASE)
STRAY_TERM_RE = re.compile(r"\b(?:on|ttl|expires?|expiry|exp|until)\s*:\s*[0-9]", re.IGNORECASE)
ISO_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
TTL_RE = re.compile(r"([1-9][0-9]*)d")

MARKER_DECL_RE = re.compile(
    r"(?:^|\s)(?:#|//|/\*|--|;)\s*@enforces\s+([a-z0-9][a-z0-9._-]*)\b"
)
INLINE_CODE_RE = re.compile(r"`[^`]*`")
NORMATIVE_RE = re.compile(
    r"\b(?:must(?:\s+not)?|never|always|required|forbidden|shall(?:\s+not)?|do\s+not|don't)\b",
    re.IGNORECASE,
)
THEMATIC_BREAK_RE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")


@dataclass(frozen=True)
class HumanException:
    """One [prose: ...] or [hold: ...] tag. No last day means that it never expires."""

    where: str
    kind: str
    reason: str
    state: str
    last_day: date | None = None


@dataclass
class CoverageResult:
    file_path: Path
    root: Path
    total_rules: int = 0
    gate_rules: int = 0
    prose_rules: int = 0
    gate_files_checked: int = 0
    referenced_gates: list[tuple[str, str, int]] = field(default_factory=list)
    exceptions: list[HumanException] = field(default_factory=list)
    as_of: date = field(default_factory=lambda: datetime.now(timezone.utc).date())
    require_ttl: bool = False
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def parse_iso_date(text: str) -> date:
    """Accept YYYY-MM-DD only; date.fromisoformat also reads other ISO forms."""
    try:
        if ISO_DATE_RE.fullmatch(text):
            return date.fromisoformat(text)
    except ValueError:
        pass
    raise ValueError(f"{text!r} is not a calendar date (YYYY-MM-DD)")


def _read_term(text: str, as_of: date) -> tuple[str, date | None]:
    """Split 'reason | on: ... | ttl: ...' into its reason and its last valid day."""
    reasons: list[str] = []
    term: dict[str, str] = {}
    for position, part in enumerate(piece.strip() for piece in text.split("|")):
        match = TERM_FIELD_RE.fullmatch(part) if position else None
        if match:
            key = match.group(1).lower()
            if key in term:
                raise ValueError(f"repeats '{key}'")
            term[key] = match.group(2)
        elif term:
            raise ValueError(f"has the unknown field '{part}' after its term")
        else:
            reasons.append(part)

    reason = " | ".join(reasons)
    if STRAY_TERM_RE.search(reason):
        raise ValueError("carries a term outside its '|' field")
    if not term:
        return reason, None
    if not reason.strip(" |"):
        raise ValueError("gives no reason")
    if "ttl" in term and "expires" in term:
        raise ValueError("has two ends; use 'ttl' or 'expires', not both")
    if "ttl" in term and "on" not in term:
        raise ValueError("needs 'on' to count its 'ttl'")
    if "ttl" not in term and "expires" not in term:
        raise ValueError("needs 'ttl' or 'expires' after 'on'")

    first_day = parse_iso_date(term["on"]) if "on" in term else None
    if first_day and first_day > as_of:
        raise ValueError(f"starts after {as_of}")
    if "expires" in term:
        last_day = parse_iso_date(term["expires"])
    else:
        days = TTL_RE.fullmatch(term["ttl"])
        if not days:
            raise ValueError(f"{term['ttl']!r} is not a number of days, such as 180d")
        try:
            last_day = first_day + timedelta(days=int(days.group(1)))
        except (OverflowError, ValueError):
            raise ValueError(f"{term['ttl']!r} is beyond the calendar") from None
    if first_day and last_day < first_day:
        raise ValueError("ends before it starts")
    return reason, last_day


def _record_exception(result: CoverageResult, where: str, kind: str, text: str) -> None:
    """Classify one human exception. A term that cannot be read is an error, never an undated reason."""
    try:
        reason, last_day = _read_term(text, result.as_of)
        if last_day is None and kind == "hold":
            raise ValueError("a hold needs a term, such as '| on: YYYY-MM-DD | ttl: 30d'")
    except ValueError as exc:
        result.exceptions.append(HumanException(where, kind, text, "unreadable"))
        result.errors.append(f"[rule-coverage] Unreadable exception at {where}: [{kind}: {text}] {exc}")
        return

    if last_day is None:
        state = "undated"
        if result.require_ttl:
            result.errors.append(
                f"[rule-coverage] Undated exception at {where}: [{kind}: {reason}] has no term (--require-ttl)"
            )
    elif result.as_of > last_day:
        state = "expired"
        result.errors.append(
            f"[rule-coverage] Expired exception at {where}: ended {last_day}, "
            f"{(result.as_of - last_day).days} day(s) before {result.as_of}: {reason}"
        )
    else:
        state = "in force"
    result.exceptions.append(HumanException(where, kind, reason, state, last_day))


def _extract_trailing_tags(
    text: str,
) -> tuple[str, list[tuple[str, str]], list[tuple[str, str]]]:
    """Peel all valid trailing [gate: path#id], [prose: reason] and [hold: reason] tags."""
    remaining = text.rstrip()
    gates: list[tuple[str, str]] = []
    exceptions: list[tuple[str, str]] = []

    while True:
        gate_match = TRAILING_GATE_RE.search(remaining)
        if gate_match:
            gate_path = gate_match.group(1).strip()
            gate_id = gate_match.group(2).strip()
            gates.append((gate_path, gate_id))
            remaining = remaining[: gate_match.start()].rstrip()
            continue

        exception_match = TRAILING_EXCEPTION_RE.search(remaining)
        if exception_match:
            reason = exception_match.group(2).strip()
            if not reason:
                break
            exceptions.append((exception_match.group(1).lower(), reason))
            remaining = remaining[: exception_match.start()].rstrip()
            continue

        break

    gates.reverse()
    exceptions.reverse()
    return remaining, gates, exceptions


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
    body, gates, exceptions = _extract_trailing_tags(text)
    kind = "standalone normative directive" if standalone else "rule"
    if not gates and not exceptions:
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
        result.prose_rules += int(bool(exceptions))
        result.referenced_gates.extend((path, key, lineno) for path, key in gates)
        for exception_kind, reason in exceptions:
            _record_exception(result, f"{label}:{lineno}", exception_kind, reason)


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


def _read_rules(
    root: Path, file_path: Path, as_of: date | None = None, require_ttl: bool = False
) -> CoverageResult:
    target_resolved = (root / file_path).resolve()
    result = CoverageResult(file_path=target_resolved, root=root, require_ttl=require_ttl)
    result.as_of = as_of or result.as_of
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
        _, gates, exceptions = _extract_trailing_tags(paragraph)
        if gates or exceptions or NORMATIVE_RE.search(INLINE_CODE_RE.sub("", paragraph)):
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


def _print_census(results: list[CoverageResult]) -> None:
    """Keep exceptions without a term apart from the ones that a date can end."""
    if not any(result.total_rules for result in results):
        return
    exceptions = [exception for result in results for exception in result.exceptions]
    count = Counter(exception.state for exception in exceptions)
    print(
        f"EXCEPTIONS as of {results[0].as_of}: {count['undated']} undated (legacy), "
        f"{count['in force']} in force, {count['expired']} expired, {count['unreadable']} unreadable"
    )
    dated = [exception for exception in exceptions if exception.last_day]
    for exception in sorted(dated, key=lambda item: (item.last_day, item.where)):
        print(f"  - {exception.state} through {exception.last_day}: {exception.where} [{exception.kind}] {exception.reason}")


def _as_of(text: str) -> date:
    try:
        return parse_iso_date(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None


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
    parser.add_argument(
        "--as-of",
        type=_as_of,
        default=datetime.now(timezone.utc).date(),
        metavar="YYYY-MM-DD",
        help="Judge dated exceptions on this day instead of today (UTC).",
    )
    parser.add_argument(
        "--require-ttl",
        action="store_true",
        help="Refuse [prose: ...] exceptions that have no term.",
    )
    args = parser.parse_args(argv)

    if args.file and args.files:
        print("FAIL: pass either --file or --files, not both", file=sys.stderr)
        return 1

    targets = args.files or [args.file or "AGENTS.md"]
    root = args.root.resolve() if args.root is not None else _infer_default_root(targets[0])
    results = [_read_rules(root, Path(target), args.as_of, args.require_ttl) for target in targets]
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

    _print_census(results)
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
