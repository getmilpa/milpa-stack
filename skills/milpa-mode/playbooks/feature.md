# Playbook: Feature

Design the contract and failure modes first, ratchet any overloaded target module in a separate commit, implement in thin shift-left slices, and prove both positive and negative controls.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [decision-ledger](../../decision-ledger/SKILL.md), [ratchet](../../ratchet/SKILL.md), [shift-left](../../shift-left/SKILL.md), [fail-closed](../../fail-closed/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [clean-git](../../clean-git/SKILL.md)

## Entry Criteria

Building a new user-facing capability, API endpoint, CLI subcommand, schema extension, or internal subsystem.

## Ordered Steps

### 1. Define the Contract and Failure Boundaries First
Before writing implementation code, write down the explicit contract:
- **Inputs & outputs:** exact types, schemas, CLI flags, HTTP status codes, and return shapes.
- **Compatibility:** backwards-compatibility constraints, migration path, and deprecation rules.
- **Fail-closed boundaries** ([fail-closed](../../fail-closed/SKILL.md)): specify exact behavior when auth is missing, scopes are unverified, payloads are malformed, downstream calls time out, or caches miss. Every ambiguous edge defaults to explicit refusal or safe full validation.
- **Decision record:** for irreversible choices (public schema, wire format, storage layout, new runtime dependencies), write a concise record in `.decisions/` per [decision-ledger](../../decision-ledger/SKILL.md).

### 2. Run Baseline Drift Check
Apply [drift-check](../../drift-check/SKILL.md):
- Confirm clean working tree, expected base branch, synchronized locks, and passing baseline fast checks before introducing new code.

### 3. Pre-Emptive Ratchet Cut (When Target Modules Are Loaded)
Inspect every module the feature will touch ([ratchet](../../ratchet/SKILL.md)):
- If adding this feature will grow an already large file, lengthen a heavy function, or duplicate logic, **stop** and land a behavior-preserving [ratchet-cut.md](./ratchet-cut.md) commit first.
- Keep structural debt reduction cleanly separated from feature diffs so reviewers can audit each commit on its own merits.

### 4. Implement in Thin Shift-Left Vertical Slices
Apply [shift-left](../../shift-left/SKILL.md):
1. Encode types, schemas, and interfaces first so the compiler or static analyzer validates every caller early (`tsc`, `mypy`/`pyright`, `go vet`, `cargo check`, `phpstan`).
2. Implement pure core logic decoupled from I/O so unit tests execute in milliseconds without network or disk side effects.
3. Wire transport, CLI, or storage adapters last.
4. Run the cheapest verification layer after each slice rather than batching all debugging at the end.

### 5. Prove Positive Paths AND Negative Controls
Apply [frame-check-control](../../frame-check-control/SKILL.md) and [principle-mutate](../../principle-mutate/SKILL.md):
- **Positive checks:** verify documented happy paths, defaults, and boundary inputs across unit and integration tests.
- **Negative controls:** for every new guard, parser, permission check, or validator, prove that a single-fault mutation causes the check to **fail loudly**. See [03-negative-controls.md](../../../docs/guide/03-negative-controls.md).
- **Zero-write isolation:** run the full test suite and verify `git status --porcelain` shows zero unintended writes ([fail-closed](../../fail-closed/SKILL.md)).

### 6. Document, Record Evidence, and Prepare Review
- Update user-facing docs and `AGENTS.md` `[gate: path#id]` tags if the feature adds an enforceable invariant ([rule-coverage](../../rule-coverage/SKILL.md)).
- Record verification commands and negative-control outcomes in `.evidence/` and update `HANDOFF.md`.
- Commit cleanly per [clean-git](../../clean-git/SKILL.md); for substantial or security-sensitive features, seal a review bundle via [maker-pair.md](./maker-pair.md) before pushing.

## Feature Verification Checklist

| Dimension | Required Proof |
|---|---|
| **Contract** | Types/schemas compile; error codes and edge defaults documented |
| **Ratchet** | Loaded modules cut beforehand or net complexity bounded |
| **Positive checks** | Happy paths + boundary values pass fast unit & integration suites |
| **Negative controls** | At least one single-fault mutation per new guard proven to fail check |
| **Isolation & git** | Zero collateral test writes; clean, signed, scoped commit(s) |

## Stop Conditions & Anti-Patterns

- **Stop** if requirements leave a security, data-integrity, or public API contract ambiguous — clarify before coding.
- **Never** mix opportunistic rewrites into the feature commit; split them into [ratchet-cut.md](./ratchet-cut.md) or [refactor.md](./refactor.md).
- **Never** treat happy-path tests alone as proof that newly added guards actually enforce their invariants.
