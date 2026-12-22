---
name: milpa-mode
description: Central workflow orchestrator for Milpa Stack engineering discipline. Use when starting a structured engineering session, routing work to a task playbook, enforcing shift-left verification, negative controls, structural ratchets, maker/auditor gates, or safe releases across any language.
disable-model-invocation: true
---

# Milpa Mode

Central router for empirical, fail-closed software engineering across TypeScript, Python, Go, Rust, and PHP repositories. Every session classifies the task first, loads one playbook from `./playbooks/`, and enforces five non-negotiable invariants before claiming completion.

## Step 1 — Classify the Task and Load Its Playbook

Before editing files or running expensive test suites:

1. Match the request to a single primary task shape in the routing table below.
2. Read the matching file in `./playbooks/` in full and follow its ordered steps, stop conditions, and required evidence output.
3. Keep compound workflows sequential with clean commit boundaries rather than blending unrelated edits:
   - **Loaded target module:** land [ratchet-cut](./playbooks/ratchet-cut.md) in its own commit before [feature](./playbooks/feature.md) or [bug-fix](./playbooks/bug-fix.md).
   - **High-risk or security-sensitive change:** complete implementation locally, then run [maker-pair](./playbooks/maker-pair.md) and [sealed-audit](./playbooks/sealed-audit.md) before pushing.
   - **Shipping a release:** require `APPROVED` on the frozen commit, then execute [safe-release](./playbooks/safe-release.md).
   - **Unclear root cause:** start strictly read-only with [investigation](./playbooks/investigation.md) before authorizing edits.
4. If the target repository has not initialized Milpa Stack ledgers or rule gates yet, run [milpa-setup](../milpa-setup/SKILL.md) first.

## Step 2 — Enforce the 5 Non-Negotiable Invariants

These five invariants apply inside every playbook without exception:

1. **Drift check before trusting suites** ([drift-check](../drift-check/SKILL.md)): verify git `HEAD`, working-tree cleanliness (`git status --porcelain`), lockfile parity, toolchain versions, and build freshness before interpreting any green or red result.
2. **Shift-left validation ladder** ([shift-left](../shift-left/SKILL.md)): prove the cheapest deterministic layer first (schema/types → lint/static analysis → unit → integration → end-to-end). On any reproducible P0 defect, halt broad fan-out immediately and isolate a minimal reproducer before patching.
3. **Negative controls before claiming green** ([frame-check-control](../frame-check-control/SKILL.md), [principle-mutate](../principle-mutate/SKILL.md)): follow `Frame / Check / Control / Verdict`. Suspect the instrument before the finding; prove a check rejects a real single-fault mutation before trusting a passing run. See [03-negative-controls.md](../../docs/guide/03-negative-controls.md).
4. **Ratchet before adding complexity** ([ratchet](../ratchet/SKILL.md)): never pile new logic onto an overloaded or duplicated module. Land a dedicated subtraction commit first so net statements, long functions, and clones stay `≤ 0`.
5. **Fail-closed & clean git** ([fail-closed](../fail-closed/SKILL.md), [clean-git](../clean-git/SKILL.md), [principle-honesty](../principle-honesty/SKILL.md)): unverified auth, scope, or fallback paths must refuse or fall back to full validation; tests must leave zero collateral writes in the live tree; frozen thresholds are never relaxed; commits are GPG-signed, written in English, and free of secrets, private paths, or AI attribution trailers.

## Playbook Routing Table

| Task Shape | When to Route Here | Playbook | Primary Skills |
|---|---|---|---|
| **Investigation** | Read-only forensics, reading traces, answering "why" with zero edits | [investigation.md](./playbooks/investigation.md) | [drift-check](../drift-check/SKILL.md), [principle-mutate](../principle-mutate/SKILL.md) |
| **Bug fix** | Reproducible defect, regression, broken edge case | [bug-fix.md](./playbooks/bug-fix.md) | [shift-left](../shift-left/SKILL.md), [frame-check-control](../frame-check-control/SKILL.md) |
| **Feature** | New capability, contract, API, CLI command, or workflow | [feature.md](./playbooks/feature.md) | [ratchet](../ratchet/SKILL.md), [fail-closed](../fail-closed/SKILL.md) |
| **Refactor** | Behavior-preserving structural change with before/after parity | [refactor.md](./playbooks/refactor.md) | [ratchet](../ratchet/SKILL.md), [principle-honesty](../principle-honesty/SKILL.md) |
| **Ratchet cut** | Dedicated complexity-reduction commit before feature or fix work | [ratchet-cut.md](./playbooks/ratchet-cut.md) | [ratchet](../ratchet/SKILL.md), [clean-git](../clean-git/SKILL.md) |
| **Sealed audit** | Line-by-line review of a maker's frozen branch and sealed bundle | [sealed-audit.md](./playbooks/sealed-audit.md) | [sealed-review](../sealed-review/SKILL.md), [maker-auditor](../maker-auditor/SKILL.md) |
| **Maker pair** | Coordinated builder/auditor loop across panes, nodes, or subagents | [maker-pair.md](./playbooks/maker-pair.md) | [maker-auditor](../maker-auditor/SKILL.md), [sealed-review](../sealed-review/SKILL.md) |
| **Safe release** | Merging, GPG-signing, tagging, publishing, live registry cattle check | [safe-release.md](./playbooks/safe-release.md) | [safe-release](../safe-release/SKILL.md), [principle-cattle](../principle-cattle/SKILL.md) |
| **Blind eval** | Benchmarking models, agents, or prompts against a frozen oracle | [blind-eval.md](./playbooks/blind-eval.md) | [blind-eval](../blind-eval/SKILL.md), [principle-honesty](../principle-honesty/SKILL.md) |
| **Incident triage** | Live production, registry, or CI outage needing containment + fix | [incident-triage.md](./playbooks/incident-triage.md) | [drift-check](../drift-check/SKILL.md), [fail-closed](../fail-closed/SKILL.md) |
| **Repo hygiene** | Auditing `AGENTS.md` gates, hooks/CI parity, locks, test writes, leaks | [repo-hygiene.md](./playbooks/repo-hygiene.md) | [rule-coverage](../rule-coverage/SKILL.md), [clean-git](../clean-git/SKILL.md) |
| **Overnight goal** | Autonomous multi-step run with budgets, checkpoints, stop rules | [overnight-goal.md](./playbooks/overnight-goal.md) | [decision-ledger](../decision-ledger/SKILL.md), [principle-honesty](../principle-honesty/SKILL.md) |

## Sibling Skills Catalog

Load these 16 focused skills on demand whenever a playbook invokes them:

- **Bootstrap & Governance:**
  - [milpa-setup](../milpa-setup/SKILL.md) — initialize `.decisions/`, `.evidence/`, `HANDOFF.md`, rule gates, and harness notes.
  - [decision-ledger](../decision-ledger/SKILL.md) — maintain lightweight architecture decisions, evidence logs, and session handoffs.
  - [rule-coverage](../rule-coverage/SKILL.md) — enforce `[gate: path#id]` vs `[prose: reason]` in `AGENTS.md` / `CLAUDE.md`.
- **Verification & Measurement:**
  - [drift-check](../drift-check/SKILL.md) — verify lock, source, artifact, and registry parity before trusting suite outcomes.
  - [shift-left](../shift-left/SKILL.md) — deterministic validation ladder and immediate P0 stop-and-reproduce protocol.
  - [frame-check-control](../frame-check-control/SKILL.md) — `Frame / Check / Control / Verdict` with mandatory single-fault negative controls.
  - [blind-eval](../blind-eval/SKILL.md) — anti-spoiler user prompts, frozen external oracles, and 5-way failure taxonomy.
- **Engineering Safety & Complexity:**
  - [ratchet](../ratchet/SKILL.md) — language-agnostic structural complexity ratchet (`net delta ≤ 0`).
  - [fail-closed](../fail-closed/SKILL.md) — fail-closed security boundaries, safe fallbacks, and zero-write test isolation.
  - [clean-git](../clean-git/SKILL.md) — signed English commits, clean trees, zero force-push, zero leaks or AI attribution trailers.
  - [safe-release](../safe-release/SKILL.md) — signed annotated tags, `--match-head-commit` merges, and live cattle registry checks.
- **Independent Review:**
  - [sealed-review](../sealed-review/SKILL.md) — build and verify self-contained bundles (`REVIEW.md`, `diffs/`, `total.diff`, `commits.txt`, `SHA256SUMS`, `verify-bundle.py`).
  - [maker-auditor](../maker-auditor/SKILL.md) — strict role separation between builder and read-only line-by-line auditor.
- **Atomic Principles:**
  - [principle-cattle](../principle-cattle/SKILL.md) — measure release and onboarding truth only on fresh disposable installs.
  - [principle-mutate](../principle-mutate/SKILL.md) — test hypotheses by execution and mutation, never by reading prose alone.
  - [principle-honesty](../principle-honesty/SKILL.md) — never relax frozen thresholds, mute failing checks, or hide pre-fix failures.

## Compound Workflow Sequences

When work spans multiple shapes, execute playbooks in strict order with separate commits rather than mixing concerns:

| Goal | Ordered Playbook Chain | Gate Between Stages |
|---|---|---|
| Fix a bug inside a complex module | [investigation.md](./playbooks/investigation.md) → [ratchet-cut.md](./playbooks/ratchet-cut.md) → [bug-fix.md](./playbooks/bug-fix.md) | Ratchet commit `Δ ≤ 0` before patching |
| Ship a high-risk feature to a registry | [feature.md](./playbooks/feature.md) → [maker-pair.md](./playbooks/maker-pair.md) → [safe-release.md](./playbooks/safe-release.md) | Auditor `APPROVED` on frozen SHA before push |
| Recover from an outage and harden CI | [incident-triage.md](./playbooks/incident-triage.md) → [repo-hygiene.md](./playbooks/repo-hygiene.md) | Live recovery + new `[gate:]` negative control |
| Run an autonomous overnight sprint | [overnight-goal.md](./playbooks/overnight-goal.md) → [sealed-audit.md](./playbooks/sealed-audit.md) | Clean `HEAD` + sealed bundle checksum match |

## Standard Exit Evidence

Every non-trivial session closes with a concise, reproducible verdict containing:

| Evidence Item | What to Report |
|---|---|
| **Playbook & ref** | Playbook executed, base ref, and final commit SHA (or read-only `HEAD`) |
| **Drift status** | Lockfiles, runtime versions, and build freshness verified before testing |
| **Verification commands** | Exact shift-left commands executed and exit codes (`0` after fix) |
| **Negative control** | Exact single-fault mutation tested, observed failure, and clean restoration |
| **Working tree & ledger** | Clean `git status --porcelain` plus updated `.decisions/`, `.evidence/`, or `HANDOFF.md` |

## Harness Adapters & Doctrine

Read the core philosophy in [doctrine.md](../../docs/doctrine.md) and the mode walkthrough in [02-milpa-mode.md](../../docs/guide/02-milpa-mode.md). Map tools, subagents, paired panes, and invocation policies using your runtime adapter:

- **Antigravity:** [docs/harness/antigravity.md](../../docs/harness/antigravity.md)
- **Codex:** [docs/harness/codex.md](../../docs/harness/codex.md)
- **Claude Code:** [docs/harness/claude-code.md](../../docs/harness/claude-code.md)
- **Cursor:** [docs/harness/cursor.md](../../docs/harness/cursor.md)

## Escalation & Stop Rules

Pause immediately and report observed evidence instead of guessing when:

- **Drift blocks attribution:** the environment, lockfile, or deployed artifact does not match the claimed git commit.
- **Controls fail to catch faults:** a single-fault mutation still passes the test suite, proving the harness is blind.
- **Irreversible boundary reached:** pushing to a protected branch, publishing a package, deleting data, or touching external systems without explicit authorization or `APPROVED`.
- **Two failed attempts at the same root cause:** halt patching, drop back to [investigation.md](./playbooks/investigation.md), and re-frame the hypothesis from live execution evidence.
- **Ambiguous contract or security trade-off:** escalate rather than guessing fail-open defaults.
