# 02 — Using `/milpa-mode`

[`milpa-mode`](../../skills/milpa-mode/SKILL.md) is the central router of `milpa-stack`. Rather than dumping 17 skills into every prompt, `/milpa-mode` classifies your task, selects one primary playbook, composes only the supporting skills needed for that risk level, and escalates rigor automatically when warning signs appear.

## How `/milpa-mode` Routes a Task

Every `/milpa-mode` invocation follows four deterministic steps:

1. **Classify intent and blast radius:** Is this read-only forensics, a localized bug fix, a new feature, a refactor, a release, an evaluation, or an audit?
2. **Select one primary playbook:** Pick the single best-fit playbook from the 12 playbooks below so the agent has a concrete phase checklist.
3. **Compose supporting skills:** Attach only relevant domain skills and atomic principles (`shift-left`, `ratchet`, `fail-closed`, `principle-cattle`, etc.).
4. **Apply escalation triggers:** Upgrade rigor dynamically if a precondition fails (for example, hitting a heavy module triggers `ratchet-cut`; hitting an unexpected CI failure triggers `drift-check`).

## The 12 Playbooks

| Playbook | Trigger / Use Case | Primary Composed Skills |
|---|---|---|
| [Investigation](../../skills/milpa-mode/playbooks/investigation.md) | Read-only forensics, tracing root cause, architecture questions | `drift-check`, `principle-mutate`, `principle-honesty` |
| [Bug Fix](../../skills/milpa-mode/playbooks/bug-fix.md) | Reproducible defect or regression | `shift-left`, `frame-check-control`, `principle-mutate`, `clean-git` |
| [Feature](../../skills/milpa-mode/playbooks/feature.md) | New user-facing capability or contract | `ratchet`, `fail-closed`, `frame-check-control`, `decision-ledger` |
| [Refactor](../../skills/milpa-mode/playbooks/refactor.md) | Behavior-preserving restructuring | `ratchet`, `frame-check-control`, `clean-git` |
| [Ratchet Cut](../../skills/milpa-mode/playbooks/ratchet-cut.md) | Dedicated complexity-reduction pre-commit on a heavy module | `ratchet`, `frame-check-control`, `clean-git` |
| [Sealed Audit](../../skills/milpa-mode/playbooks/sealed-audit.md) | Line-by-line review over a frozen review bundle | `sealed-review`, `fail-closed`, `principle-honesty` |
| [Maker Pair](../../skills/milpa-mode/playbooks/maker-pair.md) | Builder/auditor separation via Termita or subagents | `maker-auditor`, `sealed-review`, `clean-git` |
| [Safe Release](../../skills/milpa-mode/playbooks/safe-release.md) | Signed tag, registry parity, and fresh cattle install | `safe-release`, `drift-check`, `principle-cattle`, `clean-git` |
| [Blind Eval](../../skills/milpa-mode/playbooks/blind-eval.md) | LLM/agent benchmark with frozen external oracle | `blind-eval`, `principle-cattle`, `principle-mutate`, `principle-honesty` |
| [Incident Triage](../../skills/milpa-mode/playbooks/incident-triage.md) | Production or CI outage under pressure | `drift-check`, `shift-left`, `decision-ledger`, `principle-honesty` |
| [Repo Hygiene](../../skills/milpa-mode/playbooks/repo-hygiene.md) | Audit `AGENTS.md` gates, locks, hooks, and privacy | `rule-coverage`, `drift-check`, `fail-closed`, `clean-git` |
| [Overnight Goal](../../skills/milpa-mode/playbooks/overnight-goal.md) | Long-running autonomous execution with hard stop conditions | `shift-left`, `ratchet`, `decision-ledger`, `maker-auditor` |

## Example Skill Compositions

### Example A: Fixing a Security Regression
Prompt: `/milpa-mode Users can bypass tenant filtering when passing an empty header.`

- Primary playbook: [Bug Fix](../../skills/milpa-mode/playbooks/bug-fix.md).
- Active composition: [`shift-left`](../../skills/shift-left/SKILL.md) isolates a minimal failing test first -> [`fail-closed`](../../skills/fail-closed/SKILL.md) ensures empty/missing tenant headers fail closed -> [`frame-check-control`](../../skills/frame-check-control/SKILL.md) verifies the test rejects an unpatched handler -> [`clean-git`](../../skills/clean-git/SKILL.md) prepares a signed commit.
- High-risk escalation: because this touches an authorization boundary, `/milpa-mode` recommends sealing a bundle via [`sealed-review`](../../skills/sealed-review/SKILL.md) for an independent audit before pushing.

### Example B: Shipping `v1.4.0`
Prompt: `/milpa-mode Release v1.4.0 to npm and verify live installation.`

- Primary playbook: [Safe Release](../../skills/milpa-mode/playbooks/safe-release.md).
- Active composition: [`drift-check`](../../skills/drift-check/SKILL.md) verifies branch/lockfile alignment -> [`safe-release`](../../skills/safe-release/SKILL.md) squashes with `--match-head-commit`, signs `v1.4.0`, checks npm metadata parity -> [`principle-cattle`](../../skills/principle-cattle/SKILL.md) installs unpinned in a disposable temp directory -> [`decision-ledger`](../../skills/decision-ledger/SKILL.md) logs the release evidence.

## Automatic Escalation Rules

`/milpa-mode` pauses or escalates rigor whenever any of these conditions trigger:

- **Reproducible P0 defect during broad work:** stop fan-out immediately and drop to a minimal reproducer ([`shift-left`](../../skills/shift-left/SKILL.md)).
- **Target module already above complexity budget:** land a separate `ratchet-cut` commit before adding feature code ([`ratchet`](../../skills/ratchet/SKILL.md)).
- **Green check without a negative control:** run a single-fault mutation before trusting the verdict ([`principle-mutate`](../../skills/principle-mutate/SKILL.md)).
- **Missing identity/signing or push before APPROVED:** stop and report the blocker rather than bypassing controls.

## Invocation Syntax by Harness

Use the native trigger syntax for your tool:

| Harness | Explicit Router Trigger | Standalone Skill Example |
|---|---|---|
| **Antigravity** | `/milpa-mode <task>` | `/ratchet` or `/rule-coverage` |
| **Codex** | `$milpa-mode <task>` | `$safe-release` or `$blind-eval` |
| **Claude Code** | `/milpa-stack:milpa-mode <task>` | `/milpa-stack:ratchet` |
| **Cursor** | `@milpa-mode` or `/milpa-mode <task>` | Reference skill directly in Agent chat |

## Using Skills Standalone

You do not need `/milpa-mode` for focused tasks. Invoke any skill directly whenever you know the exact tool you want (for example, `rule-coverage` to audit `AGENTS.md`, or `decision-ledger` to write `HANDOFF.md`).

## Next Steps

- Learn to prove your checks actually catch faults in [03 — Writing Negative Controls](./03-negative-controls.md).
- Configure paired reviews in [04 — Maker / Auditor Pairs](./04-maker-auditor.md).
