# Claude Code Harness Adapter

This guide maps `milpa-stack` onto **Claude Code** plugins, namespaced slash commands, `Task` subagents, lifecycle hooks, and `CLAUDE.md` rule-coverage parity.

## Installation

`milpa-stack` ships a native [`.claude-plugin/plugin.json`](../../.claude-plugin/plugin.json) manifest and supports both plugin installation and the universal Agent Skills installer:

```bash
# Universal Agent Skills install
npx skills add getmilpa/milpa-stack

# Or install directly as a Claude Code plugin from GitHub
claude plugin install https://github.com/getmilpa/milpa-stack
```

## Slash Command Namespacing

When installed as a Claude Code plugin, every skill is exposed under the `/milpa-stack:` namespace:

- `/milpa-stack:milpa-mode` — route any task to the 12 playbooks and compose skills.
- `/milpa-stack:milpa-setup` — bootstrap `.decisions/`, `.evidence/`, `HANDOFF.md`, and tagged rules.
- `/milpa-stack:safe-release` — guarded with `disable-model-invocation: true` so it runs only when explicitly invoked.
- `/milpa-stack:blind-eval` — guarded with `disable-model-invocation: true` for controlled benchmark runs.
- `/milpa-stack:<skill-name>` — invoke any standalone skill (e.g., `/milpa-stack:ratchet`, `/milpa-stack:rule-coverage`, `/milpa-stack:sealed-review`).

Because `safe-release` and `blind-eval` declare `disable-model-invocation: true` in their YAML frontmatter, Claude Code will never trigger them implicitly during ordinary coding turns.

## Mapping Playbooks to `Task` Subagents

Use Claude Code's `Task` tool to preserve context cleanliness and enforce Maker/Auditor separation:

| Playbook / Role | Claude Code `Task` Configuration | Why |
|---|---|---|
| [`investigation`](../../skills/milpa-mode/playbooks/investigation.md) | Read-only / Explore `Task` | Prevents stray edits while isolating root cause and checking drift. |
| [`sealed-audit`](../../skills/milpa-mode/playbooks/sealed-audit.md) | Fresh read-only `Task` | Audits a sealed bundle (`REVIEW.md`, `SHA256SUMS`, diff) with zero Maker bias. |
| [`ratchet-cut`](../../skills/milpa-mode/playbooks/ratchet-cut.md) / parallel streams | Isolated worktree `Task` | Keeps structural cuts and independent feature streams cleanly separated. |
| [`blind-eval`](../../skills/milpa-mode/playbooks/blind-eval.md) | Isolated trial `Task` in disposable temp dir | Enforces cattle workspaces and prevents oracle leakage into agent context. |

## Hooks & `CLAUDE.md` `[gate:]` Parity

Claude Code supports both `CLAUDE.md` instructions and lifecycle hooks (`PreToolUse` / `PostToolUse`). Pair them with [`rule-coverage`](../../skills/rule-coverage/SKILL.md) so rules are enforced rather than merely wished for:

1. **Keep one rule contract:** either make `CLAUDE.md` point cleanly to `AGENTS.md` or tag every rule line in `CLAUDE.md` with `[gate: path#id]` or `[prose: reason]`.
2. **Verify coverage automatically:** run the portable checker in CI and local pre-commit checks:

```bash
python3 scripts/verify-rule-coverage.py --file CLAUDE.md
```

3. **Promote high-risk prose to hooks:** enforce critical [`clean-git`](../../skills/clean-git/SKILL.md) and [`fail-closed`](../../skills/fail-closed/SKILL.md) invariants in Claude Code hooks — for example, a `PreToolUse` shell check that blocks `git push --force`, `--no-gpg-sign`, or writes outside the active workspace, referenced via `[gate: .claude/hooks/git-guard.sh#no-force-push]`.
4. **Prove every hook with a negative control:** run a single-fault test against your hook script in a disposable check to verify it actually exits non-zero on the forbidden command ([`principle-mutate`](../../skills/principle-mutate/SKILL.md)).

### Minimal `PreToolUse` Guard Example

Keep hook rules tiny, deterministic, and fail-closed on stderr:

```bash
#!/usr/bin/env bash
# @enforces no-force-push
if printf '%s' "$TOOL_INPUT" | grep -Eq 'git (push .*--force|commit .*--no-gpg-sign)'; then
  echo "Blocked by clean-git gate: force push and --no-gpg-sign are forbidden." >&2
  exit 2
fi
```

## Related

- [01 — Quickstart](../guide/01-quickstart.md)
- [05 — Complexity Ratchet & Rule Gates](../guide/05-ratchet-and-gates.md)
- [Cursor Adapter](./cursor.md)
- [Core Doctrine](../doctrine.md)
