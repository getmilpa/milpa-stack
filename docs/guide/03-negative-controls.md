# 03 — Writing Negative Controls

A green test suite only proves your code did not trip the assertions you wrote. It does **not** prove those assertions would fail if your feature broke. A **single-fault negative control** tests the test: you inject one deliberate defect and prove the check rejects it.

> *"Suspect the instrument before the finding; mutate, don't read."* — [Core Doctrine](../doctrine.md)

## Why Green Suites Lie

Common failure modes that stay silently green:

- **Over-mocked tests:** mocking the exact collaborator or middleware whose contract is being verified.
- **Tautological assertions:** checking `result !== undefined` or comparing a function's output against a copy of its own buggy formula.
- **Unreached checks:** async assertions without `await`, early returns in test setup, or glob patterns that silently skip new test files.
- **Silent fallbacks:** catch blocks or default branches that swallow errors and return `200 OK` or `true`.

## The 4-Step Single-Fault Protocol

Follow [`frame-check-control`](../../skills/frame-check-control/SKILL.md) and [`principle-mutate`](../../skills/principle-mutate/SKILL.md):

1. **Frame:** State the exact invariant you claim the check enforces (e.g., *"Expired tokens are rejected with 401"*).
2. **Check:** Run the exact check command on the clean code and observe `PASS`.
3. **Control:** Inject **one single fault** violating that invariant inside an isolated copy, fixture, or temporary branch, and re-run the **exact same command**. Confirm it **FAILS for the right reason** (an assertion failure on the target invariant, not a syntax error).
4. **Restore & Verdict:** Discard the temporary mutation, confirm zero collateral writes (`git status` clean), and record both outputs in `.evidence/`.

## Multi-Language Examples

### TypeScript (Vitest / Jest)

- **Invariant:** `verifyToken` rejects expired JWTs.
- **Single-fault mutation:** temporarily flip `if (payload.exp <= now)` to `if (false)` (or test against a mutated fixture function).
- **Expected control result:** `npx vitest run tests/auth.test.ts` exits non-zero with `Expected 401, received 200`.

### Python (`pytest`)

- **Invariant:** `sanitize_csv_cell` neutralizes spreadsheet formulas starting with `=`, `+`, `-`, `@`.
- **Single-fault mutation:** return `cell` unmodified in a copy/monkeypatch (`monkeypatch.setattr(csv_mod, "sanitize_csv_cell", lambda s: s)`).
- **Expected control result:** `pytest tests/test_csv.py -k formula` exits `1` asserting `AssertionError: '=SUM(A1:A2)' was not prefixed`.

### Go (`go test`)

- **Invariant:** token-bucket middleware returns `429 Too Many Requests` once the burst limit is exceeded.
- **Single-fault mutation:** temporarily return `true` unconditionally from `limiter.Allow()` in a negative-control test or disposable worktree.
- **Expected control result:** `go test ./internal/ratelimit -run TestBurstLimit` fails with `got status 200, want 429`.

### Rust (`cargo test`)

- **Invariant:** binary frame decoder rejects truncated headers with `Err(DecodeError::Truncated)`.
- **Single-fault mutation:** return `Ok(Header::default())` when `buf.len() < HEADER_LEN`.
- **Expected control result:** `cargo test --test frame_decode truncated` fails asserting `Err(Truncated)`.

### PHP (PHPUnit)

- **Invariant:** repository query scopes records to the active `tenant_id`.
- **Single-fault mutation:** omit the `WHERE tenant_id = ?` predicate in an isolated run.
- **Expected control result:** `vendor/bin/phpunit --filter testCrossTenantReadBlocked` fails because another tenant's row is returned.

## Automating Negative Controls in Repo Validators

Linters, schema validators, and custom CI scripts deserve negative controls just as much as application code. `milpa-stack` practices this directly in [`scripts/verify-stack.py`](../../scripts/verify-stack.py):

1. Copies the repository into a disposable temp directory (`tempfile.TemporaryDirectory`).
2. Injects one targeted corruption per control (broken frontmatter, dead relative link, untagged rule in `AGENTS.md`, forbidden attribution string).
3. Runs the validator against each corrupted copy and asserts it **rejects** every fault with the expected diagnostic.

## Mistakes to Avoid

- **Mutating two things at once:** if you break both parsing and auth simultaneously, you have not proven the auth assertion caught the auth fault.
- **Accepting the wrong error:** a compile error or typo does not prove your runtime assertion works.
- **Leaving mutation residue behind:** always isolate mutations or revert immediately and check `git diff` ([`fail-closed`](../../skills/fail-closed/SKILL.md)).

## Related

- [Frame / Check / Control](../../skills/frame-check-control/SKILL.md)
- [Principle: Mutate, Don't Read](../../skills/principle-mutate/SKILL.md)
- [04 — Maker / Auditor Pairs](./04-maker-auditor.md)
