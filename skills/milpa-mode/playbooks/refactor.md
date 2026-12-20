# Playbook: Refactor

Execute a strictly behavior-preserving structural change backed by before/after parity proof and zero semantic drift.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [ratchet](../../ratchet/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [principle-mutate](../../principle-mutate/SKILL.md), [principle-honesty](../../principle-honesty/SKILL.md), [clean-git](../../clean-git/SKILL.md)

## Entry Criteria

Restructuring modules, extracting abstractions, replacing internal data structures, or reorganizing boundaries where **external behavior must remain unchanged**. (If the sole goal is shrinking complexity immediately before a feature or fix, prefer [ratchet-cut.md](./ratchet-cut.md).)

## Ordered Steps

### 1. Freeze Behavioral Invariants and Non-Goals
Before touching any file, enumerate the exact parity surface:
- **Frozen contracts:** public API signatures, CLI flags and exit codes, JSON/wire schemas, error types/messages, telemetry keys, ordering guarantees, and latency/memory envelopes.
- **Explicit non-goals:** zero feature additions, zero opportunistic bug fixes mixed into structural commits. If a latent defect surfaces during refactoring, log it and fix it separately under [bug-fix.md](./bug-fix.md).

### 2. Baseline Drift Check and Before-State Parity Harness
Apply [drift-check](../../drift-check/SKILL.md) and [frame-check-control](../../frame-check-control/SKILL.md):
- Confirm a clean tree and passing baseline tests on `HEAD`.
- Capture characterization tests or golden input/output fixtures covering the refactored surface *before* modifying production code:
  - **TypeScript / JS:** `vitest` / `node --test` snapshot or contract tests + `tsc --noEmit`
  - **Python:** `pytest` parametrized golden tests + `mypy` / `pyright`
  - **Go:** table-driven `go test -race ./...` + `go test -bench`
  - **Rust:** `cargo test` golden assertions + `cargo clippy -- -D warnings`
  - **PHP:** `phpunit` / `pest` data-provider tests + `phpstan analyse`
- Record baseline complexity metrics (file LOC/statements, max function length, cyclomatic complexity, duplicate blocks) and benchmark numbers if performance-sensitive.

### 3. Prove the Parity Harness Is Not Blind
Apply [principle-mutate](../../principle-mutate/SKILL.md):
- Introduce a deliberate 1-line semantic mutation inside the target code (invert a condition, drop an output field, alter sort order, or skip a guard).
- Run the parity harness and verify it **fails** on the injected mutation.
- Revert the mutation immediately and confirm the suite returns to green. If the mutation went undetected, strengthen characterization tests *before* refactoring.

### 4. Apply Pure, Incremental Structural Cuts
- Execute small, mechanical, easily reviewable transformations (extract cohesive module, invert dependency, unify duplicate branches, simplify state transitions).
- Run the fast shift-left suite ([shift-left](../../shift-left/SKILL.md)) after each cut so accidental behavior shifts surface within seconds.
- Separate mechanical file moves/renames from logic consolidation in distinct commits so `git diff` stays auditable.

### 5. Verify After-State Parity and Complexity Delta
Apply [ratchet](../../ratchet/SKILL.md) and [principle-honesty](../../principle-honesty/SKILL.md):
- Re-run the exact unchanged before-state characterization tests, static checks, and benchmarks.
- **Zero relaxed assertions:** treat any failing existing test as unintended semantic drift unless proven to assert a strictly private implementation detail (document any test-only adjustment explicitly).
- Verify structural metrics improved or held (`net statements / long functions / clones ≤ 0`) and `git status --porcelain` stays empty after test execution ([fail-closed](../../fail-closed/SKILL.md)).

### 6. Clean Commits and Review
Apply [clean-git](../../clean-git/SKILL.md): commit purely structural changes with explicit before/after metric deltas. Route cross-module refactors through [maker-pair.md](./maker-pair.md) before pushing.

## Parity Evidence Matrix

| Check | Before Refactor | After Refactor | Requirement |
|---|---|---|---|
| Characterization / golden suite | Green + mutation-tested | Green (unchanged assertions) | 100% parity |
| Static analysis & types | Clean (exit 0) | Clean (exit 0) | Zero new warnings |
| Complexity / clone metrics | Baseline recorded | Measured post-cut | Net delta `≤ 0` |
| Working-tree isolation | Clean after tests | Clean after tests | Zero collateral writes |

## Stop Conditions & Anti-Patterns

- **Stop** if a refactor forces changing a public API or observable error contract — that is a behavior change, not a refactor; escalate and record in `.decisions/`.
- **Never** bundle a bug fix or new feature inside a refactor commit; reviewers cannot separate accidental regressions from intended changes.
- **Never** weaken characterization tests or golden snapshots to hide unintended drift.
