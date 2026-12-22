# Cursor Harness Adapter

This guide maps `milpa-stack` onto **Cursor** plugins, Agent Skills, `.cursor/rules/` synchronization with `AGENTS.md`, and clean-context subagent reviews.

## Installation

`milpa-stack` ships a native [`.cursor-plugin/plugin.json`](../../.cursor-plugin/plugin.json) manifest alongside standard Agent Skills:

```bash
# Universal Agent Skills install (adds skills into your workspace/Cursor paths)
npx skills add getmilpa/milpa-stack
```

You can also register the repository directly as a Cursor plugin using the bundled `.cursor-plugin/plugin.json` metadata.

## Skills and Rules Mapping

Cursor supports both **Agent Skills** (`skills/<name>/SKILL.md`) and project **Rules** (`.cursor/rules/*.mdc` + root `AGENTS.md`). Keep their responsibilities cleanly separated so multi-harness teams never suffer rule drift:

| Layer | Location | Responsibility |
|---|---|---|
| **Skills (procedures)** | `skills/<name>/SKILL.md` | Multi-step workflows loaded on demand (`milpa-mode`, `safe-release`, `ratchet`, `sealed-review`, etc.). |
| **Canonical repo rules** | `AGENTS.md` | Single source of truth for project invariants, every line tagged `[gate: path#id]` or `[prose: reason]`. |
| **Cursor scoped rules** | `.cursor/rules/*.mdc` | Thin path-glob triggers (`globs: ["src/**"]`) that point to `AGENTS.md` and specific skills without duplicating rule prose. |

### Preventing Rule Drift

Never copy-paste rules from `AGENTS.md` into `.cursor/rules/*.mdc` — duplicated rules diverge within weeks. Instead, keep `.cursor/rules/milpa.mdc` concise:

```markdown
---
description: Apply milpa-stack empirical verification discipline across this repository.
alwaysApply: true
---
Follow the repository rules in `AGENTS.md` (verified by `scripts/verify-rule-coverage.py`).
Route non-trivial engineering work through the `milpa-mode` skill.
```

Validate `AGENTS.md` on every PR with [`scripts/verify-rule-coverage.py`](../../scripts/verify-rule-coverage.py).

## Subagent & Maker/Auditor Parity in Cursor

Cursor Agent mode and Background Agents support spawning clean subagents or parallel sessions. Apply [`maker-auditor`](../../skills/maker-auditor/SKILL.md) with the same isolation discipline used in CLI harnesses:

1. **Maker session:** implement changes on a topic branch, run shift-left tests and negative controls ([`frame-check-control`](../../skills/frame-check-control/SKILL.md)), and seal a local bundle with [`scripts/seal-review.py`](../../scripts/seal-review.py).
2. **Fresh Auditor subagent / new chat:** start a clean read-only review context with **zero Maker chat history**, attach only the sealed bundle (`REVIEW.md`, `SHA256SUMS`, diff) and the [Sealed Audit playbook](../../skills/milpa-mode/playbooks/sealed-audit.md).
3. **Gate external actions on APPROVED:** do not push branches, open PRs, or run [`safe-release`](../../skills/safe-release/SKILL.md) until the Auditor confirms checksums, runs controls, and replies **APPROVED** on the exact sealed SHA.

## Keeping Multi-IDE Teams Aligned

When some teammates use Cursor while others use Antigravity, Codex, or Claude Code:

- Commit `.decisions/`, `.evidence/`, `HANDOFF.md`, and tagged `AGENTS.md` in git ([`decision-ledger`](../../skills/decision-ledger/SKILL.md)).
- Keep all verification commands language-native and shell-runnable (`scripts/verify-rule-coverage.py`, project test runner, `scripts/seal-review.py`) so every harness runs the exact same checks and negative controls.

## Verification Checklist for Cursor Workspaces

Before opening a PR from Cursor, run the same deterministic commands any CLI harness runs:

```bash
python3 scripts/verify-rule-coverage.py --file AGENTS.md
git --no-pager status --short
git --no-pager diff --cached --stat
```

Confirm `.cursor/rules/*.mdc` contains no duplicated rules that diverge from `AGENTS.md`, and confirm your test suite leaves zero untracked writes in the working tree ([`fail-closed`](../../skills/fail-closed/SKILL.md)).

## Related

- [01 — Quickstart](../guide/01-quickstart.md)
- [04 — Maker / Auditor Pairs](../guide/04-maker-auditor.md)
- [05 — Complexity Ratchet & Rule Gates](../guide/05-ratchet-and-gates.md)
- [Claude Code Adapter](./claude-code.md)
- [Core Doctrine](../doctrine.md)
