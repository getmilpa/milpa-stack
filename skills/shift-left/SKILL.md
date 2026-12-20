---
name: shift-left
description: "Orders verification along a shift-left validation ladder from cheapest deterministic checks to expensive runs, enforcing the P0 stop-and-reproduce rule before fanning out parallel work. Use when debugging defects, planning test execution, or running large matrices and multi-agent sweeps."
---

# Shift-Left Validation Ladder

> **Never pay for an expensive layer to discover a failure a cheaper deterministic layer can catch in milliseconds.**

Running full CI pipelines, browser E2E suites, container matrices, or parallel agent sweeps before local deterministic checks pass wastes time, hides root causes in noise, and multiplies broken outputs. Shift-left moves defect discovery as far down the cost ladder as possible and halts fan-out the instant a foundational failure appears.

## When to Use

- Fixing any bug, regression, or failing CI job.
- Designing the test plan for a feature, refactor, or cross-module migration.
- Before launching a test matrix, multi-version build, benchmark suite, or parallel subagent batch.
- Whenever a test run fails and you need to isolate root cause rapidly.

## The Validation Ladder

Climb strictly from **L0** upward. Do not advance to rung `N+1` while rung `N` is red or unverified.

| Rung | Layer | Typical Cost | Purpose | Examples (TS / Python / Go / Rust / PHP) |
|---|---|---|---|---|
| **L0** | Static & Syntax | `< 5s` | Types, syntax, lint, schema shape | `tsc --noEmit`, `ruff check`/`mypy`, `go vet ./...`, `cargo check`, `phpstan analyse` |
| **L1** | Unit & Contract | `< 10s` | Pure logic, parser contracts, boundary invariants | `vitest run <file>`, `pytest -k <expr>`, `go test ./pkg/...`, `cargo test --lib`, `phpunit --filter <name>` |
| **L2** | Single Disposable Reproducer | `5–30s` | Exact minimal reproduction of 1 failing flow or integration seam | One temp-dir CLI script, single HTTP/DB fixture test, single container smoke run |
| **L3** | Targeted Matrix | `30s–3m` | Affected workspaces, runtime versions, feature flags | Monorepo affected tests, `pytest` module dir, `go test -race ./...`, `cargo test --all-features` |
| **L4** | Full CI & Fresh Install | `2–15m` | Repo-wide suite, browser E2E, packaging, clean cattle install | Full CI pipeline, Playwright/E2E, fresh unpinned install in clean directory |
| **L5** | Expensive / Non-Deterministic / Prod | Minutes–Hours | LLM evals, multi-agent sweeps, load tests, canary/production | Blind eval batches, soak tests, staged production rollouts |

## Core Procedure

### 1. Sanity-Check the Workshop First

If L0 or L1 contradicts the visible source code, stop guessing and run [drift-check](../drift-check/SKILL.md) to verify lockfiles, installed dependencies, and git base state before debugging phantom failures.

### 2. Run L0 → L1 Before Touching Anything Expensive

- Validate syntax, types, and static analyzers first (L0).
- Execute targeted unit and contract tests covering the changed module (L1).
- Never push commits "to let CI check types" when L0 runs locally in seconds.

### 3. Enforce the P0 Stop-and-Reproduce Rule

Whenever a **P0 defect** appears — crash, data corruption, broken core contract, security boundary bypass, or deterministic failure in any case of a batch or matrix:

1. **Halt fan-out immediately**: stop launching remaining matrix legs, benchmarks, or parallel agent runs. Do not "let the other 19 jobs finish" over a broken foundation.
2. **Collapse to 1 minimal L1/L2 reproducer**: strip away unrelated modules, fixtures, and harnesses until a single fast, zero-external-dependency command reproduces the exact failure deterministically.
3. **Prove the reproducer fails before patching**: record the red exit code and failure message (this becomes the baseline for [frame-check-control](../frame-check-control/SKILL.md)).
4. **Patch and prove recovery**: apply the minimal fix, confirm the L1/L2 reproducer turns green, and verify with a single-fault negative control.
5. **Only then resume climbing**: re-run L0 → L1 → L2 → L3 → L4 → L5 in order.

### 4. Gate Parallel Fan-Out on a Green Canary

Before launching any `N`-way sweep (multi-repo edits, matrix runs, or evaluation batches), run **1 representative canary case** end-to-end through L2/L4. Fan out to `N` only after the canary passes cleanly with zero environment or contract errors.

### Example: P0 Stop-and-Reproduce in Action

```text
Observed : Leg 1 of 12 in integration matrix fails with "schema version mismatch" (P0).
Wrong    : Let legs 2..12 finish for 15 minutes and patch blindly from CI logs.
Right    : 1. Cancel remaining matrix legs immediately.
           2. Create 1 minimal L2 script in a temp dir invoking the schema loader on fixture A -> fails in 0.4s.
           3. Fix loader, confirm L0 static + L1 unit + L2 reproducer pass, and verify negative control.
           4. Re-run 1 canary leg cleanly, then resume the full 12-leg matrix.
```

## Verification Checklist

- [ ] L0 static checks pass cleanly with zero new warnings or suppression hacks.
- [ ] L1 unit and contract tests for affected modules pass locally.
- [ ] Every bug fix has a minimal deterministic L1/L2 reproducer captured red-before-fix and green-after-fix.
- [ ] Any P0 failure observed during a sweep halted fan-out immediately until isolated and fixed.
- [ ] At least 1 canary case passed before fanning out parallel jobs or expensive L5 runs.
- [ ] Upper rungs (L3/L4) ran only after lower rungs were green.

## Anti-Patterns to Refuse

- **Shotgun fan-out**: launching 10 parallel test jobs or subagents before verifying a single case succeeds.
- **CI-as-compiler**: pushing speculative commits to remote CI to discover syntax or type errors catchable at L0.
- **Ignoring P0 noise**: continuing a benchmark or matrix run after the first case crashes with a core contract error.
- **Speculative patching**: editing production code to "see if it fixes it" without first building a reproducible L1/L2 failure.
- **Silencing L0**: adding `@ts-ignore`, `# type: ignore`, `#[allow(...)]`, or broad lint disables to bypass a static failure.

## Related Doctrine & Skills

- Doctrine overview: [docs/doctrine.md](../../docs/doctrine.md)
- Epistemic verification: [frame-check-control](../frame-check-control/SKILL.md)
- Pre-flight drift checks: [drift-check](../drift-check/SKILL.md)
- Clean-room validation: [principle-cattle](../principle-cattle/SKILL.md)
- Bug-fix workflow: [milpa-mode bug-fix playbook](../milpa-mode/playbooks/bug-fix.md)
