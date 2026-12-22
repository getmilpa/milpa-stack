# The Milpa Engineering Doctrine

`milpa-stack` rests on eight operational laws distilled from shipping and auditing multi-language production software with AI coding agents. Every law applies equally to **TypeScript, Python, Go, Rust, PHP, SQL, and infrastructure codebases**.

No law here is philosophy for its own sake: each one exists to neutralize a concrete failure mode observed when autonomous or paired agents build real systems.

---

## Law 1 — D³ Epistemic Discipline (`Frame / Check / Control / Verdict`)

> *Suspect the instrument before the finding; mutate, don't read.*

A passing check proves nothing until you prove the check can fail. Every verification follows four explicit steps:

1. **Frame**: State the exact claim, scope, environment, and falsification condition before running anything.
2. **Check**: Execute live code, tests, builds, or probes against the real target. Never infer runtime behavior solely from reading source files.
3. **Control**: Inject a **single-fault negative control** into an isolated copy (break one invariant, corrupt one manifest, flip one assertion, introduce one bad input) and confirm the check rejects that exact fault with the expected diagnostic.
4. **Verdict**: Record `PASS`, `FAIL`, or `BLOCKED` based strictly on observed outputs—never extrapolating from partial runs or stale caches.

See [scripts/verify-stack.py](../scripts/verify-stack.py) for a working implementation that validates both the repository and its own negative controls.

---

## Law 2 — Shift-Left Validation Ladder & P0 Stop Rule

Run the cheapest, fastest, most deterministic validation layer first, and climb upward only after lower rungs are green:

1. **Syntax, formatting, lint, static types** (milliseconds to seconds)
2. **Pure unit tests & contract checks** (deterministic, no network)
3. **Isolated integration & filesystem/DB tests** (ephemeral fixtures)
4. **End-to-end, packaging, and fresh cattle verification** (slowest, highest fidelity)

**The P0 Stop Rule**: The moment you encounter a reproducible P0 defect (crash, security breach, silent data corruption, broken invariant, or non-deterministic failure blocking correctness):
- Halt parallel fan-out immediately—do not stack new features or wide refactors on a broken foundation.
- Isolate a **minimal, zero-dependency reproducer** that fails reliably before any fix.
- Patch only after observing the reproducer fail, then verify the reproducer passes and stays covered as a regression test.

---

## Law 3 — The Structural Ratchet

Large codebases rot one "small addition" at a time. When you must modify a heavy, deeply nested, or duplicated module:

1. Land a dedicated **behavior-preserving cut commit** first: extract cohesive helpers, delete dead code, collapse clones, and simplify branching while existing tests prove identical behavior.
2. Land the feature or bug fix in a **separate commit** on top of the cleaner structure.
3. Enforce the ratchet invariant across the workstream: net change in cyclomatic complexity, statements, long functions, and code duplication stays **`<= 0`** whenever touching legacy hotspots.

Separating structural cuts from behavioral changes keeps diffs legible to human and automated auditors alike.

---

## Law 4 — Maker / Auditor Separation & Sealed Review Bundles

The agent that wrote the code shares the same blind spots as the code it wrote. Separate execution from verification:

- **Maker**: Implements the change, runs shift-left checks and negative controls, freezes a local commit range, and seals a self-contained review bundle (`REVIEW.md`, per-commit patches, exact unified diff, commit log, `SHA256SUMS`, and standalone verifier).
- **Auditor**: Starts in a fresh context or paired session, verifies bundle checksums first, inspects the sealed diff line-by-line against invariants and security boundaries, and issues an explicit `APPROVED` or `CHANGES_REQUESTED`.
- **Hard gate**: Zero `git push`, PR creation, branch merge, or package publish occurs before the auditor's `APPROVED` on the exact sealed commit SHA.

Use [scripts/seal-review.py](../scripts/seal-review.py) to seal any git branch range into a verifiable local bundle.

---

## Law 5 — Fail-Closed Boundaries & Zero-Write Test Hygiene

Ambiguity at a trust, security, or isolation boundary must always resolve toward safety:

- **Fail closed**: Any fast path, cache lookup, auth guard, path resolver, or fallback that cannot affirmatively verify identity, integrity, or scope must either **refuse** (return an explicit error) or fall back to full authoritative validation. Never fail open.
- **Zero collateral writes**: Tests, linters, and verification scripts must run against isolated temp directories, ephemeral containers, or in-memory fixtures—producing **zero writes** to the live working tree, user home directory, global config, or production endpoints.
- **Leak hygiene**: Strip private workstation paths, credentials, internal hostnames, and unauthorized attribution before committing or sealing artifacts.

---

## Law 6 — Enforce or Admit It (Rule Coverage)

Unchecked prose guidelines in `AGENTS.md` or `CLAUDE.md` decay silently into wishful thinking. Every normative rule must tell the truth about how it is enforced:

- Every bullet rule after the first `##` heading ends with either:
  - `[gate: path#id]` — pointing to an executable script inside the repository that declares `@enforces <id>`, or
  - `[prose: <reason>]` — explicitly admitting that the rule is not mechanically enforced and explaining why.
- **Bidirectional coverage**: Every `[gate: path#id]` must resolve to an existing `@enforces <id>` marker, and every `@enforces <id>` marker in a referenced gate file must be claimed by at least one rule (no orphan gates).
- **No hidden tables**: Normative sections forbid Markdown tables so rules cannot bypass coverage tagging.

`milpa-stack` enforces this law on its own [AGENTS.md](../AGENTS.md) using [scripts/verify-rule-coverage.py](../scripts/verify-rule-coverage.py).

---

## Law 7 — Safe Release, Supply-Chain Parity & Cattle Verification

Shipping is an engineering discipline, not a victory lap:

- **Drift check first**: Before trusting any green or red signal, verify parity across lockfiles, source tree, build outputs, and upstream package registries.
- **Clean release mechanics**: Use signed commits and annotated signed tags. Land changes via ordinary merges or squashes protected by head-commit guards (`--match-head-commit`). Never use `--force`, `--admin` bypasses, or rewrite published public tags.
- **Cattle, never pets**: Measure installation and runtime quality only on **cattle**—a fresh, unpinned install from the live registry (npm, PyPI, crates.io, Packagist, Go proxy) into a clean disposable directory—never from a warm local developer checkout.

---

## Law 8 — Blind Evals, Anti-Spoiler Oracles & Epistemic Honesty

When benchmarking agents, prompts, skills, or models:

- **Blind prompts**: Task prompts must reflect realistic user requests and never leak internal conventions, hidden file paths, or oracle assertions.
- **Frozen oracles & hard budgets**: Freeze evaluation oracles, scoring rubrics, and hard resource budgets (turns, tokens, cost, timeout) before the run begins. Never relax thresholds after seeing failures.
- **Honest taxonomy**: Report pre-fix failures openly and classify every non-passing result into one explicit root cause:
  - `PASS` — meets the frozen oracle within budget
  - `PRODUCT_BUG` — defect in the software under test
  - `DX_CONTRACT_GAP` — ambiguous, missing, or contradictory public documentation or API contract
  - `HARNESS_ENV` — tooling, sandbox, network, or environment failure external to the task
  - `MODEL_CEILING` — genuine reasoning or capability limit under clean conditions

---

## Diagnostic Split — INV vs DOM

A red check is not yet a root cause. Classify the broken surface before editing code:

- **INV** is harness and tooling machinery: skill routing, manifests, `AGENTS.md` budgets, hooks, CI workflows, and gate scripts. Repair the instrument, and prove the repair with a negative control, before changing product code.
- **DOM** is domain logic and contracts: authorization decisions, API payloads, migrations, algorithms, and user-visible edge cases. Patch domain code only after a minimal reproducer fails for that contract.

If both surfaces are red, contain the DOM user impact first, then restore the INV gate so the same fault cannot ship again. See [scripts/validate-surface.py](../scripts/validate-surface.py) for the always-on INV checks.

The repository limits `AGENTS.md` to 39 lines and 5,123 bytes. Local budget flags can lower either cap. Every sibling skill needs a description and a link from the router.

The surface check parses Python and shell scripts without running them. It checks executable interpreter lines in `.githooks/` and inspects scripts in `hooks/`, `.claude/hooks/` and `.cursor/hooks/` when present. For `hooks/hooks.json`, `.claude/hooks.json` and `.cursor/hooks.json` it also checks direct local script references in command hooks. Prove hook behavior separately in a disposable checkout.

## Putting the Doctrine to Work

Start with [README.md](../README.md) to install `milpa-stack` into your harness, review how this repository dogfoods these laws in [AGENTS.md](../AGENTS.md), and run `python3 -B scripts/verify-stack.py --controls` after any change.
