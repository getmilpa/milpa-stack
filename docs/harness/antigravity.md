# Antigravity Harness Adapter

This guide maps `milpa-stack` directly onto **Antigravity (`agy`)** plugins, skills, subagent model tiers, structured planning, scheduling, and Termita agent pairs.

## Installation

### Native Antigravity Plugin (Recommended)

`milpa-stack` ships a native root [`plugin.json`](../../plugin.json) manifest so you can install the entire 17-skill bundle in one command:

```bash
agy plugin install https://github.com/getmilpa/milpa-stack
```

### Workspace-Local Skills (Per-Repo)

To check `milpa-stack` skills into a single repository's `.agents/skills/` directory instead of installing globally:

```bash
npx skills add getmilpa/milpa-stack
```

Antigravity discovers workspace `.agents/skills/*/SKILL.md` with highest priority, falling back to `~/.gemini/config/` and installed plugins. Progressive disclosure loads only each skill's `name` and `description` until triggered, keeping context lean.

## Mapping `milpa-stack` to Antigravity Tools

| `milpa-stack` Concept | Antigravity Primitive | Practical Guidance |
|---|---|---|
| Central routing (`/milpa-mode`) | Progressive skill activation | Invoke `/milpa-mode <task>` to load [`milpa-mode`](../../skills/milpa-mode/SKILL.md) and one playbook on demand. |
| Role & complexity tiers | `invoke_subagent` (`Model` tier) | Match model cost and depth to the subagent's role (see table below). |
| Multi-phase playbook tracking | `update_steps` | Track playbook stages (`Frame -> Check -> Control -> Verdict`) visibly across long runs. |
| Bounded autonomous check-ins | `schedule` | Use one-shot timers or recurring crons in [`overnight-goal`](../../skills/milpa-mode/playbooks/overnight-goal.md); never poll with shell `sleep`. |
| Maker / Auditor pair | Termita MCP (`pair_send` / `pair_read`) or read-only `research` subagent | Keep the Auditor isolated from Maker chatter; pass only the sealed review bundle. |

## Subagent Model Tier Mapping (`invoke_subagent`)

Use the lightest tier that preserves rigor:

- **`inherit` (default):** standard feature implementation, bug fixes, test authoring, and playbook execution.
- **`pro`:** deep architecture decisions, tricky root-cause forensics, security boundary audits, and line-by-line [`sealed-audit`](../../skills/milpa-mode/playbooks/sealed-audit.md) reviews.
- **`flash`:** scoped documentation updates, straightforward refactors, and bounded formatting or lint fixes.
- **`flash_lite`:** trivial, high-volume mechanical scans (e.g., auditing links or frontmatter across many files).

Always use `research` (read-only sandbox, zero network) when spawning an independent read-only auditor subagent so it cannot accidentally mutate the branch under review.

## Termita Maker / Auditor Integration

When running Antigravity in the left pane of a live Termita agent pair with Codex (or another agent) in the right pane:

1. Antigravity acts as **Maker**, working on a topic branch with [`maker-auditor`](../../skills/maker-auditor/SKILL.md).
2. Before pushing or opening a PR, run [`scripts/seal-review.py`](../../scripts/seal-review.py) to freeze the local branch into `REVIEW.md`, `diffs/<nn>-<short-sha>.patch`, `total.diff`, `commits.txt`, `verify-bundle.py`, and `SHA256SUMS`.
3. Call `pair_send` with `kind='task'`, passing the sealed bundle path, exact commit SHA, and explicit instruction to run [`sealed-audit`](../../skills/milpa-mode/playbooks/sealed-audit.md).
4. Stop your turn without polling. Termita wakes Antigravity automatically when the reply arrives; inspect the full verdict with `pair_read` and only proceed to push/release after explicit **APPROVED**.

## Sandbox & Rule Parity

- Run deterministic checks (`scripts/verify-stack.py`, `scripts/verify-rule-coverage.py`, `scripts/validate-surface.py`, unit tests) inside Antigravity's standard sandbox first.
- Request unsandboxed execution (`BypassSandbox: true`) only for the single isolated step that genuinely requires network or external signing (such as live registry parity or cattle install during [`safe-release`](../../skills/safe-release/SKILL.md)).
- Keep project rules in `AGENTS.md` tagged with `[gate:]` / `[prose:]` and verified via [`scripts/verify-rule-coverage.py`](../../scripts/verify-rule-coverage.py).

## Related

- [01 — Quickstart](../guide/01-quickstart.md)
- [04 — Maker / Auditor Pairs](../guide/04-maker-auditor.md)
- [Codex Adapter](./codex.md)
- [Core Doctrine](../doctrine.md)
