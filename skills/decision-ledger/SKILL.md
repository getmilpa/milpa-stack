---
name: decision-ledger
description: "Maintains lightweight project memory via numbered decision records, empirical evidence logs, and concise session handoffs. Use when recording architectural choices, logging verification runs, or transferring work across sessions without amnesia."
---

# Decision Ledger

Long-lived repositories lose context between sessions, branches, and contributors. Chat transcripts vanish or bloat; three small, plain-Markdown artifacts in version control preserve why choices were made, what was actually proven, and how to resume work in under 60 seconds.

## The Three Artifacts

| Artifact | Purpose | Lifecycle |
|---|---|---|
| `.decisions/NNNN-slug.md` | Records **why** a design was chosen and why concrete alternatives were rejected. | Append-only; supersede with a new record instead of rewriting history. |
| `.evidence/NNNN-slug.md` | Records **what** was executed and observed (`Frame / Check / Control / Verdict`). | Append-only; preserve failed and pre-fix runs alongside post-fix passes. |
| `HANDOFF.md` | Enables **60-second resumption** for the next session or teammate. | Overwritten cleanly at each session boundary (keep under 60 lines). |

## 1. Architecture Decisions (`.decisions/NNNN-slug.md`)

Write a decision record whenever reversing a choice would cost more than an hour, when two credible designs were weighed, or when freezing a contract/threshold.

```markdown
# NNNN: Short Decision Title

- **Date:** YYYY-MM-DD
- **Status:** accepted | proposed | superseded-by NNNN
- **Related Evidence:** `.evidence/NNNN-slug.md`

## Context
The concrete technical constraint or problem forcing a choice.

## Decision
What we chose, stated clearly enough to enforce.

## Rejected Alternatives
- **Option A:** Why it was rejected (measured limitation or concrete trade-off).
- **Option B:** Why it was rejected.

## Consequences and Revisit Trigger
What becomes harder or easier, and what observable event would justify revisiting this decision.
```

## 2. Empirical Evidence (`.evidence/NNNN-slug.md`)

Follow [`frame-check-control`](../frame-check-control/SKILL.md). Every substantive claim (bug fix, benchmark, security verification, release check, refactor equivalence) gets a numbered record:

```markdown
# NNNN: Short Evidence Title

- **Date:** YYYY-MM-DD
- **Commit / Ref:** `<sha>`
- **Environment:** OS, runtime versions, clean/cattle status

## Frame
Claim being tested, exact scope, and frozen pass/fail criteria set before execution.

## Check
Exact commands executed, exit codes, and key observed output (including pre-fix failures).

## Control
Single-fault negative control proving the check fails when the target guarantee is broken.

## Verdict
`PASS` | `FAIL` | `INCONCLUSIVE` — plus explicit limitations and unverified surfaces.
```

## 3. Session Handoff (`HANDOFF.md`)

Update `HANDOFF.md` whenever pausing a multi-session effort or handing off to another engineer or agent. Keep it scannable in 60 seconds:

- **Current State:** branch name, HEAD SHA, working tree status (`clean` or exact dirty files).
- **Completed Since Last Handoff:** concise bullets linking to commits, `.decisions/`, and `.evidence/`.
- **Exact Next Step:** the single concrete action or command to run first.
- **Open Decisions / Blockers:** unresolved questions that need input before proceeding.
- **Do Not Redo:** invariants already verified (with `.evidence/` pointers) so the next session avoids wasted loops.

## Operating Rules

1. **Number monotonically:** use zero-padded 4-digit prefixes (`0001`, `0002`, ...) so files sort chronologically.
2. **Never delete pre-fix failures:** keep red runs in `.evidence/` per [`principle-honesty`](../principle-honesty/SKILL.md).
3. **Never paste megabytes of logs into `HANDOFF.md`:** summarize concisely and link to `.evidence/` records.
4. **Never commit sensitive data:** exclude secrets, tokens, personal filesystem paths, and private hostnames from every ledger file.

## Related

- [Frame / Check / Control](../frame-check-control/SKILL.md)
- [Principle: Epistemic Honesty](../principle-honesty/SKILL.md)
- [Milpa Setup](../milpa-setup/SKILL.md)
- [Clean Git](../clean-git/SKILL.md)
- [Core Doctrine](../../docs/doctrine.md)
