---
name: principle-mutate
description: "Applies the atomic principle to mutate rather than merely read source code, using controlled execution and single-fault injections to validate assumptions, tests, linters, and bug fixes. Use whenever tempted to prove runtime behavior from static reading alone."
---

# Principle: Mutate, Don't Read

**Law:** Never answer by reading source text what only execution can prove. Reading code produces hypotheses; injecting a controlled mutation and observing the runtime response produces evidence.

## Why Static Reading Misleads

Inspecting source files feels fast, yet regularly produces false confidence:

- The function you read may be dead code, shadowed by another export, or skipped by routing/middleware.
- A green test suite may mock away the exact unit under test or assert a tautology that passes regardless of behavior.
- A linter, type checker, or CI gate may silently ignore a directory due to a glob typo.
- A compiled binary or cached bundle may lag behind the source file you are looking at.

Suspect the instrument before trusting the finding.

## Three Core Mutation Patterns

### 1. Single-Fault Negative Control (Prove the Check)

Before trusting a green test, validator, or CI gate, inject **one deliberate fault** that breaks the target invariant:

- Invert an authorization check, drop a required header, or return a wrong status code.
- Corrupt a schema field, break a link, or violate a rule the checker claims to enforce.
- Run the exact check command. If it still passes, the check is theater — fix the check before trusting it ([`frame-check-control`](../frame-check-control/SKILL.md)).

### 2. Reproducer-First Bug Proof (Prove the Fix)

Before patching a bug, write a minimal test or standalone reproducer that **fails** on the unpatched code ([`shift-left`](../shift-left/SKILL.md)). Apply the minimal fix and observe the exact same command flip from red to green. A bug fix without an observed red-to-green transition is an unverified guess.

### 3. Path-Reachability Probe (Prove Execution)

When uncertain whether a hook, config flag, migration, or fallback branch executes in practice, test it with a controlled fault or observable assertion in a disposable run instead of arguing from static control-flow graphs.

## Rules for Safe Mutation

1. **Mutate one variable at a time:** changing multiple things at once makes it impossible to know which fault caused the failure.
2. **Isolate the mutation:** run mutations inside a temporary copy, dedicated test harness (`tmp_path` / `mktemp -d`), or an isolated worktree so the live working tree suffers zero collateral writes ([`fail-closed`](../fail-closed/SKILL.md)).
3. **Restore and verify cleanliness:** if a temporary edit is used to test a check locally, revert immediately and confirm `git status` and `git diff` are clean before proceeding.
4. **Log both sides:** record the mutated failure output alongside the clean passing output in `.evidence/` so reviewers can verify the instrument actually bit.

## Mutation Catalog by Surface

Pick the narrowest single-fault mutation that directly violates the invariant you claim to have verified:

| Verification Surface | Claimed Invariant | Single-Fault Mutation | Expected Failure Signal |
|---|---|---|---|
| **Authorization / Scope** | Unauthorized caller receives `403` | Bypass guard or drop tenant filter | Security test fails with `200` instead of `403` |
| **Input Validation** | Malformed payload rejected | Return `valid = true` unconditionally | Validation test fails expecting rejection |
| **CLI / Exit Codes** | Bad flag exits non-zero | Force `exit(0)` on parse error | CLI contract test fails expecting non-zero exit |
| **Linter / Rule Checker** | Untagged rule rejected in CI | Strip one `[gate:]` tag in temp copy | Checker exits non-zero naming the untagged rule |
| **Link / Schema Check** | Broken links or schemas fail | Corrupt one link or required field in temp copy | Validator rejects the exact corrupted target |

## Anti-Patterns to Reject

- **Reasoning by inspection alone:** concluding "this middleware clearly blocks anonymous requests" by reading three files without executing a request against it.
- **Tautological controls:** introducing a syntax error instead of a behavioral fault; a parse failure proves the compiler runs, not that your assertion works.
- **Unreverted mutations:** mutating files directly in the live repo without cleaning up or verifying `git diff` is empty afterward.

## Minimal Mutation Script Pattern

Prefer automated, zero-residue mutations inside a disposable temp directory so every run is repeatable and leaves the repository untouched:

```bash
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
cp -R . "$WORK/repo"
# Inject ONE targeted fault in "$WORK/repo" (never in the live checkout)
# Run the exact verifier command against "$WORK/repo" and assert non-zero exit
```

## When Static Inspection Suffices

Static reading is appropriate for understanding architecture, tracing candidates before forming a hypothesis, or checking trivial textual rules (such as license headers). Even for static rules, mutate one intentional violation once to prove your automated rule checker catches it.

## Related

- [Frame / Check / Control](../frame-check-control/SKILL.md)
- [Shift-Left Validation](../shift-left/SKILL.md)
- [Principle: Epistemic Honesty](../principle-honesty/SKILL.md)
- [Guide: Writing Negative Controls](../../docs/guide/03-negative-controls.md)
- [Core Doctrine](../../docs/doctrine.md)
