# `milpa-stack` User Guides

Practical, language-agnostic guides for adopting empirical AI-assisted engineering in any codebase (TypeScript, Python, Go, Rust, PHP, or polyglot repositories).

Before or alongside these guides, read the [Core Doctrine](../doctrine.md) for the eight engineering laws behind the stack.

## Guide Index

| # | Guide | What You Will Learn |
|---|---|---|
| 01 | [Quickstart](./01-quickstart.md) | Install `milpa-stack` in under five minutes and run your first `/milpa-mode` task. |
| 02 | [Using `/milpa-mode`](./02-milpa-mode.md) | How `/milpa-mode` routes work to the 12 playbooks, composes skills, and escalates rigor. |
| 03 | [Writing Negative Controls](./03-negative-controls.md) | Why green test suites lie and how to write single-fault negative controls in TS, Python, Go, Rust, and PHP. |
| 04 | [Maker / Auditor Pairs](./04-maker-auditor.md) | Split execution from review using sealed review bundles across Termita pairs, subagents, or human+agent workflows. |
| 05 | [Complexity Ratchet & Rule Gates](./05-ratchet-and-gates.md) | Stop codebase decay with pre-cut commits and enforce-or-admit `[gate:]` / `[prose:]` rule coverage. |

## Choose Your Starting Point

- **New to `milpa-stack`?** Start with [01 — Quickstart](./01-quickstart.md), then skim [02 — Using `/milpa-mode`](./02-milpa-mode.md).
- **Tired of AI agents declaring "all tests pass" on broken code?** Read [03 — Writing Negative Controls](./03-negative-controls.md) and [`frame-check-control`](../../skills/frame-check-control/SKILL.md).
- **Want trustworthy multi-agent review before anything gets pushed?** Read [04 — Maker / Auditor Pairs](./04-maker-auditor.md) and [`sealed-review`](../../skills/sealed-review/SKILL.md).
- **Maintaining a large existing repository with bloated files and ignored `AGENTS.md` rules?** Read [05 — Complexity Ratchet & Rule Gates](./05-ratchet-and-gates.md).
- **Need harness-specific setup details?** Jump straight to your tool's adapter below.

## Harness Adapters

`milpa-stack` ships standard Agent Skills plus native plugin manifests so teams using different editors and CLIs share one discipline:

- [Antigravity Adapter](../harness/antigravity.md) — `agy plugin install`, root `plugin.json`, subagent tiers, `schedule`, and Termita pairs.
- [Codex Adapter](../harness/codex.md) — `npx skills add`, `agents/openai.yaml` explicit invocation (`$milpa-mode`), and sandbox discipline.
- [Claude Code Adapter](../harness/claude-code.md) — `.claude-plugin/plugin.json`, `/milpa-stack:<name>` commands, `Task` subagents, and `CLAUDE.md` gates.
- [Cursor Adapter](../harness/cursor.md) — `.cursor-plugin/plugin.json`, `.cursor/rules/` sync with `AGENTS.md`, and clean-context subagent reviews.

## Core Entrypoint Skills

Every skill in `milpa-stack` works standalone and composes under the central router:

- [`milpa-mode`](../../skills/milpa-mode/SKILL.md) — Central router and 12 execution playbooks.
- [`milpa-setup`](../../skills/milpa-setup/SKILL.md) — Bootstrap `.decisions/`, `.evidence/`, `HANDOFF.md`, and tagged rules in any repo.
- [`decision-ledger`](../../skills/decision-ledger/SKILL.md) — Lightweight project memory without cross-session amnesia.
- [`safe-release`](../../skills/safe-release/SKILL.md) — Signed tags, registry parity, and fresh cattle installs.
- [`blind-eval`](../../skills/blind-eval/SKILL.md) — Blind user-facing benchmarks with frozen external oracles.

## Quick Skill Reference by Problem

| Engineering Problem | Go-To Skills |
|---|---|
| "Tests are green, but do they actually catch regressions?" | [`frame-check-control`](../../skills/frame-check-control/SKILL.md), [`principle-mutate`](../../skills/principle-mutate/SKILL.md) |
| "Agent keeps spiraling on big refactors or CI outages" | [`shift-left`](../../skills/shift-left/SKILL.md), [`drift-check`](../../skills/drift-check/SKILL.md) |
| "Files grow every sprint and reviews get harder" | [`ratchet`](../../skills/ratchet/SKILL.md), [`clean-git`](../../skills/clean-git/SKILL.md) |
| "Auth fallbacks or tests silently leak side effects" | [`fail-closed`](../../skills/fail-closed/SKILL.md), [`sealed-review`](../../skills/sealed-review/SKILL.md) |
| "Package passed CI, then broke on clean user installs" | [`safe-release`](../../skills/safe-release/SKILL.md), [`principle-cattle`](../../skills/principle-cattle/SKILL.md) |
| "Sessions forget past decisions or inflate benchmark claims" | [`decision-ledger`](../../skills/decision-ledger/SKILL.md), [`blind-eval`](../../skills/blind-eval/SKILL.md), [`principle-honesty`](../../skills/principle-honesty/SKILL.md) |

## Self-Verification

Every rule in this documentation is practiced by the repository itself. From a local clone, run:

```bash
python3 scripts/verify-stack.py --controls
```

The verifier validates skill frontmatter, relative Markdown links, plugin manifests, rule coverage, and executes negative controls against temporary mutated copies to prove its checks actually catch faults.
