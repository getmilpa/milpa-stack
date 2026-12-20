# Playbook: Overnight Goal

Run autonomous multi-milestone execution safely under pre-registered budgets, explicit P0 stop-conditions, periodic disk checkpoints, and an honest final handoff.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [decision-ledger](../../decision-ledger/SKILL.md), [principle-honesty](../../principle-honesty/SKILL.md), [shift-left](../../shift-left/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [clean-git](../../clean-git/SKILL.md), [sealed-review](../../sealed-review/SKILL.md)

## Entry Criteria

A multi-step engineering objective authorized for unattended or extended execution where scope, acceptance gates, and authorization boundaries are agreed upfront.

## Ordered Steps

### 1. Pre-Register the Goal Contract and Hard Budgets
Before executing milestone #1, write the frozen contract into `HANDOFF.md` (and `.decisions/` for architectural boundaries) per [decision-ledger](../../decision-ledger/SKILL.md) and [principle-honesty](../../principle-honesty/SKILL.md):
- **Ordered milestone queue:** small, independently verifiable slices (`M1`, `M2`, ...).
- **Acceptance gates:** exact verification commands and negative controls required for each milestone.
- **Hard budgets:** explicit ceiling on wall-clock time, retries per milestone, total commits, and token/cost cap if applicable.
- **Authorization boundary:** explicitly state what remains local-only (default: zero push to `main`, zero public release, zero destructive external actions without human or Auditor sign-off).

### 2. Verify Clean Starting Baseline
Apply [drift-check](../../drift-check/SKILL.md):
- Confirm empty `git status --porcelain`, expected base branch/SHA, synced lockfiles, and green baseline fast checks.
- **Abort before starting** if the starting tree is dirty, broken, or drifted — never build an overnight run on an unverified baseline.

### 3. Execute Milestones Atomically
For each milestone in sequence:
1. Route to the exact task playbook ([ratchet-cut.md](./ratchet-cut.md), [bug-fix.md](./bug-fix.md), [feature.md](./feature.md), or [refactor.md](./refactor.md)).
2. Verify up the [shift-left](../../shift-left/SKILL.md) ladder and run at least one [frame-check-control](../../frame-check-control/SKILL.md) negative control for newly introduced checks or guards.
3. Confirm zero collateral writes after tests ([fail-closed](../../fail-closed/SKILL.md)).
4. Land a clean, signed, single-purpose local commit ([clean-git](../../clean-git/SKILL.md)).

### 4. Enforce Explicit P0 Stop-Conditions
Halt the autonomous loop **immediately** — never improvise around, mute tests, or relax budgets — whenever any P0 stop-condition fires:
- **Reproducible P0 defect** breaking core invariants or security boundaries that cannot be resolved within the milestone retry cap.
- **Two consecutive failed attempts** at the same root cause (capture evidence and stop instead of thrashing).
- **Environment or drift corruption** (broken toolchain, registry outage, dirty working tree that tests repeatedly mutate).
- **Budget exhaustion** (wall-clock, iteration, commit, or token/cost limit reached).
- **Irreversible external boundary** (pushing protected branches, publishing packages, migrating production data, rotating credentials).

### 5. Write Periodic Disk Checkpoints
After **every** milestone (and immediately when stopping early), persist state to `HANDOFF.md` and `.evidence/` so nothing relies on transient conversation memory:

```markdown
## Checkpoint — <UTC timestamp>
- **Completed:** M1 (`<sha>`), M2 (`<sha>`)
- **Active / Blocked:** M3 — <exact blocker or stop-condition triggered>
- **Budgets used:** <elapsed> / <cap> | retries <n>/<max> | commits <c>/<max>
- **Latest verification:** `<command>` -> exit <code> | `git status --porcelain` -> clean
- **Next safe action:** <exact command or decision needed from owner>
```

### 6. Deliver an Honest Final Handoff
Apply [principle-honesty](../../principle-honesty/SKILL.md):
- Re-run the full verification suite on final `HEAD` and confirm `git status --porcelain` is empty.
- If a review is expected next, seal the branch via [seal-review.py](../../../scripts/seal-review.py) ([sealed-review](../../sealed-review/SKILL.md)) ready for [sealed-audit.md](./sealed-audit.md).
- Report **Done / Partial / Blocked / Skipped** milestones with exact commit SHAs, failed attempts, and zero exaggeration.

## Stop Conditions & Anti-Patterns

- **Never** relax pre-registered acceptance thresholds or silence failing tests mid-run to force a "completed" status.
- **Never** leave half-edited uncommitted files or failing tests on `HEAD` at shutdown; either finish cleanly or revert/park incomplete scratch work transparently and document why.
