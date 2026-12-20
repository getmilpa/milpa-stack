---
name: blind-eval
description: "Designs and executes rigorous AI and agent evaluations with blind user-facing prompts, frozen external oracles, single-fault negative controls, hard budgets, and an honest root-cause taxonomy. Use when benchmarking models, agent harnesses, prompts, or developer experience."
disable-model-invocation: true
---

# Blind Eval

An evaluation that leaks internal hints, lets the evaluated agent see or modify the grader, retries silently on failure, or relaxes thresholds after inspecting results measures nothing. This skill enforces empirical rigor on every AI and agent benchmark.

## Five Non-Negotiable Rules

### 1. Blind User-Facing Prompts (Anti-Spoiler Check)

Write task prompts strictly from the perspective of an external user who has only public documentation and observable inputs. Before launching any trial, audit every prompt and remove:

- Internal class, module, or file names not part of the public contract.
- Hints about hidden edge cases tested by the oracle ("make sure to handle null bytes").
- Private conventions, expected internal architecture, or copies of oracle assertions.

### 2. Frozen External Oracle

- Store the grading harness and assertions outside the agent's writable workspace (read-only mount or external directory evaluated only after the agent finishes).
- Compute and record the oracle's `sha256sum` before trial #1.
- Never edit the oracle after seeing a failure without bumping the benchmark version and re-running the full baseline from scratch.

### 3. Single-Fault Negative Control Calibration

Before running real trials, calibrate the frozen oracle using [`principle-mutate`](../principle-mutate/SKILL.md):

- Run the oracle against a known-good reference (must `PASS`).
- Run the oracle against at least one single-fault broken solution per critical requirement (missing validation, wrong exit code, stubbed output, bypassed invariant) and confirm the oracle rejects every single fault.
- An oracle that cannot fail a broken submission is invalid and must be fixed before benchmarking.

### 4. Pre-Registered Hard Budgets

Freeze all run limits before trial #1 and record them in the eval frame:

- Maximum tool/API calls, token ceiling, and wall-clock timeout per trial.
- Retry policy (default: `0` automatic re-rolls; report exact pass@k if running multiple trials).
- Fresh cattle workspace per trial per [`principle-cattle`](../principle-cattle/SKILL.md) so no cached files, history, or side effects leak between runs.

Exceeding a budget or hitting timeout is a real failure, never a silent discard.

### 5. Honest Root-Cause Taxonomy

Classify every trial outcome into exactly one category. Never omit, hide, or silently re-label failed trials ([`principle-honesty`](../principle-honesty/SKILL.md)):

| Verdict | Meaning |
|---|---|
| `PASS` | Met every frozen external oracle assertion within pre-registered budgets on a blind prompt. |
| `PRODUCT_BUG` | The library, CLI, or system under test behaved incorrectly or violated its documented contract. |
| `DX_CONTRACT_GAP` | The product behaved correctly, but public docs, error messages, types, or defaults misled a competent user/agent. |
| `HARNESS_ENV` | External infrastructure failed (container crash, network outage, broken sandbox). Must cite raw logs; never counted as `PASS`. |
| `MODEL_CEILING` | Clean harness, working product, and clear docs, yet the model failed to reason, implement, or finish within budget. |

## Execution Workflow

1. **Freeze Frame & Oracle:** lock prompts, budgets, model/harness versions, and oracle `SHA-256` hash in `.evidence/`.
2. **Calibrate Oracle:** run reference pass + single-fault negative controls and log outputs.
3. **Run Blind Trials:** spawn each trial in a fresh disposable cattle directory with zero access to the oracle.
4. **Grade Externally:** execute the frozen oracle against each trial output outside the agent session.
5. **Publish Full Ledger:** report aggregate rates alongside every individual trial verdict, budget usage, failure class, and pre-fix runs.

## Pre-Run Frame Template

Commit this minimal frame before trial #1 (e.g. `.evidence/NNNN-eval-frame.md`):

```markdown
- **Benchmark version:** v1.0
- **Oracle path & SHA-256:** `<external-oracle-path>` (`<sha256>`)
- **Prompts audited for spoilers:** yes (zero internal symbols, hints, or assertions)
- **Hard budgets per trial:** max 40 tool calls, 120k tokens, 300s wall-clock, 0 retries
- **Cattle setup:** fresh `mktemp -d` per trial, unpinned public install
- **Calibration controls:** reference PASS; 3 single-fault controls FAIL as expected
```

## Anti-Spoiler Quick Audit

Before running trial #1, confirm all four answers are **yes**:

- Could a real user who never saw the source repo write this exact prompt?
- Is the oracle completely unreadable and unwritable from the agent's workspace?
- Did at least one single-fault mutation fail the oracle?
- Are budgets, versions, and oracle checksums committed before the first run?

## Related

- [Blind Eval Playbook](../milpa-mode/playbooks/blind-eval.md)
- [Frame / Check / Control](../frame-check-control/SKILL.md)
- [Principle: Cattle, Not Pets](../principle-cattle/SKILL.md)
- [Principle: Mutate, Don't Read](../principle-mutate/SKILL.md)
- [Principle: Epistemic Honesty](../principle-honesty/SKILL.md)
- [Decision Ledger](../decision-ledger/SKILL.md)
