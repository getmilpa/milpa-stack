# Playbook: Sealed Audit

Independent, line-by-line audit of a maker's frozen branch and self-contained sealed review bundle before any push, PR, or release is permitted.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [sealed-review](../../sealed-review/SKILL.md), [maker-auditor](../../maker-auditor/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [fail-closed](../../fail-closed/SKILL.md), [principle-honesty](../../principle-honesty/SKILL.md)

## Entry Criteria

A maker has frozen a local branch at an exact commit SHA and delivered a sealed review bundle built with [seal-review.py](../../../scripts/seal-review.py). See [04-maker-auditor.md](../../../docs/guide/04-maker-auditor.md).

## Auditor Invariants

- **Strict read-only authority:** the auditor **never** edits production code, amends maker commits, pushes branches, opens PRs, or publishes releases.
- **Trust nothing unverified:** treat `REVIEW.md` claims as hypotheses until proven by checksums, diff inspection, and independent command execution.

## Expected Sealed Bundle Contents

| Artifact | What the Auditor Checks |
|---|---|
| `SHA256SUMS` | Matches every bundle file byte-for-byte with zero missing/extra entries |
| `REVIEW.md` | Repo, base SHA, head SHA, commit count, file stat, and verification commands |
| `diffs/<nn>-<short-sha>.patch` | One binary-safe patch per commit, in chronological order |
| `total.diff` | Exact binary-safe diff for `merge-base(base, head)..head` |
| `commits.txt` | Exact commit metadata and log for the sealed range |
| `verify-bundle.py` | Standalone checksum, leak, and attribution verifier; `--controls` injects single-fault mutations |

## Ordered Steps

### 1. Verify Bundle Integrity and Freeze Parity
Apply [drift-check](../../drift-check/SKILL.md) and [sealed-review](../../sealed-review/SKILL.md):
- Verify `SHA256SUMS` against every file in the bundle (`python3 -B verify-bundle.py` or `sha256sum -c SHA256SUMS`). Any checksum mismatch is an immediate **BLOCKED**.
- Confirm the head SHA recorded in `REVIEW.md` matches the checked-out branch `HEAD` and that `total.diff` matches `git diff --binary --full-index <merge-base>..<head>` byte-for-byte.
- Confirm the working tree is completely clean (`git status --porcelain` empty).

### 2. Execute Self-Contained Verification and Negative Controls
Apply [frame-check-control](../../frame-check-control/SKILL.md) and [principle-mutate](../../principle-mutate/SKILL.md):
- Read `verify-bundle.py` *before* running it — confirm it is not a no-op, a mocked pass, or a destructive command.
- Run `python3 -B verify-bundle.py` independently and confirm exit `0`.
- Run `python3 -B verify-bundle.py --controls` independently and verify that every single-fault negative control **actually fails** on the injected fault.
- Run the repository verification commands named in `REVIEW.md` against the frozen commit.
- Check `git status --porcelain` immediately after running the verifier; any collateral write to the live repo tree is a blocking defect ([fail-closed](../../fail-closed/SKILL.md)).

### 3. Perform Line-by-Line Diff Audit
Inspect every changed hunk across all files — never skim summaries:
1. **Correctness & scope:** confirm every hunk serves the stated task; flag unrequested edits or blended refactors.
2. **Fail-closed boundaries** ([fail-closed](../../fail-closed/SKILL.md)): inspect auth, validation, parsing, defaults, and fallback paths for fail-open traps.
3. **Honesty & test integrity** ([principle-honesty](../../principle-honesty/SKILL.md)): ensure zero weakened assertions, skipped tests, lowered thresholds, or hidden failures.
4. **Complexity & ratchet** ([ratchet](../../ratchet/SKILL.md)): verify heavy modules were not bloated without a prior cut.
5. **Rule coverage & git hygiene** ([rule-coverage](../../rule-coverage/SKILL.md), [clean-git](../../clean-git/SKILL.md)): check `AGENTS.md` tags, commit signatures, English messages, and scan for secrets, hardcoded local paths, or forbidden AI attribution trailers.

### 4. Issue an Explicit Verdict
Return exactly one unambiguous verdict pinned to the frozen commit SHA and `SHA256SUMS` digest:

```text
Verdict:   APPROVED | CHANGES_REQUESTED | BLOCKED
Commit:    <exact 40-char HEAD SHA>
Bundle:    <bundle path> (SHA256SUMS verified)
Commands:  <exact verify-bundle.py + --controls commands and exit status>
Findings:  <none, or numbered blocking defects with file:line + required fix>
```

## Stop Conditions & Anti-Patterns

- **Instant `BLOCKED`** on checksum mismatch, dirty working tree, missing negative controls, fail-open security flaw, or collateral writes during tests.
- **Never** issue conditional or "APPROVED if you tweak X" verdicts — any edit invalidates the sealed SHA and requires a fresh bundle and re-audit.
- Use `CHANGES_REQUESTED` when the bundle is intact but the diff has concrete defects the Maker must fix and reseal.
- **Never** fix the maker's code directly during an audit; preserve strict role separation ([maker-auditor](../../maker-auditor/SKILL.md)).
