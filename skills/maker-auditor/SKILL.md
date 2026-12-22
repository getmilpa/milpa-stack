---
name: maker-auditor
description: "Separates software implementation from independent verification by splitting work between a Maker who builds and seals local branches and an Auditor who inspects diffs line-by-line and authorizes push, PR, or release. Use for paired terminals, subagent workflows, or human-and-agent collaboration."
disable-model-invocation: true
---

# Maker / Auditor Role Split

> **The agent that writes the code never unilaterally certifies or pushes it.**

Single-agent self-review fails because the author shares the exact assumptions, blind spots, and shortcuts that produced the defect. Splitting execution (**Maker**) from verification and ship authority (**Auditor**) turns review into an independent engineering gate that works identically across paired terminals, coordinator/subagent hierarchies, or human-and-agent pairs.

## When to Use

- Running two live paired coding agents (e.g., side-by-side terminal panes or workspace pairs).
- Orchestrating an isolated implementation subagent from a coordinating parent agent.
- Collaborating in a human + agent pair where one builds and seals while the other audits and ships.
- Any task touching production code, security boundaries, release artifacts, or public repositories.

## Role Boundary Matrix

| Responsibility | Maker (Builder) | Auditor (Coordinator & Reviewer) |
|---|---|---|
| **Task framing & acceptance criteria** | Reads brief; asks clarifying questions before coding | Defines scope, non-goals, branch base, and acceptance gates |
| **Implementation & local QA** | Codes on local feature branch; runs [shift-left](../shift-left/SKILL.md), [ratchet](../ratchet/SKILL.md), and negative controls | Does **not** silently edit the Maker's active branch |
| **Handoff artifact** | Freezes branch and builds a [sealed-review](../sealed-review/SKILL.md) bundle | Verifies `SHA256SUMS`, git SHA parity, and clean working tree |
| **Code review & verification** | Self-checks before sealing; never certifies own APPROVED | Reads **every diff line-by-line** and runs `verify-bundle.py --controls` independently |
| **Push / PR / Merge / Release** | **FORBIDDEN** — never pushes, opens PRs, tags, or publishes unilaterally | **SOLE AUTHORITY** — issues explicit `APPROVED` and authorizes or executes ship lane |

## Supported Execution Topologies

1. **Paired Terminals**: Auditor (coordinator pane) dispatches a self-contained task brief to Maker (builder pane). Maker builds locally, seals a bundle, and sends back the bundle path + frozen commit SHA. Auditor verifies independently and replies with `APPROVED` or `CHANGES_REQUESTED`.
2. **Coordinator + Subagent**: Parent agent acts as Auditor and spawns a Maker subagent in an isolated git branch or worktree. Maker returns frozen branch + sealed bundle; Auditor inspects diffs and executes checks in a clean environment before merging or pushing.
3. **Human + Agent Pair**: Agent operates as Maker (local branch + sealed bundle) while human audits diffs and grants `APPROVED` before push — or human builds while agent performs hostile line-by-line auditing.

## Core Procedure

### 1. Brief (Auditor → Maker)

Auditor provides a concrete, self-contained contract:

- Target repository, base commit SHA, and local branch name.
- Exact scope, explicit non-goals, and required validation gates.
- Confirmation of push prohibition ("do not push, tag, or publish; return a sealed bundle").

### 2. Build (Maker)

Maker checks workspace hygiene ([drift-check](../drift-check/SKILL.md)), applies [ratchet](../ratchet/SKILL.md) if touching loaded modules, implements cleanly on the local branch, runs the [shift-left](../shift-left/SKILL.md) ladder, and proves invariants with single-fault negative controls ([frame-check-control](../frame-check-control/SKILL.md)).

### 3. Seal (Maker → Auditor)

Maker freezes `HEAD` with a clean working tree, generates a [sealed-review](../sealed-review/SKILL.md) bundle (`REVIEW.md`, `diffs/`, `total.diff`, `commits.txt`, `verify-bundle.py`, `SHA256SUMS`), and hands off the bundle path and frozen commit SHA. Maker stops touching the branch.

### 4. Audit (Auditor)

Auditor verifies bundle checksums and git parity, reads **every single diff hunk line-by-line**, runs `python3 -B verify-bundle.py --controls` independently, and checks [fail-closed](../fail-closed/SKILL.md) and [clean-git](../clean-git/SKILL.md) hygiene.

- If defects exist: emit `CHANGES_REQUESTED` with exact `file:line` references and failed invariants. Maker fixes on the local branch and produces a **new sealed bundle** (`v2`); never bypass re-sealing with unverified quick patches.
- If the bundle cannot be verified: emit `BLOCKED` and do not approve.
- If all gates pass: emit explicit `APPROVED` citing the verified commit SHA and `SHA256SUMS` digest.

### 5. Ship (Authorized Only After `APPROVED`)

Only after explicit Auditor `APPROVED` does push, PR creation, squash merge, tagging, or release publication proceed under [safe-release](../safe-release/SKILL.md) and [clean-git](../clean-git/SKILL.md).

## Structured Handoff & Verdict Contract

Keep messages between Maker and Auditor terse, unambiguous, and verifiable:

```text
# Maker -> Auditor (Seal Ready)
Branch   : feat/<slug> (local only, NOT pushed)
Commits  : <base-sha>..<head-sha> (<N> commits, working tree clean)
Bundle   : <bundle-dir> (SHA256SUMS verified)
Summary  : <3-5 concrete bullets + ratchet/D³ receipts>

# Auditor -> Maker (Verdict)
Verdict  : APPROVED | CHANGES_REQUESTED | BLOCKED
Verified : <head-sha> | SHA256SUMS OK | verify-bundle.py PASS | --controls PASS
Findings : <None, OR numbered file:line + broken invariant list>
Next     : <Authorized to push/PR/tag, OR fix locally and seal bundle v2>
```

## Verification Checklist

- [ ] Maker and Auditor roles are explicitly assigned before coding begins.
- [ ] Maker never executed `git push`, PR creation, tagging, or registry publish before `APPROVED`.
- [ ] Handoff occurred via a frozen commit SHA and checksum-verified [sealed-review](../sealed-review/SKILL.md) bundle.
- [ ] Auditor inspected every changed line directly and executed verification independently.
- [ ] Any `CHANGES_REQUESTED` round ended with a freshly sealed bundle verified from scratch.

## Anti-Patterns to Refuse

- **Self-certification**: same agent writing code and declaring `APPROVED` without independent audit.
- **Premature push**: Maker pushing "just to save work" or "to run CI" before Auditor authorization.
- **Diffstat skimming**: Auditor approving based on file list or prose summary instead of line-by-line diff review.
- **Unsealed hotfixes**: "I just changed one line after sealing, go ahead and push."
- **Vague rejection**: Auditor saying "clean this up" instead of citing exact file paths, lines, and invariants.

## Related Doctrine & Skills

- Sealed handoff protocol: [sealed-review](../sealed-review/SKILL.md) and [docs/guide/04-maker-auditor.md](../../docs/guide/04-maker-auditor.md)
- Playbooks: [maker-pair playbook](../milpa-mode/playbooks/maker-pair.md) and [sealed-audit playbook](../milpa-mode/playbooks/sealed-audit.md)
- Shipping & hygiene: [safe-release](../safe-release/SKILL.md), [clean-git](../clean-git/SKILL.md), [docs/doctrine.md](../../docs/doctrine.md)
