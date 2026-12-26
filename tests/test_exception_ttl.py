#!/usr/bin/env python3
"""Dated human exceptions: each case changes one thing from a rule that passes.

Run with: python3 -B -m unittest discover -s tests
(c) Rodrigo Vicente - TeamX Agency, Apache-2.0
"""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "verify-rule-coverage.py"
AS_OF = "--as-of=2026-06-30"


class ExceptionTtlTest(unittest.TestCase):
    def check(self, *tags: str, args: tuple[str, ...] = (AS_OF,)) -> subprocess.CompletedProcess[str]:
        """Audit one rules file with one rule per tag."""
        with tempfile.TemporaryDirectory() as tmp:
            rules = "".join(f"- Rule {n} must hold. {tag}\n" for n, tag in enumerate(tags, 1))
            (Path(tmp) / "AGENTS.md").write_text(f"# Rules\n\n## Law\n\n{rules}", encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--root", tmp, *args],
                capture_output=True, text=True, timeout=20, check=False,
            )

    def assert_passes(self, result: subprocess.CompletedProcess[str], census: str) -> None:
        self.assertEqual((result.returncode, result.stderr), (0, ""), result.stdout)
        self.assertIn(census, result.stdout)

    def assert_refused(self, result: subprocess.CompletedProcess[str], reason: str) -> None:
        """One fault must give exactly one error, and for the expected reason."""
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(result.stderr.count("[rule-coverage]"), 1, result.stderr)
        self.assertIn(reason, result.stderr)

    def test_undated_prose_still_passes_and_is_counted_as_legacy(self) -> None:
        result = self.check("[prose: a person decides]", "[prose: left | right, note: see ADR 12]")
        self.assert_passes(result, "2 undated (legacy), 0 in force, 0 expired, 0 unreadable")
        self.assertIn("PASS: AGENTS.md (2 rules: 0 gated, 2 prose; 0 gate files verified)", result.stdout)

    def test_ttl_holds_through_its_last_day_and_fails_the_day_after(self) -> None:
        # 2026-01-01 + 180 days = 2026-06-30.
        tag = "[prose: no linter yet | on: 2026-01-01 | ttl: 180d]"
        self.assert_passes(self.check(tag), "0 undated (legacy), 1 in force, 0 expired")
        late = self.check(tag, args=("--as-of=2026-07-01",))
        self.assert_refused(late, "Expired exception at AGENTS.md:5: ended 2026-06-30, 1 day(s) before 2026-07-01")
        self.assertIn("0 undated (legacy), 0 in force, 1 expired, 0 unreadable", late.stdout)

    def test_expires_holds_through_its_last_day_and_fails_the_day_after(self) -> None:
        self.assert_passes(self.check("[prose: no linter yet | expires: 2026-06-30]"), "1 in force")
        self.assert_refused(self.check("[prose: no linter yet | expires: 2026-06-29]"), "Expired exception")
        self.assert_passes(self.check("[prose: x | on: 2026-01-01 | expires: 2026-06-30]"), "1 in force")

    def test_a_leap_day_counts(self) -> None:
        tag = "[prose: x | on: 2028-02-28 | ttl: 1d]"
        self.assert_passes(self.check(tag, args=("--as-of=2028-02-29",)), "1 in force")
        self.assert_refused(self.check(tag, args=("--as-of=2028-03-01",)), "Expired exception")

    def test_a_hold_needs_a_term(self) -> None:
        self.assert_passes(self.check("[hold: paused by 0657 | on: 2026-06-01 | ttl: 60d]"), "1 in force")
        self.assert_passes(self.check("[HOLD: paused by 0657 | expires: 2026-07-15]"), "1 in force")
        self.assert_refused(self.check("[hold: paused by 0657]"), "hold needs a term")
        self.assert_refused(self.check("[hold: paused by 0657 | expires: 2026-06-29]"), "Expired exception")

    def test_an_expired_exception_is_not_hidden_by_another_tag(self) -> None:
        self.assert_refused(self.check("[prose: x | expires: 2026-06-29] [prose: a person decides]"), "Expired")
        self.assert_refused(self.check("[prose: a person decides] [prose: x | expires: 2026-06-29]"), "Expired")

    def test_a_standalone_directive_expires_too(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            text = "# Rules\n\n## Law\n\nYou must ask first. [prose: x | expires: 2026-06-29]\n"
            (Path(tmp) / "AGENTS.md").write_text(text, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--root", tmp, AS_OF],
                capture_output=True, text=True, timeout=20, check=False,
            )
        self.assert_refused(result, "Expired exception")

    def test_a_term_that_cannot_be_read_is_refused(self) -> None:
        faults = {
            "x | on: 2026-02-30 | ttl: 180d": "is not a calendar date",
            "x | on: 20260101 | ttl: 180d": "is not a calendar date",
            "x | on: 2026-1-1 | ttl: 180d": "is not a calendar date",
            "x | on: ٢٠٢٦-٠١-٠١ | ttl: 180d": "is not a calendar date",
            "x | on: | ttl: 180d": "is not a calendar date",
            "x | on: 2026-01-01 | ttl: 180": "is not a number of days",
            "x | on: 2026-01-01 | ttl: 0d": "is not a number of days",
            "x | on: 2026-01-01 | ttl: -3d": "is not a number of days",
            "x | on: 2026-01-01 | ttl: 6m": "is not a number of days",
            "x | on: 2026-01-01 | ttl: 99999999999d": "is beyond the calendar",
            "x | on: 2026-01-01": "needs 'ttl' or 'expires'",
            "x | ttl: 180d": "needs 'on'",
            "x | on: 2026-01-01 | ttl: 180d | expires: 2026-12-31": "use 'ttl' or 'expires', not both",
            "x | on: 2026-01-01 | on: 2026-02-01 | ttl: 180d": "repeats 'on'",
            "x | on: 2026-07-01 | ttl: 180d": "starts after 2026-06-30",
            "x | on: 2026-06-20 | expires: 2026-06-10": "ends before it starts",
            "x | expires: 2026-12-31 | owner: ana": "unknown field 'owner: ana'",
            "| expires: 2026-12-31": "gives no reason",
            # A term the checker cannot place must not pass as an undated reason.
            "x on: 2026-01-01 ttl: 180d": "carries a term outside its '|' field",
            "x | expire: 2020-01-01": "carries a term outside its '|' field",
            "x, until: 2020-01-01": "carries a term outside its '|' field",
        }
        for body, reason in faults.items():
            with self.subTest(body):
                result = self.check(f"[prose: {body}]")
                self.assert_refused(result, reason)
                self.assertIn("1 unreadable", result.stdout)

    def test_as_of_must_be_a_calendar_date(self) -> None:
        for value in ("2026-02-30", "today", "20260630", ""):
            with self.subTest(value):
                result = self.check("[prose: x]", args=(f"--as-of={value}",))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("is not a calendar date", result.stderr)

    def test_the_same_date_gives_the_same_bytes(self) -> None:
        tags = ("[prose: x | on: 2026-01-01 | ttl: 180d]", "[prose: a person decides]")
        first, second = self.check(*tags), self.check(*tags)
        self.assertEqual((first.stdout, first.stderr), (second.stdout, second.stderr))
        self.assertIn("as of 2026-06-30", first.stdout)

    def test_require_ttl_refuses_undated_prose_only(self) -> None:
        strict = (AS_OF, "--require-ttl")
        self.assert_refused(self.check("[prose: a person decides]", args=strict), "has no term")
        self.assert_passes(self.check("[prose: x | expires: 2026-06-30]", args=strict), "1 in force")

    def test_the_census_adds_up_across_several_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for name, tag in (("A.md", "[prose: x]"), ("B.md", "[prose: x | expires: 2026-06-29]")):
                (Path(tmp) / name).write_text(f"# R\n\n## Law\n\n- Must hold. {tag}\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--root", tmp, "--files", "A.md", "B.md", AS_OF],
                capture_output=True, text=True, timeout=20, check=False,
            )
        self.assert_refused(result, "Expired exception at B.md:5")
        self.assertIn("1 undated (legacy), 0 in force, 1 expired, 0 unreadable", result.stdout)


if __name__ == "__main__":
    unittest.main()
