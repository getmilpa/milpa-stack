# Playbook: Investigation

Read-only root-cause forensics. Produce verified evidence and falsified hypotheses without modifying repository state.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [drift-check](../../drift-check/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [principle-mutate](../../principle-mutate/SKILL.md), [principle-honesty](../../principle-honesty/SKILL.md)

## Entry Criteria

Route here when the goal is to answer *why* something fails, behaves unexpectedly, regressed, or diverges across environments — and **zero code edits** are authorized yet.

## Ordered Steps

### 1. Lock the Read-Only Boundary
- Record baseline `git status --porcelain` and `git rev-parse HEAD` before running any probe.
- Perform **zero edits** to tracked files and create **zero untracked files** inside the repository tree.
- Place temporary reproducer scripts, trace dumps, or scratch inputs strictly in an OS temp directory (`/tmp/...` or language temp dir), never inside the repo tree.

### 2. Run Drift Check First
Before trusting any failing test, log, or stack trace, apply [drift-check](../../drift-check/SKILL.md):
- Compare checked-out `HEAD` against the ref or release where the symptom was observed.
- Verify lockfiles match manifests (`pnpm-lock.yaml`, `uv.lock`, `go.sum`, `Cargo.lock`, `composer.lock`).
- Confirm runtime, compiler, and binary versions match expected versions (`node -v`, `python --version`, `go version`, `rustc -V`, `php -v`).
- Confirm build artifacts, transpiled output, or container images were not compiled from stale sources.

### 3. Frame Falsifiable Hypotheses
Follow [frame-check-control](../../frame-check-control/SKILL.md):
- State the **exact observable symptom** (command, input, exit code, error text, affected ref).
- List 2–4 competing hypotheses (`H1`, `H2`, `H3`) and specify the **exact observation** that will confirm or falsify each candidate.
- Separate *observed facts* from *inferences* — never promote an untested code-reading theory to root cause.

### 4. Test by Execution, Never Prose Alone
Apply [principle-mutate](../../principle-mutate/SKILL.md) using non-destructive probes:

| Ecosystem | Read-Only Diagnostic Probes |
|---|---|
| **TypeScript / JS** | Targeted `vitest run <file>` / `node --test`, `tsc --noEmit --explainFiles`, `NODE_OPTIONS=--trace-uncaught` |
| **Python** | `pytest -k <expr> -vv --tb=long`, `python -X tracemalloc`, `uv pip tree` |
| **Go** | `go test -v -run <Regex> -race ./...`, `go list -m all`, `go vet` |
| **Rust** | `cargo test <name> -- --nocapture`, `RUST_BACKTRACE=1`, `cargo tree` |
| **PHP** | `phpunit --filter <name> --display-errors`, `composer show --tree`, `phpstan analyse` |

- Never rely solely on comments, documentation, commit messages, or prior chat summaries to conclude what a runtime executes.
- When discriminating between two candidate causes, design a single-variable probe or negative control in scratch space so only one hypothesis matches the observed output.

### 5. Map Blast Radius and Confidence
- Trace every caller, schema consumer, or downstream workflow affected by the proven mechanism.
- Explicitly note anything still unverified (missing production logs, unavailable credentials, unexercised OS/arch) per [principle-honesty](../../principle-honesty/SKILL.md).

### 6. Verify Clean Tree and Hand Off
- Re-run `git status --porcelain` and confirm exact parity with Step 1 (zero unintended writes).
- Deliver a structured verdict and recommend the next playbook: [bug-fix.md](./bug-fix.md), [incident-triage.md](./incident-triage.md), or [refactor.md](./refactor.md).

## Required Evidence Output

| Field | Required Content |
|---|---|
| **Drift status** | `HEAD` SHA, toolchain versions, lockfile/artifact parity confirmed |
| **Observed symptom** | Exact command, input, and failure output or metric |
| **Root cause** | `file:line` mechanism backed by live execution evidence |
| **Ruled-out hypotheses** | Each alternative `H#` and the exact probe that falsified it |
| **Blast radius & next step** | Impacted components, unknowns, and recommended follow-up playbook |

## Stop Conditions & Anti-Patterns

- **Stop immediately** if reproduction requires mutating tracked files, deleting state, or hitting external production systems — ask before switching playbooks.
- **Never** sneak in a "quick fix while looking"; transitioning from investigation to edits requires explicitly switching to [bug-fix.md](./bug-fix.md).
- **Never** declare root cause from static reading alone when live execution can test the claim.
