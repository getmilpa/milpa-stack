# 01 — Quickstart (5-Minute Setup)

Get `milpa-stack` installed and run your first disciplined `/milpa-mode` workflow in under five minutes. Works with TypeScript, Python, Go, Rust, PHP, and polyglot projects.

## Step 1: Install `milpa-stack` (30 Seconds)

Pick the install command for your primary harness:

```bash
# Universal (Claude Code, Codex, Cursor, OpenCode, Pi, Antigravity)
npx skills add getmilpa/milpa-stack

# Antigravity native plugin
agy plugin install https://github.com/getmilpa/milpa-stack
```

Need harness-specific configuration (explicit `$milpa-mode` triggers, plugin namespacing, or rule syncing)? Check your adapter guide:

- [Antigravity](../harness/antigravity.md)
- [Codex](../harness/codex.md)
- [Claude Code](../harness/claude-code.md)
- [Cursor](../harness/cursor.md)

## Step 2: Bootstrap Your Target Repository (2 Minutes)

Open your project and invoke the setup skill (`milpa-setup`):

- **Antigravity / Cursor:** `/milpa-setup`
- **Codex:** `$milpa-setup`
- **Claude Code:** `/milpa-stack:milpa-setup`

[`milpa-setup`](../../skills/milpa-setup/SKILL.md) scaffolds lightweight, zero-dependency project memory without locking you into any framework:

1. Creates `.decisions/` for numbered architecture choices and `.evidence/` for empirical verification logs ([`decision-ledger`](../../skills/decision-ledger/SKILL.md)).
2. Creates a concise `HANDOFF.md` template for 60-second session resumptions.
3. Audits `AGENTS.md` (or `CLAUDE.md`) so every rule declares either `[gate: path#id]` or `[prose: reason]`, checked by [`scripts/verify-rule-coverage.py`](../../scripts/verify-rule-coverage.py).

Prefer manual setup? Create `.decisions/`, `.evidence/`, and run the rule checker directly:

```bash
mkdir -p .decisions .evidence
python3 path/to/milpa-stack/scripts/verify-rule-coverage.py --file AGENTS.md
```

## Step 3: Run Your First `/milpa-mode` Task (2 Minutes)

Instead of asking your agent to "just fix this bug," route the task through [`milpa-mode`](../../skills/milpa-mode/SKILL.md):

```text
/milpa-mode Fix the webhook signature verifier so requests with missing timestamp headers fail closed with 401.
```

*(In Codex use `$milpa-mode ...`; in Claude Code use `/milpa-stack:milpa-mode ...`.)*

Watch what happens differently from an undisciplined agent turn:

1. **Routing:** `/milpa-mode` classifies the task as a bug fix and loads the [Bug Fix playbook](../../skills/milpa-mode/playbooks/bug-fix.md).
2. **Shift-left reproducer:** Before touching production code, the agent isolates a minimal failing test proving missing timestamps currently slip through ([`shift-left`](../../skills/shift-left/SKILL.md)).
3. **Fail-closed patch:** The agent implements the narrowest fix ensuring unverifiable signatures are rejected ([`fail-closed`](../../skills/fail-closed/SKILL.md)).
4. **Negative control:** The agent proves the new check actually catches a broken verifier rather than passing trivially ([`frame-check-control`](../../skills/frame-check-control/SKILL.md)).
5. **Honest report:** The final summary separates raw commands/outputs from the verdict and lists any unverified surfaces ([`principle-honesty`](../../skills/principle-honesty/SKILL.md)).

## Step 4: Verify Clean Git Before Committing

Before committing, [`clean-git`](../../skills/clean-git/SKILL.md) verifies configured identity and GPG signing without `-c` overrides, checks `git diff --cached --stat`, and confirms zero secrets, local paths, or attribution footers leaked into the commit.

## Next Steps

- Learn how all 12 playbooks compose in [02 — Using `/milpa-mode`](./02-milpa-mode.md).
- Master single-fault verification in [03 — Writing Negative Controls](./03-negative-controls.md).
- Read the philosophy behind every rule in the [Core Doctrine](../doctrine.md).
