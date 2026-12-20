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
| `REVIEW.md` | Frozen commit SHA, base ref, scope summary, risk notes, and claimed commands |
| Patch / diff files | Match `git diff <base>..<head>` exactly with zero unrecorded edits |
| `verify` | Executable, non-trivial verification script running real tests and static gates |
| `controls` | Executable single-fault negative controls that fail on injected faults and restore cleanly |

## Ordered Steps

### 1. Verify Bundle Integrity and Freeze Parity
Apply [drift-check](../../drift-check/SKILL.md) and [sealed-review](../../sealed-review/SKILL.md):
- Verify `SHA256SUMS` against every file in the bundle (`sha256sum -c SHA256SUMS` or equivalent). Any checksum mismatch is an immediate **REJECT**.
- Confirm the commit SHA recorded in `REVIEW.md` matches the checked-out branch `HEAD` and that the bundle diff matches `git diff <base>..<head>` byte-for-byte.
- Confirm the working tree is completely clean (`git status --porcelain` empty).

### 2. Execute Self-Contained Verification and Negative Controls
Apply [frame-check-control](../../frame-check-control/SKILL.md) and [principle-mutate](../../principle-mutate/SKILL.md):
- Read `verify` and `controls` *before* running them — confirm they are not no-ops, mocked passes, or destructive commands.
- Run `verify` independently and confirm exit `0` with real test and gate execution.
- Run `controls` independently and verify that every single-fault negative control **actually fails** on the injected fault and cleanly restores state afterward.
- Check `git status --porcelain` immediately after running both scripts; any collateral write to the live repo tree is a blocking defect ([fail-closed](../../fail-closed/SKILL.md)).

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
Verdict:   LGTM | REJECT
Commit:    <exact 40-char HEAD SHA>
Bundle:    <bundle path> (SHA256SUMS verified)
Commands:  <exact verify + controls commands and exit status>
Findings:  <none, or numbered blocking defects with file:line + required fix>
```

## Stop Conditions & Anti-Patterns

- **Instant `REJECT`** on checksum mismatch, dirty working tree, missing negative controls, fail-open security flaw, or collateral writes during tests.
- **Never** issue conditional or "LGTM if you tweak X" verdicts — any edit invalidates the sealed SHA and requires a fresh bundle and re-audit.
- **Never** fix the maker's code directly during an audit; preserve strict role separation ([maker-auditor](../../maker-auditor/SKILL.md)).
