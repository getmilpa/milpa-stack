---
name: principle-honesty
description: "Enforces epistemic honesty in engineering verification by freezing thresholds before runs, preserving pre-fix failure evidence, separating observations from verdicts, and explicitly declaring limitations. Use in all evidence logs, reviews, benchmarks, and incident reports."
---

# Principle: Epistemic Honesty

**Law:** Report what actually happened, not what you hoped would happen. Never relax a frozen threshold after seeing a failure, never hide pre-fix runs, separate raw observations from verdicts, and name every limitation explicitly.

## Four Non-Negotiable Practices

### 1. Freeze Criteria Before Running

Define pass/fail thresholds — latency ceilings, complexity budgets, oracle assertions, test scope, or token limits — **before** executing the check.

- If a run fails a frozen threshold, the verdict is `FAIL`.
- If you believe the threshold itself was miscalibrated, record the failure as-is, document why the threshold should change in `.decisions/` ([`decision-ledger`](../decision-ledger/SKILL.md)), bump the spec version, and execute a fresh run from scratch.

### 2. Never Hide Pre-Fix or Red Runs

Do not delete, overwrite, or cherry-pick failed runs to present a spotless timeline. Keeping pre-fix failures alongside post-fix passes in `.evidence/` proves two essential things:

- The problem was real and reproducible before the fix.
- The reported pass rate reflects every trial executed, not a curated survivor subset.

### 3. Separate Observation from Verdict

Keep raw evidence physically separate from interpretation in every report, PR description, and evidence file:

- **Observation:** exact commands run, commit SHA, runtime versions, exit codes, raw counts, and verbatim error excerpts.
- **Verdict:** `PASS`, `FAIL`, or `INCONCLUSIVE`, plus your root-cause hypothesis clearly labeled as a hypothesis until proven by mutation ([`principle-mutate`](../principle-mutate/SKILL.md)).

Never say "all tests pass" when only a filtered subset ran, integration tests were skipped, or key collaborators were mocked out. State the exact command and scope.

### 4. Declare Limitations Explicitly

Every completion report and audit verdict must list what was **not** verified:

- Untested operating systems, runtimes, feature flags, or load levels.
- Checks skipped due to missing credentials, sandbox boundaries, or offline environments.
- Unproven assumptions or prose-only rules lacking executable gates ([`rule-coverage`](../rule-coverage/SKILL.md)).

An unrun check is `UNVERIFIED`, never an implied `PASS`.

## Red-Flag Rationalizations

Stop immediately if you catch yourself thinking any of the following:

| Rationalization | Honest Action |
|---|---|
| "Probably flaky; let's re-run until green." | Log the failure, capture the seed/environment, and diagnose non-determinism. |
| "It missed the budget by 3%, close enough." | Report `FAIL` against the frozen threshold; do not move the goalpost silently. |
| "Small diff, I read it carefully, no need to test." | Run the check or explicitly mark the change `UNVERIFIED`. |
| "That error looks unrelated to my patch." | Report the failure verbatim and isolate whether it exists on `HEAD` before proceeding. |

## Honest Verdict Template

Structure every verification report, audit reply, and evidence summary so raw facts can never blur into wishful conclusions:

```markdown
### Observations (Raw)
- **Commit:** `<sha>` (`clean` working tree)
- **Commands executed:** `<exact command>` -> exit `0` (42 passed, 0 skipped)
- **Pre-fix failure:** `<exact command>` on `<base-sha>` -> exit `1` (`AssertionError: ...`)
- **Negative control:** single-fault mutation `<description>` -> exit `1` (`<expected error>`)

### Verdict
- **Status:** `PASS` | `FAIL` | `INCONCLUSIVE`
- **Root-cause classification:** `<proven cause or clearly labeled hypothesis>`

### Limitations and Unverified Surfaces
- Explicitly list every platform, integration, scale threshold, or check not executed.
```

## Pre-Report Honesty Check

Before publishing a verdict, PR summary, or benchmark table, verify all four:

1. Were pass/fail criteria frozen before execution?
2. Are exact commands, SHAs, and raw outputs separated from the verdict?
3. Are pre-fix and failed runs preserved transparently?
4. Are unverified surfaces and limitations explicitly named?

## Related

- [Frame / Check / Control](../frame-check-control/SKILL.md)
- [Blind Eval](../blind-eval/SKILL.md)
- [Decision Ledger](../decision-ledger/SKILL.md)
- [Principle: Mutate, Don't Read](../principle-mutate/SKILL.md)
- [Core Doctrine](../../docs/doctrine.md)
