# Playbook: Maker Pair

Coordinate a strict two-role Maker / Auditor loop across split panes, canvas nodes, or subagents with disjoint ownership, local branch freezes, and a mandatory audit gate before any push or release.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [maker-auditor](../../maker-auditor/SKILL.md), [sealed-review](../../sealed-review/SKILL.md), [clean-git](../../clean-git/SKILL.md), [principle-honesty](../../principle-honesty/SKILL.md)

## Entry Criteria

High-risk changes, multi-file features, security-sensitive fixes, releases, or any session configured with a live Maker + Auditor pair (Termita split pair, Nodeterm linked nodes/worktrees, or parent + read-only subagent). See [04-maker-auditor.md](../../../docs/guide/04-maker-auditor.md).

## Role Split & Disjoint Ownership

| Role | Owns | Strictly Forbidden |
|---|---|---|
| **Maker (Builder)** | Code edits, tests, local commits, sealed bundle generation, pushing/PR *only after APPROVED* | Self-approving, pushing before `APPROVED`, mutating branch while audit is active |
| **Auditor (Verifier)** | Bundle verification, independent execution of `verify-bundle.py --controls`, line-by-line diff review, `APPROVED` / `CHANGES_REQUESTED` / `BLOCKED` verdict | Editing production code, amending commits, pushing, opening PRs, relaxing thresholds |

Choose the transport matching your runtime harness:
- **Antigravity:** Termita pair or read-only review subagent ([docs/harness/antigravity.md](../../../docs/harness/antigravity.md)).
- **Codex:** paired pane or explicit review session ([docs/harness/codex.md](../../../docs/harness/codex.md)).
- **Claude Code:** isolated Task/subagent verifier ([docs/harness/claude-code.md](../../../docs/harness/claude-code.md)).
- **Cursor:** separate read-only audit chat/worktree ([docs/harness/cursor.md](../../../docs/harness/cursor.md)).

## Ordered Steps

### 1. Agree on Scope and Acceptance Gates
- Maker and Auditor share the exact task contract, target branch, and verification criteria before coding starts.
- If multiple Makers work concurrently, assign strictly **disjoint file paths** or isolated git worktrees so two agents never race on overlapping files.

### 2. Maker Executes Locally (Zero Premature Push)
- Maker follows the matching task playbook ([feature.md](./feature.md), [bug-fix.md](./bug-fix.md), [refactor.md](./refactor.md), or [ratchet-cut.md](./ratchet-cut.md)).
- All commits stay **local only** — zero `git push`, zero PR creation, zero package publish until the Auditor signs off.
- Maker confirms clean `git status --porcelain`, signed English commits ([clean-git](../../clean-git/SKILL.md)), and green local shift-left + negative controls.

### 3. Maker Freezes Branch and Seals the Review Bundle
Apply [sealed-review](../../sealed-review/SKILL.md) using [seal-review.py](../../../scripts/seal-review.py):
- Freeze the branch at an exact commit SHA — perform zero commits, rebases, or amends while the audit runs.
- Generate the self-contained bundle (`REVIEW.md`, `diffs/<nn>-<short-sha>.patch`, `total.diff`, `commits.txt`, `verify-bundle.py`, `SHA256SUMS`) in a review directory outside tracked source paths (or explicitly git-ignored).
- Send the Auditor a concise, self-contained freeze handoff:

```text
Audit request — Frozen branch ready
Repo:     <repo path>
Range:    <base-ref>..<frozen-HEAD-SHA>
Bundle:   <bundle dir> (REVIEW.md, diffs/, total.diff, commits.txt, verify-bundle.py, SHA256SUMS)
Playbook: Run sealed-audit.md; return APPROVED, CHANGES_REQUESTED, or BLOCKED pinned to this SHA.
```

### 4. Auditor Executes Sealed Audit
- Auditor runs [sealed-audit.md](./sealed-audit.md) end-to-end without skipping checksums, `controls`, or hunk inspection.
- Auditor returns an unambiguous verdict: `APPROVED` (pinned to exact SHA + `SHA256SUMS`), `CHANGES_REQUESTED` (exact defects with `file:line` and reproduction evidence), or `BLOCKED` (the audit cannot proceed).

### 5. Fix Loop or Authorized Push
- **On `CHANGES_REQUESTED` or `BLOCKED`:** Maker fixes every blocking defect on a new commit, re-runs local checks, regenerates a fresh sealed bundle with updated `SHA256SUMS`, freezes the new SHA, and requests re-audit.
- **On `APPROVED`:** Maker verifies `git rev-parse HEAD` still equals the exact audited SHA, then pushes, opens the PR, or proceeds to [safe-release.md](./safe-release.md).

## Stop Conditions & Anti-Patterns

- **Stop and re-audit** if even a single comment or formatting edit lands after `APPROVED` — unreviewed bytes never ship.
- **Never** let the Maker grade its own bundle or ask the Auditor to skip `controls` or diff inspection.
- **Never** run two Makers writing to overlapping files in the same working tree.
