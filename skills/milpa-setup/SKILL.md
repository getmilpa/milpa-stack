---
name: milpa-setup
description: Initializes Milpa Stack engineering discipline in any software repository. Use when bootstrapping decision ledgers, evidence directories, HANDOFF.md, enforceable AGENTS.md or CLAUDE.md rule coverage, harness adapter notes, and negative-control setup verification for TypeScript, Python, Go, Rust, or PHP projects.
disable-model-invocation: true
---

# Milpa Setup

Initialize empirical, fail-closed engineering discipline in any repository without locking into a specific language, framework, or CI provider. See [01-quickstart.md](../../docs/guide/01-quickstart.md) for conceptual background, [05-ratchet-and-gates.md](../../docs/guide/05-ratchet-and-gates.md) for gate design, and [milpa-mode](../milpa-mode/SKILL.md) for daily task routing after initialization.

## Preconditions

1. Run a baseline [drift-check](../drift-check/SKILL.md): inspect `git status --porcelain`, active branch, `HEAD` SHA, and installed toolchain versions. Refuse to scaffold on top of unexplained dirty edits unless explicitly scoped by the repository owner.
2. Inventory existing `AGENTS.md`, `CLAUDE.md`, CI workflows, task runners, and git hooks so setup upgrades existing controls rather than creating parallel, conflicting configs.

## Step 1 — Detect Stack and Cheapest Shift-Left Gates

Inspect repository manifests to record the cheapest deterministic checks ([shift-left](../shift-left/SKILL.md)):

| Language | Manifest & Lockfile | Cheapest Static Gate | Fast Unit Gate |
|---|---|---|---|
| **TypeScript / JS** | `package.json` + `pnpm-lock.yaml` / `package-lock.json` | `tsc --noEmit` + linter (`eslint` / `biome`) | `vitest run` / `node --test` |
| **Python** | `pyproject.toml` + `uv.lock` / `poetry.lock` | `ruff check` + `mypy` / `pyright` | `pytest -q` |
| **Go** | `go.mod` + `go.sum` | `go vet ./...` (+ `golangci-lint`) | `go test ./...` |
| **Rust** | `Cargo.toml` + `Cargo.lock` | `cargo check` + `cargo clippy -- -D warnings` | `cargo test` |
| **PHP** | `composer.json` + `composer.lock` | `phpstan analyse` / `psalm` | `phpunit` / `pest` |

Record the exact fast commands — every rule gate in Step 3 references executable commands rather than prose wishes.

## Step 2 — Scaffold the Lightweight Ledger

Follow [decision-ledger](../decision-ledger/SKILL.md) to create three minimal, version-controlled tracking surfaces:

1. `.decisions/README.md` — index of architecture decisions. Each record is `.decisions/NNNN-slug.md` and uses the decision-ledger template exactly:

```markdown
# NNNN: Short Decision Title

- **Date:** YYYY-MM-DD
- **Status:** accepted | proposed | superseded-by NNNN
- **Related Evidence:** `.evidence/NNNN-slug.md`

## Context
The concrete technical constraint or problem forcing a choice.

## Decision
What we chose, stated clearly enough to enforce.

## Rejected Alternatives
- **Option A:** Why it was rejected (measured limitation or concrete trade-off).
- **Option B:** Why it was rejected.

## Consequences and Revisit Trigger
What becomes harder or easier, and what observable event would justify revisiting this decision.
```

2. `.evidence/README.md` — convention for verification logs, benchmark snapshots, and negative-control proof as `.evidence/NNNN-slug.md`, with zero secrets or private machine paths.
3. `HANDOFF.md` at repository root — single active status sheet using this minimal structure:

```markdown
# Handoff

- **Goal:** <active milestone or release scope>
- **Branch / HEAD:** `<branch>` @ `<sha>`
- **Verified Green:** `<exact command>` (exit 0)
- **Open Risks / Stop Conditions:** <explicit P0 triggers or blockers>
- **Next Concrete Step:** <single unambiguous next action>
```

Keep scaffolding lean — never add empty templates that no contributor or gate reads.

## Step 3 — Convert Prose Rules into `[gate:]` / `[prose:]`

Apply [rule-coverage](../rule-coverage/SKILL.md) to `AGENTS.md` (and `CLAUDE.md` if present, or create `AGENTS.md` if absent):

1. Inventory every normative statement ("must", "never", "always", "required", "forbidden").
2. Tag every normative rule with either:
   - `[gate: <path>#<id>]` pointing to a real script, test, hook, or CI job that enforces it automatically, or
   - `[prose: <honest reason>]` admitting that no automated check enforces it yet (e.g., design judgment or backlog gate).
3. Wire [verify-rule-coverage.py](../../scripts/verify-rule-coverage.py) into local check scripts and CI so untagged rules fail fast:

```text
# Example AGENTS.md rule entries
- All public APIs must pass strict static checks before merge. [gate: .github/workflows/ci.yml#typecheck]
- Tests must leave zero modified or untracked files in the repo tree. [gate: scripts/check-clean-tests.sh#zero-writes]
- Prefer clear domain terms over abbreviations in new modules. [prose: naming quality requires human review]
```

Wire the checker into the repository's native task runner (inspect `--help` on the script to match exact CLI flags):
- **TypeScript:** `"verify:rules": "python3 scripts/verify-rule-coverage.py"` in `package.json`
- **Python / Go / Rust:** `verify-rules` target in `Makefile` or `justfile`
- **PHP:** `"verify:rules": "python3 scripts/verify-rule-coverage.py"` in `composer.json`

## Step 4 — Lock Hygiene, Isolation, and Ratchet Defaults

1. **Zero-write test isolation** ([fail-closed](../fail-closed/SKILL.md)): ensure tests write temporary fixtures only to OS temp directories (`os.tmpdir()`, `tempfile.TemporaryDirectory`, `t.TempDir()`, `tempfile::tempdir()`, `sys_get_temp_dir()`), never inside tracked paths.
2. **Clean git standards** ([clean-git](../clean-git/SKILL.md)): verify commit signing (`commit.gpgsign = true`), English commit messages, and leak/attribution scanning across tracked files and commit trailers.
3. **Complexity baseline** ([ratchet](../ratchet/SKILL.md)): record the repository's local complexity limits (function length, cyclomatic complexity, duplicate blocks) and measurement command so overloaded modules receive a dedicated cut before future feature edits.

## Step 5 — Add Harness Adapter Notes

Add a brief **Harness Adapters** section to `AGENTS.md` linking contributors to the adapter for their agent runtime:

- **Antigravity:** [docs/harness/antigravity.md](../../docs/harness/antigravity.md)
- **Codex:** [docs/harness/codex.md](../../docs/harness/codex.md)
- **Claude Code:** [docs/harness/claude-code.md](../../docs/harness/claude-code.md)
- **Cursor:** [docs/harness/cursor.md](../../docs/harness/cursor.md)

Document how paired verification runs in this repository (frozen local branch + [sealed-review](../sealed-review/SKILL.md) + [maker-auditor](../maker-auditor/SKILL.md)) and name the single canonical command that runs the local verification ladder.

## Step 6 — Prove Setup with a Mandatory Negative Control

Never declare initialization complete merely because files were created. Execute `Frame / Check / Control / Verdict` ([frame-check-control](../frame-check-control/SKILL.md), [principle-mutate](../principle-mutate/SKILL.md)):

1. **Frame:** State the claim — *"The rule-coverage gate accepts our initialized `AGENTS.md`, rejects an untagged normative rule, and the baseline test suite runs cleanly with zero working-tree writes."*
2. **Check (positive baseline):**
   - Run `verify-rule-coverage.py` and confirm exit `0`.
   - Run the repository's fast static gate + unit test suite and confirm exit `0`.
3. **Control (single-fault mutation):**
   - Create an isolated temp copy of `AGENTS.md` (or apply a reversible single-line edit) adding one untagged rule (e.g., `- Never skip schema validation on external input.`).
   - Run `verify-rule-coverage.py` against the mutated file and verify it **exits non-zero** citing the untagged rule.
   - If the checker still exits `0`, stop — repair the gate configuration before completing setup.
4. **Restore & Verdict:**
   - Remove the temp copy or revert the mutation, re-run `verify-rule-coverage.py` (exit `0`), and confirm `git status --porcelain` lists only intended setup files.
   - Save the positive pass and negative-control rejection transcript in `.evidence/` and update `HANDOFF.md`.

## Exit Criteria

- `.decisions/README.md`, `.evidence/README.md`, and `HANDOFF.md` exist and reflect current repo state.
- Every normative rule in `AGENTS.md` / `CLAUDE.md` carries a valid `[gate:]` or `[prose:]` tag verified by `verify-rule-coverage.py`.
- Negative control proved the rule gate rejects an untagged rule, and full baseline checks run with zero collateral working-tree writes.
