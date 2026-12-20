# Playbook: Bug Fix

Turn a reported defect into a minimal failing reproducer, prove the test catches the exact fault, land a surgical fail-closed fix, and verify up the shift-left ladder.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [shift-left](../../shift-left/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [drift-check](../../drift-check/SKILL.md), [fail-closed](../../fail-closed/SKILL.md), [ratchet](../../ratchet/SKILL.md), [clean-git](../../clean-git/SKILL.md)

## Entry Criteria

A concrete defect or regression is reported or isolated via [investigation.md](./investigation.md) and code modification is authorized.

## Ordered Steps

### 1. Baseline Drift Check
Apply [drift-check](../../drift-check/SKILL.md):
- Confirm `git status --porcelain` is clean (or explicitly scoped) and `HEAD` matches the target branch.
- Verify dependencies, lockfiles, and build outputs are synchronized so you are not debugging stale artifacts.

### 2. Shift-Left Minimal Reproducer
Apply [shift-left](../../shift-left/SKILL.md):
- Do **not** start by running slow end-to-end suites or fanning out speculative patches.
- On any reproducible P0 defect, halt broad fan-out immediately and shrink the failure into the smallest deterministic reproducer:
  - **TypeScript / JS:** `vitest run <file> -t "<case>"` or `node --test <file>`
  - **Python:** `pytest <file>::<test_name> -vv`
  - **Go:** `go test ./<pkg> -run <TestName> -count=1`
  - **Rust:** `cargo test <test_name> -- --exact`
  - **PHP:** `phpunit --filter <TestName>`
- Pin exact inputs, random seed, timezone, or clock so the failure reproduces 100% deterministically.

### 3. Lock the Failing Check and Negative Control
Apply [frame-check-control](../../frame-check-control/SKILL.md) and [principle-mutate](../../principle-mutate/SKILL.md):
- **Frame:** state the exact invariant violated by the bug.
- **Pre-fix red proof:** run the new regression test *before* editing production code and confirm it fails **for the exact defective behavior** (not an import error, setup typo, or unrelated assertion).
- Record the pre-fix failure output honestly per [principle-honesty](../../principle-honesty/SKILL.md); never hide or rewrite pre-fix failure evidence.

### 4. Ratchet Check Before Editing Heavy Modules
Check the target module against [ratchet](../../ratchet/SKILL.md):
- If the file or function is already oversized, deeply nested, or duplicated, pause and run [ratchet-cut.md](./ratchet-cut.md) in its own dedicated commit first.
- Never bury a broad refactor inside a bug-fix commit.

### 5. Apply a Surgical, Fail-Closed Root-Cause Fix
Apply [fail-closed](../../fail-closed/SKILL.md):
- Fix the broken invariant at its source rather than layering symptom workarounds at callers.
- Ensure malformed inputs, missing auth/scope, or unexpected fallback branches fail closed (explicit refusal or safe full validation) rather than silently succeeding.
- Keep the diff tightly scoped to the root cause and regression coverage.

### 6. Climb the Shift-Left Verification Ladder
Run checks from cheapest to heaviest ([shift-left](../../shift-left/SKILL.md)):
1. New regression test (now green) + sibling unit tests.
2. Static analysis, typechecker, and linter (`tsc`, `ruff`/`mypy`, `go vet`, `clippy`, `phpstan`).
3. Full relevant unit and integration suites.
4. **Negative-control check:** if you added a new guard or validator, verify a single-fault mutation still trips the test, then revert the mutation cleanly. See [03-negative-controls.md](../../../docs/guide/03-negative-controls.md).
5. **Zero-write check:** run `git status --porcelain` after tests and confirm zero stray or modified artifacts outside the intentional diff.

### 7. Clean Commit and Escalation
Apply [clean-git](../../clean-git/SKILL.md): commit with a signed English message stating root cause, reproducer, and verification commands. For high-risk fixes, hand off to [maker-pair.md](./maker-pair.md) or [sealed-audit.md](./sealed-audit.md) before pushing.

## Required Fix Evidence

```text
Reproducer (pre-fix):  <exact command> -> FAIL (<exact error>)
Root cause:            <file:line> — <concise mechanism>
Verification (post):   <exact shift-left commands> -> PASS (exit 0)
Negative control:      <fault injected> -> FAIL as expected, reverted cleanly
Working tree:          git status --porcelain -> clean after test run
```

## Stop Conditions & Anti-Patterns

- **Stop** after two failed attempts to fix the same defect — drop back to [investigation.md](./investigation.md) and re-frame the root cause.
- **Never** skip, weaken, or delete an existing test to make CI pass ([principle-honesty](../../principle-honesty/SKILL.md)).
- **Never** claim a fix works without running the pre-fix failing reproducer and observing it flip from red to green.
