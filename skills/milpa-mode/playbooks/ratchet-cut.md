# Playbook: Ratchet Cut

Land a dedicated, behavior-preserving complexity-reduction commit *before* feature or fix work so net statements, long functions, and duplicated blocks stay `≤ 0`.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [ratchet](../../ratchet/SKILL.md), [shift-left](../../shift-left/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [principle-honesty](../../principle-honesty/SKILL.md), [clean-git](../../clean-git/SKILL.md)

## Entry Criteria

Triggered automatically before [feature.md](./feature.md) or [bug-fix.md](./bug-fix.md) whenever a target module is already overloaded, or during planned complexity paydown. See [05-ratchet-and-gates.md](../../../docs/guide/05-ratchet-and-gates.md).

## Common Ratchet Triggers

| Signal | Typical Threshold (Adjust per Repo) | Action |
|---|---|---|
| Oversized file | Exceeds repo ceiling (e.g., > 400–600 LOC) | Split by cohesive domain boundary |
| Long function | Exceeds local cap (e.g., > 50–80 lines) | Extract pure helpers / flatten guards |
| Deep nesting | Branch depth ≥ 4 or high cyclomatic score | Convert to early returns / dispatch tables |
| Duplicate blocks | Repeated non-trivial branches (≥ 2 copies) | Consolidate into one tested helper |

## Ordered Steps

### 1. Confirm Baseline Drift and Safety Net
- Run [drift-check](../../drift-check/SKILL.md) to verify clean `HEAD`, matching locks, and passing baseline tests on the target module.
- Confirm deterministic fast tests cover the module ([shift-left](../../shift-left/SKILL.md)). If coverage is missing on critical branches, add characterization assertions first — do not cut blindly.

### 2. Record Exact Before-Metrics
Measure target files with language-native tooling before editing a single line:
- **TypeScript / JS:** statement/line counts, `eslint` complexity rules, clone check (`jscpd`), `tsc --noEmit`.
- **Python:** `ruff`, `radon cc`, line/function counts, `mypy`.
- **Go:** `gocyclo`, `go vet`, function line counts.
- **Rust:** `cargo clippy` complexity lints, function line counts.
- **PHP:** `phpstan`, `phpmd` / cyclomatic complexity and line counts.

Capture exact numbers (total statements/LOC, max function lines, count of functions over threshold, duplicate blocks).

### 3. Apply Subtraction-First Cuts (Zero Feature Additions)
Reduce surface area strictly without altering observable behavior:
- Delete dead code, unreachable branches, unused parameters, and retired flags.
- Flatten deep conditionals with early returns and fail-closed guard clauses ([fail-closed](../../fail-closed/SKILL.md)).
- Collapse repeated conditional or switch chains into concise lookup tables or pure helpers.
- Split monolithic functions along cohesive data boundaries so the upcoming change lands cleanly without bloating the file.
- Keep **zero** new feature flags, **zero** behavioral changes, and **zero** speculative abstractions.

### 4. Prove Parity and Net Delta `≤ 0`
Apply [frame-check-control](../../frame-check-control/SKILL.md) and [principle-honesty](../../principle-honesty/SKILL.md):
- Re-run the exact unchanged test suite and static checks (exit `0`).
- Re-run the exact same metric commands from Step 2 and compute deltas:
  - `Δ statements / LOC ≤ 0`
  - `Δ functions over length/complexity cap ≤ 0`
  - `Δ duplicated blocks ≤ 0`
- Confirm tests perform zero collateral writes (`git status --porcelain` shows only intended edits).

### 5. Land the Dedicated Ratchet Commit
Apply [clean-git](../../clean-git/SKILL.md):
- Stage and commit **only** the ratchet cut (signed commit, clear English message including the before → after metric summary).
- Only *after* this commit is clean and verified, proceed to [feature.md](./feature.md) or [bug-fix.md](./bug-fix.md) on top of it.

## Required Metric Evidence

```text
Target:           <module path(s)>
Statements / LOC: <before> -> <after> (delta <= 0)
Long functions:   <before> -> <after> (delta <= 0)
Duplicate blocks: <before> -> <after> (delta <= 0)
Verification:     <exact test + lint commands> -> exit 0
```

## Stop Conditions & Anti-Patterns

- **Stop** if a cut requires altering public behavior or breaks an existing test — undo and reassess rather than relaxing tests.
- **Never** game line counts by cramming statements onto single unreadable lines or stripping necessary error checks ([fail-closed](../../fail-closed/SKILL.md)).
- **Never** combine the ratchet cut with the downstream feature or bug fix in the same commit.
