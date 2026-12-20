# Playbook: Repo Hygiene

Audit repository governance, instruction gate coverage, hooks-vs-CI parity, dependency lock drift, zero-write test isolation, and privacy/attribution cleanliness.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [rule-coverage](../../rule-coverage/SKILL.md), [drift-check](../../drift-check/SKILL.md), [fail-closed](../../fail-closed/SKILL.md), [clean-git](../../clean-git/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md)

## Entry Criteria

Scheduled repository health audit, onboarding a project after [milpa-setup](../../milpa-setup/SKILL.md), pre-release audit, or after observing CI/local drift or dirty-tree test failures.

## Ordered Steps

### 1. Audit `AGENTS.md` / `CLAUDE.md` Rule Coverage
Apply [rule-coverage](../../rule-coverage/SKILL.md) using [verify-rule-coverage.py](../../../scripts/verify-rule-coverage.py):
- Verify every normative rule in `AGENTS.md` (and `CLAUDE.md` if present) declares either:
  - `[gate: <path>#<id>]` resolving to a real, active executable check, OR
  - `[prose: <reason>]` honestly admitting human enforcement.
- Flag broken gate references, stale script paths, and untagged "must / never" prose.
- Identify `[prose:]` rules linked to recent regressions and promote them into executable `[gate:]` checks.

### 2. Verify Hooks vs. CI Parity
Apply [drift-check](../../drift-check/SKILL.md):
- Diff local developer scripts, git hooks, and CI workflows side by side.
- Flag checks that run only in CI (late surprise) or only locally (unverified on merge), plus steps silently muted with `|| true`, `--no-verify`, or `continue-on-error: true`.
- Confirm pinned tool versions match across local version files (`.nvmrc`, `.python-version`, `go.mod`, `rust-toolchain.toml`, `composer.json`) and CI images.

### 3. Check Lockfile and Dependency Drift
Run the strict locked check matching each stack present in the repo:
- **TypeScript / JS:** `pnpm install --frozen-lockfile` or `npm ci --ignore-scripts --dry-run`
- **Python:** `uv lock --check` / `poetry check --lock`
- **Go:** `go mod verify` and clean `go mod tidy -diff`
- **Rust:** `cargo check --locked`
- **PHP:** `composer validate --strict`

Flag unpinned floating tools or unverified remote scripts pulled dynamically during CI.

### 4. Verify Zero-Write Test Isolation
Apply [fail-closed](../../fail-closed/SKILL.md):
- Confirm `git status --porcelain` is empty before running checks.
- Run the full local verification and test suite.
- Re-run `git status --porcelain` immediately afterward and assert **exact empty output** (zero modified tracked files, zero leftover caches, temp databases, snapshots, or coverage dumps inside the working tree).

### 5. Run Privacy, Secrets, and Attribution Scan
Apply [clean-git](../../clean-git/SKILL.md):
- Scan tracked files and recent commit history for:
  - Credentials, API tokens, private keys, or committed `.env` files
  - Hardcoded personal home directories, private hostnames, or internal staging URLs
  - Forbidden AI attribution trailers or unsigned commits where signing is required
  - Missing license files or mismatched package metadata

### 6. Prove Hygiene Gates with a Negative Control
Apply [frame-check-control](../../frame-check-control/SKILL.md) and [principle-mutate](../../principle-mutate/SKILL.md):
- Test at least one single-fault mutation in an isolated temp copy (for example, inject an untagged rule into a temp copy of `AGENTS.md` and confirm `verify-rule-coverage.py` exits non-zero).
- Record scorecard findings and exact remediations in `.evidence/` and update `HANDOFF.md` ([decision-ledger](../../decision-ledger/SKILL.md)).

## Hygiene Scorecard Output

| Check Area | Command / Evidence | Status | Blocking Findings |
|---|---|---|---|
| Rule coverage (`[gate:]`/`[prose:]`) | `verify-rule-coverage.py` + negative control | PASS / FAIL | Untagged or dead refs |
| Hooks vs. CI parity | Local scripts vs. CI workflow audit | PASS / FAIL | Drift or muted steps |
| Lock & toolchain drift | Strict locked check + runtime versions | PASS / FAIL | Unpinned or skewed locks |
| Zero-write test isolation | `git status --porcelain` after full suite | PASS / FAIL | Dirty or untracked paths |
| Privacy, secrets & git hygiene | Pattern scan + signature/history check | PASS / FAIL | Leaks or attribution flags |

## Stop Conditions

- **Escalate immediately** if a live credential or private key appears in git history — coordinate revocation before rewriting history or pushing.
- **Never** silence a failing hygiene check with ignore-lists without documenting a bounded decision in `.decisions/`.
