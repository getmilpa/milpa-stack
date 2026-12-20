---
name: ratchet
description: "Enforces a language-agnostic structural complexity ratchet by landing a dedicated behavior-preserving reduction commit before adding code to loaded modules and keeping net complexity deltas at or below zero. Use before editing large files, long functions, or complex modules."
---

# Structural Complexity Ratchet

> **Cut before you add. Complexity moves in one direction unless you explicitly pay for every new line.**

Codebases rot through "just 25 more lines" appended to already-loaded files. The Structural Complexity Ratchet flips the default: before adding new behavior to a heavy module, land a **dedicated cut commit first** so the file gets simpler, smaller, and clearer before it carries new responsibilities — targeting a **net delta ≤ 0** across the change.

## When to Use

- Before adding a feature or non-trivial branch to a file that is already heavy (e.g., `> 300` lines, a function `> 50` lines, deep nesting `>= 4`, or duplicated logic blocks).
- Before refactoring a hot module where reviewers need to separate cleanup from behavioral changes.
- Whenever repeated bug fixes cluster in the same large file or monolithic function.

## Tracked Structural Metrics

Measure all four metrics consistently before, after the cut commit, and after the final commit:

| Metric | What It Measures | Portable Measurement Examples |
|---|---|---|
| **Executable Statements / Branches** | Effective logic density & cyclomatic complexity | TS: `eslint complexity` / AST count; Python: `radon cc` / `ruff C901`; Go: `gocyclo`; Rust: `clippy::cognitive_complexity`; PHP: `phpmetrics` / AST node count |
| **Max Function Length** | Lines or statements in the longest function/method | AST line span or linter max-lines-per-function rule |
| **File Size (LOC)** | Non-blank, non-comment lines in the target file | `wc -l`, `tokei`, `scc`, or language AST counter |
| **Duplication / Clones** | Repeated logic blocks within or across sibling files | `jscpd`, duplicate helper audit, shared-branch diff |

## Core Procedure

### 1. Capture Baseline Metrics

Record exact numbers for every loaded target file **before editing**:

```text
Target: src/billing/invoice.ts
Baseline -> LOC: 412 | Max fn: 94 lines | Statements: 218 | Clones: 3 blocks
```

### 2. Land a Dedicated Cut Commit First

Create a **pure, behavior-preserving reduction commit** *before* implementing the feature or fix:

- Delete dead branches, unused parameters, stale flags, and obsolete fallbacks.
- Collapse duplicated conditional blocks into a single cohesive helper or data table.
- Flatten nested `if`/`else` pyramids with early returns and guard clauses.
- Replace hand-rolled boilerplate with an existing standard library or repo primitive.
- **Do NOT change externally observable behavior** in the cut commit.

### 3. Prove Equivalence on the Cut Commit

Run the existing unit/contract suite plus a targeted check ([frame-check-control](../frame-check-control/SKILL.md)) confirming zero regressions, then commit the cut on its own (`refactor(<scope>): cut complexity in <module> before <change>`).

### 4. Land the Feature or Fix Commit

Implement the requested change on top of the leaner module in a separate commit. Reviewers can now verify the structural cleanup independently from the behavioral diff.

### 5. Emit the Before / After Receipt

Re-measure the exact same four metrics and include the receipt in the commit notes or review summary:

```text
Target: src/billing/invoice.ts
Metric          | Baseline | After Cut | Final | Net Delta
----------------|----------|-----------|-------|----------
File LOC        |      412 |       326 |   368 |       -44 (<= 0)
Max fn (lines)  |       94 |        42 |    44 |       -50 (<= 0)
Statements      |      218 |       171 |   195 |       -23 (<= 0)
Clone blocks    |        3 |         0 |     0 |        -3 (<= 0)
```

- **Default rule**: `Net Delta <= 0` across tracked metrics.
- **Explicit justified budget (exception only)**: if a genuinely new capability cannot stay `<= 0` even after cutting dead weight, declare an explicit numeric budget (e.g., `+35 statements max`), state *why* growth is structural, and document the follow-up boundary or extraction threshold.

## Verification Checklist

- [ ] Baseline metrics were captured before editing the loaded module.
- [ ] The reduction commit contains **zero behavioral changes** and passes all existing tests.
- [ ] The feature/fix landed in a separate commit on top of the cut commit.
- [ ] Before / after-cut / final receipt is recorded for statements, max function length, file size, and duplication.
- [ ] Net delta is `<= 0`, or an explicit justified budget with rationale is documented.

## Anti-Patterns to Refuse

- **Code golfing**: cramming statements onto single unreadable lines or stripping useful names just to shrink `wc -l`.
- **Shell-game splitting**: moving 200 lines of untouched spaghetti into three tightly coupled helper files while increasing total statements and indirection.
- **Mixed mega-commits**: combining a 300-line structural refactor with a behavioral change in one commit so nobody can audit either.
- **Deleting tests or comments to fake a cut**: hiding complexity instead of reducing executable branches and clones.
- **Silent drift**: growing an already-bloated module with "we'll clean it up later" (later rarely comes).

## Related Doctrine & Skills

- Doctrine overview: [docs/doctrine.md](../../docs/doctrine.md) and [docs/guide/05-ratchet-and-gates.md](../../docs/guide/05-ratchet-and-gates.md)
- Proof of equivalence: [frame-check-control](../frame-check-control/SKILL.md)
- Ratchet & refactor workflows: [ratchet-cut playbook](../milpa-mode/playbooks/ratchet-cut.md) and [refactor playbook](../milpa-mode/playbooks/refactor.md)
