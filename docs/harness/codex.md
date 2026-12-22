# Codex Harness Adapter

This guide explains how to install and operate `milpa-stack` inside **Codex**, including explicit `$skill` invocation guards (`agents/openai.yaml`), sandbox discipline, and Auditor-pane workflows.

## Installation

Install `milpa-stack` into Codex using the standard Agent Skills CLI:

```bash
npx skills add getmilpa/milpa-stack
```

Codex discovers every skill under `skills/<name>/SKILL.md` and honors each skill's optional `agents/openai.yaml` invocation policy.

## Explicit Invocation Discipline (`agents/openai.yaml`)

High-impact orchestrators and release/benchmark workflows ship an `agents/openai.yaml` policy disabling implicit auto-triggering:

```yaml
policy:
  allow_implicit_invocation: false
```

Skills guarded with explicit invocation (`allow_implicit_invocation: false`):

- [`blind-eval`](../../skills/blind-eval/agents/openai.yaml) — invoke explicitly with **`$blind-eval`**.
- [`maker-auditor`](../../skills/maker-auditor/agents/openai.yaml) — invoke explicitly with **`$maker-auditor`**.
- [`milpa-mode`](../../skills/milpa-mode/agents/openai.yaml) — invoke explicitly with **`$milpa-mode`**.
- [`milpa-setup`](../../skills/milpa-setup/agents/openai.yaml) — invoke explicitly with **`$milpa-setup`**.
- [`safe-release`](../../skills/safe-release/agents/openai.yaml) — invoke explicitly with **`$safe-release`**.
- [`sealed-review`](../../skills/sealed-review/agents/openai.yaml) — invoke explicitly with **`$sealed-review`**.

Why this matters in Codex:

1. **Zero prompt bloat:** Codex does not auto-load heavy routing trees or release checklists on casual questions.
2. **Zero accidental releases or evals:** high-consequence workflows run only when you deliberately name `$safe-release` or `$blind-eval`.
3. **Lightweight skills stay seamless:** atomic skills (`clean-git`, `frame-check-control`, `drift-check`, `principle-cattle`, `principle-mutate`, `principle-honesty`) remain available both implicitly and via `$<skill-name>`.

### Example Codex Invocations

```text
$milpa-mode Investigate why pagination drops the final row on empty cursor inputs.
$safe-release Cut and verify v0.4.0 after PR #42 merges.
$blind-eval Benchmark our CLI quickstart on a fresh cattle workspace with frozen oracle v2.
```

## Sandboxed Runs & Escalation Discipline

Codex executes commands inside a strict sandbox by default, which aligns naturally with [`fail-closed`](../../skills/fail-closed/SKILL.md) and [`shift-left`](../../skills/shift-left/SKILL.md):

1. **Run sandboxed first:** execute unit tests, linters, [`scripts/verify-rule-coverage.py`](../../scripts/verify-rule-coverage.py), [`scripts/verify-stack.py`](../../scripts/verify-stack.py), [`scripts/validate-surface.py`](../../scripts/validate-surface.py), and local negative controls completely inside the sandbox.
2. **Isolate escalations to one command:** if a step genuinely needs network access (e.g., querying npm/PyPI metadata or running an unpinned cattle install in `$safe-release`) or host GPG signing (`git tag -s`), split the workflow so *only* that single command requests escalated approval — never escalate an entire shell pipeline.
3. **Never misclassify sandbox denials:** if a network or socket call fails due to Codex's sandbox policy, classify the failure as `HARNESS_ENV` (never `PRODUCT_BUG` and never silent `PASS`). Do not reinstall or mutate project files to work around a sandbox restriction.

## Codex as Auditor in a Maker / Auditor Pair

Codex excels as the independent read-only Auditor (either standalone or on the right pane of a Termita pair):

1. Receive a sealed bundle created by [`scripts/seal-review.py`](../../scripts/seal-review.py) along with base and head commit SHAs.
2. Follow the [Sealed Audit playbook](../../skills/milpa-mode/playbooks/sealed-audit.md): run `python3 -B <bundle>/verify-bundle.py --controls` inside the sandbox to verify `SHA256SUMS` and hygiene controls, inspect `REVIEW.md`, run repo tests, and audit `total.diff` line-by-line.
3. Return a crisp `APPROVED`, `CHANGES_REQUESTED`, or `BLOCKED` verdict citing exact file paths, line numbers, raw command outputs, and unverified surfaces ([`principle-honesty`](../../skills/principle-honesty/SKILL.md)).

## Related

- [01 — Quickstart](../guide/01-quickstart.md)
- [04 — Maker / Auditor Pairs](../guide/04-maker-auditor.md)
- [Antigravity Adapter](./antigravity.md)
- [Core Doctrine](../doctrine.md)
