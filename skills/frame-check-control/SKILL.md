---
name: frame-check-control
description: "Enforces D³ epistemic discipline (Frame, Check, Control, Verdict) with mandatory single-fault negative controls before trusting any verification result. Use whenever writing checks, proving bug fixes, auditing test suites, or validating claims of correctness."
---

# Frame / Check / Control (D³ Epistemic Discipline)

> **A green check without a negative control is not evidence.**
> **Suspect the instrument before the finding; mutate, don't read.**

A passing command only proves that the command exited `0`. It does not prove that the command ran the right code, asserted the right invariant, or would fail if the system were broken. D³ epistemic discipline turns claims into reproducible proof by testing the check itself against a deliberate single-fault regression.

## When to Use

- Proving that a bug fix, security boundary, or contract change works.
- Adding a new unit test, linter rule, CI check, or migration validator.
- Auditing an existing test suite that passed suspiciously fast or on the first try.
- Investigating a mismatch between code inspection ("it looks right") and runtime behavior.

## Core Procedure

Every verification claim MUST be recorded as a four-part **D³ Evidence Block**:

### 1. Frame (Freeze the Hypothesis Before Running)

State what you are proving *before* executing anything:

- **Hypothesis**: exact invariant under test (e.g., "expired tokens return HTTP 401 and never reach the handler").
- **Target**: exact revision (`git rev-parse HEAD`), runtime version, and scope boundary.
- **Pass criteria**: concrete exit code and output signal required for a true positive.

### 2. Check (Run the Unmutated Target)

Execute the exact command against the target revision and capture:

- Command line executed (no hidden environment overrides).
- Exit status and relevant stdout/stderr excerpt.
- Confirmation that the expected assertions actually executed (zero skipped/empty test counts).

### 3. Control (Inject a Single-Fault Negative Control)

Prove the instrument can catch failure by injecting **one minimal, targeted fault** into a **disposable copy** (temporary directory or throwaway worktree — never corrupt live tracked state):

1. Introduce **one** realistic regression targeting the exact invariant under test (flip one condition, bypass one guard, corrupt one input field, or drop one schema constraint).
2. Re-run the **exact same check command** unchanged.
3. Confirm it **fails loudly for the expected reason** (the right assertion or error code triggers, not an unrelated syntax crash).
4. Discard the disposable copy and verify the live tree stayed untouched.

### 4. Verdict (Classify Honestly)

| Outcome | Check on Target | Check under Single-Fault Control | Verdict |
|---|---|---|---|
| Expected proof | Passes (`0`) | Fails for the expected reason | `PROVEN` |
| Broken check | Passes (`0`) | Still passes (`0`) or fails for wrong reason | `INVALID_INSTRUMENT` |
| Real defect | Fails (`!= 0`) | Fails (`!= 0`) | `DISPROVEN` |

If the verdict is `INVALID_INSTRUMENT`, **stop trusting the green result**. Fix the check (broken test filter, swallowed exception, stubbed dependency bypassing real code, stale compiled artifact, unreached assertion) and re-run both Check and Control.

### D³ Evidence Block Template

```text
Frame   : Reject expired JWT tokens with HTTP 401 before handler execution
Target  : commit <40-char-sha> | node 22.x | scope: middleware/auth
Check   : pnpm test -- auth.spec.ts -> exit 0 (4 assertions executed, 0 skipped)
Control : temp copy mutates `exp < now` -> `exp > now`; same cmd -> exit 1 ("Expected 401, received 200")
Verdict : PROVEN (live git status unchanged)
```

## Language-Agnostic Single-Fault Control Examples

| Ecosystem | Invariant Under Test | Check Command | Single-Fault Control Mutation | Expected Failure Signal |
|---|---|---|---|---|
| **TypeScript** | Rejects expired JWT in auth middleware | `pnpm test -- auth.spec.ts` | Invert `exp < now` check to `exp > now` in disposable copy | `Expected 401, received 200` |
| **Python** | Pydantic model rejects negative price | `pytest tests/test_pricing.py` | Remove `gt=0` field constraint on `Price.amount` | `DID NOT RAISE ValidationError` |
| **Go** | Rate limiter blocks request `N+1` | `go test -run TestRateLimit ./internal/limit` | Return `allowed = true` unconditionally on limit branch | `want 429 Too Many Requests, got 200` |
| **Rust** | Parser rejects path traversal (`../`) | `cargo test reject_traversal` | Skip `Component::ParentDir` match arm in sanitizer | `assertion failed: res.is_err()` |
| **PHP** | SQL query binds parameter safely | `vendor/bin/phpunit --filter QueryBinderTest` | Interpolate raw input string instead of bound param | `Failed asserting escaped placeholder` |

## Verification Checklist

- [ ] Frame states hypothesis, target SHA, and pass criteria *before* execution.
- [ ] Check ran the real target code path with non-zero executed assertions.
- [ ] Control injected **exactly one** fault in a disposable copy (zero live-tree residue).
- [ ] Control failed for the **specific invariant** being proven, not a syntax or import error.
- [ ] Verdict is `PROVEN`, or an `INVALID_INSTRUMENT` finding triggered instrument repair.

## Anti-Patterns to Refuse

- **Green-only reporting**: citing "all tests pass" without proving the test fails when the fix is reverted or broken.
- **Multi-fault mutations**: breaking three things at once so you cannot tell which fault caused the failure.
- **Syntax-error controls**: deleting a brace or misspelling an identifier — that only tests the compiler, not the invariant.
- **Reading instead of mutating**: claiming a check works by eyeballing its source code instead of running a fault through it.
- **Live-tree mutation**: editing tracked repository files in place to test a control and risking committed corruption.

## Related Doctrine & Skills

- Doctrine overview: [docs/doctrine.md](../../docs/doctrine.md) and [docs/guide/03-negative-controls.md](../../docs/guide/03-negative-controls.md)
- Atomic principles: [principle-mutate](../principle-mutate/SKILL.md) and [principle-honesty](../principle-honesty/SKILL.md)
- Execution order: [shift-left](../shift-left/SKILL.md)
- Isolated execution hygiene: [fail-closed](../fail-closed/SKILL.md)
