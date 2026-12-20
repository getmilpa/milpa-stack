# Playbook: Blind Eval

Evaluate agents, models, skills, or developer workflows using blind user-facing prompts, a frozen external oracle, pre-registered hard budgets, and an honest root-cause taxonomy.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [blind-eval](../../blind-eval/SKILL.md), [principle-cattle](../../principle-cattle/SKILL.md), [principle-honesty](../../principle-honesty/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [decision-ledger](../../decision-ledger/SKILL.md)

## Entry Criteria

Benchmarking whether a tool, library, skill, prompt, or model solves realistic user tasks reliably without leaking internal hints or moving goalposts after observing trial outcomes.

## Ordered Steps

### 1. Author Anti-Spoiler Blind Prompts
Apply [blind-eval](../../blind-eval/SKILL.md):
- Write each evaluation prompt strictly as a real external user would describe the task.
- **Zero spoilers:** never mention internal class names, undocumented flags, private workarounds, hidden test filenames, or grading heuristics inside the prompt.
- Pin exact public starting state (repo ref, published package version, public docs, fixture files) so every trial starts identically.

### 2. Freeze External Oracle and Pre-Register Hard Budgets
Apply [principle-honesty](../../principle-honesty/SKILL.md):
- Store the grading oracle (test suite, assertions, rubric script, golden outputs) **outside** the subject's workspace and permissions so the subject cannot read or game it.
- Pre-register all rules *before* trial #1 inside `.decisions/` or a versioned eval manifest:

```text
Eval ID / Version: <slug>-v<N>
Prompt digest:     <sha256 of blind prompt>
Oracle digest:     <sha256 of external oracle>
Hard budgets:      wall <= <Nm> | turns <= <K> | tokens/cost <= <cap> | retries = 0
Pass criteria:     <binary oracle exit 0 + zero-write / security invariants>
```

- **Freeze rule:** once trials start, never relax thresholds, drop failing trials, or edit prompts to rescue a score. If an oracle defect surfaces, void the run, fix the oracle, increment the eval version, and re-run cleanly.

### 3. Validate the Oracle with Positive and Negative Controls
Apply [frame-check-control](../../frame-check-control/SKILL.md) and [principle-mutate](../../principle-mutate/SKILL.md):
- Run the frozen oracle against a **known-broken baseline** (or untouched starter tree) and assert it scores **FAIL** with clear diagnostics.
- Run the frozen oracle against a **known-good reference solution** and assert it scores **PASS**.
- Do not score live subjects until both controls behave as expected.

### 4. Execute Trials on Clean Cattle Workspaces
Apply [principle-cattle](../../principle-cattle/SKILL.md) and [drift-check](../../drift-check/SKILL.md):
- Provision a fresh disposable workspace or container per trial with pinned runtime, CLI, and package versions (zero leftover caches or prior trial artifacts).
- Capture full metadata for every trial: subject model/version, prompt hash, oracle hash, wall time, budget usage, exit code, and raw transcript/artifact pointer.

### 5. Classify Every Outcome with Honest Root-Cause Taxonomy
Assign every trial exactly one primary label — never blame models for product defects or hide harness failures:

| Label | Meaning | Actionable Owner |
|---|---|---|
| **`PASS`** | Satisfied frozen oracle within pre-registered budgets | Baseline verified |
| **`PRODUCT_BUG`** | Subject followed valid usage, yet the product/library itself is broken | Route to [bug-fix.md](./bug-fix.md) |
| **`DX_CONTRACT_GAP`** | Docs, CLI errors, types, or defaults misled a competent user/agent | Improve docs, errors, or API contract |
| **`HARNESS_ENV`** | Timeout, sandbox fault, network flake, auth, or tooling crash outside product/subject | Fix harness; mark invalid & re-run |
| **`MODEL_CEILING`** | Clear contract and working product, yet subject failed reasoning or budgets | Track capability gap honestly |

### 6. Publish Eval Evidence
Write the full trial matrix, oracle digest, budget utilization, and taxonomy counts to `.evidence/` ([decision-ledger](../../decision-ledger/SKILL.md)). Never cherry-pick passing runs without reporting the full denominator.

## Stop Conditions

- **Abort and invalidate the batch** if a spoiler leaked into a prompt, the oracle accepted a broken baseline, or trials contaminated each other's workspace.
- **Never** retroactively reclassify a `PRODUCT_BUG` as `MODEL_CEILING` without execution evidence proving the product behaved per spec.
