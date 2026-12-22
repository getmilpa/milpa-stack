# 04 — Maker / Auditor Pairs

An agent reviewing code it just wrote shares the same blind spots, stale assumptions, and sunk-cost rationalizations that produced the bug. Splitting work into a **Maker** (builds and seals evidence) and an **Auditor** (verifies independently, read-only) turns AI review from rubber-stamping into a real quality gate.

## The Core Contract

1. **Strict role separation:** the Maker edits code, runs tests, and packages evidence; the Auditor edits nothing and reviews line-by-line against the sealed bundle.
2. **Frozen local bundle:** the Maker freezes a local branch and commit SHA before requesting review, generating a self-contained bundle with [`scripts/seal-review.py`](../../scripts/seal-review.py).
3. **Zero external side effects before APPROVED:** no `git push`, no PR creation, no merge, and no release until the Auditor explicitly issues **APPROVED** on the exact sealed SHA.
4. **Re-seal on every fix:** if the Auditor finds issues, the Maker fixes them on the branch, commits, generates a new sealed bundle for the new SHA, and requests re-verification.

## What Goes Inside a Sealed Review Bundle

Produced by [`sealed-review`](../../skills/sealed-review/SKILL.md) and [`scripts/seal-review.py`](../../scripts/seal-review.py) (`python3 scripts/seal-review.py --base main --out <bundle-dir>`):

- `REVIEW.md` — structured summary of the repo, base and head SHAs, commit count, file stat, and verification commands.
- `diffs/<nn>-<short-sha>.patch` — one binary-safe patch per commit, in chronological order.
- `total.diff` and `commits.txt` — exact binary-safe diff (`merge-base(base, head)..head`) and full commit metadata.
- `SHA256SUMS` — cryptographic hashes over every sealed artifact so the Auditor verifies integrity before reading a single line.
- `verify-bundle.py` — standalone verifier checking checksums for every listed file, leak/attribution hygiene in `REVIEW.md`, `diffs/`, `total.diff`, and `commits.txt`, and single-fault negative controls (`python3 -B <bundle-dir>/verify-bundle.py --controls`).

## Three Ways to Run Maker / Auditor Pairs

### 1. Live Termita Agent Pair (Two-Pane Workflow)

Ideal when pairing two distinct models or harnesses side by side (for example, Antigravity on the left pane and Codex on the right pane):

- **Left pane (Maker):** runs `/milpa-mode` (with [Maker Pair playbook](../../skills/milpa-mode/playbooks/maker-pair.md)), implements the change, runs shift-left checks and negative controls, seals the bundle, and dispatches one self-contained audit task via `pair_send`.
- **Right pane (Auditor):** receives the bundle path and exact SHA, runs the [Sealed Audit playbook](../../skills/milpa-mode/playbooks/sealed-audit.md), validates `SHA256SUMS`, executes the verification commands independently, audits every changed line, and replies `APPROVED` or `CHANGES_REQUESTED` with exact `file:line` citations.

See [Antigravity Adapter](../harness/antigravity.md) and [Codex Adapter](../harness/codex.md) for harness details.

### 2. Subagent Isolation (Single Harness)

When working inside one CLI or IDE (Antigravity `invoke_subagent`, Claude Code `Task`, or Cursor subagents):

- Run implementation in the main session or a write-enabled Maker subagent.
- Seal the bundle on a frozen commit SHA.
- Spawn a **fresh, read-only Auditor subagent** with zero Maker conversation history, handing it ONLY the sealed bundle path, base/head SHAs, and the [Sealed Audit playbook](../../skills/milpa-mode/playbooks/sealed-audit.md).
- Treat the subagent's findings as blocking until resolved and re-verified.

### 3. Human + Agent Pair

The same bundle works identically when a human plays either role:

- **Agent as Maker, Human as Auditor:** instead of dumping 20 unverified files in a PR, the agent hands you `REVIEW.md`, `SHA256SUMS`, exact diffs, and runnable verification commands so you audit deterministically in minutes.
- **Human as Maker, Agent as Auditor:** seal your local branch with `scripts/seal-review.py` and ask an agent running `sealed-audit` to hunt for edge cases, fail-open paths, missing negative controls, and rule violations before you open a PR.

## End-to-End Handoff Sequence

```text
Maker                          Sealed Bundle                   Auditor (Read-Only)
  |-- commit on topic branch ------>|                                  |
  |-- seal-review.py (SHA256SUMS) ->|                                  |
  |-- dispatch bundle + HEAD SHA ------------------------------> verify SHA256SUMS
  |                                                            run verify-bundle.py --controls
  |                                                            line-by-line review
  |<------------------------- CHANGES_REQUESTED (file:line) ----------|
  |-- fix + new commit + re-seal -->|                                  |
  |<---------------------------------------- APPROVED on exact SHA -------|
  |-- push / PR / release --------->|                                  |
```

## Related

- [Maker / Auditor Skill](../../skills/maker-auditor/SKILL.md)
- [Sealed Review Skill](../../skills/sealed-review/SKILL.md)
- [05 — Complexity Ratchet & Rule Gates](./05-ratchet-and-gates.md)
