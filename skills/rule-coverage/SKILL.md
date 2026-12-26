---
name: rule-coverage
description: "Audits AGENTS.md, CLAUDE.md, and repository rule files under the Enforce-or-Admit doctrine so every normative rule either points to an executable [gate: path#id] declaring @enforces id or honestly admits [prose: reason]. Use when editing instruction files, hardening CI, or auditing repo hygiene."
---

# Rule Coverage (Enforce or Admit It)

> **Unenforced rules are wishes. Every rule either proves its executable gate or honestly admits it is prose.**

Instruction files (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`) routinely grow into walls of wishful `NEVER` and `MUST` statements that no CI check verifies. Agents and humans drift from unenforced prose while teams falsely believe guardrails exist. The **Enforce-or-Admit** doctrine makes enforcement explicit, machine-verifiable, and impossible to fake.

## When to Use

- Adding, editing, or reviewing rules in `AGENTS.md`, `CLAUDE.md`, or repository engineering standards.
- Running a repository hygiene audit to see which rules are actually enforced by automation.
- Converting recurring review comments or post-mortem lessons into durable executable gates.

## The Tagging Contract

Every normative rule statement (containing `MUST`, `MUST NOT`, `NEVER`, `ALWAYS`, `REQUIRED`, or `DO NOT`) in tracked instruction files MUST end with **at least one** classification tag:

### 1. Automated Gate — `[gate: path#id]`

Points to a real executable script, test, or CI gate file in the repository that explicitly declares `@enforces <id>` and actively fails when the rule is violated:

```markdown
- Every public skill frontmatter MUST match its directory name. [gate: scripts/verify-stack.py#skill-frontmatter]
- Zero secrets or local home paths MAY appear in tracked files. [gate: scripts/check-hygiene.sh#no-local-paths]
```

Inside the referenced gate file, declare the exact `@enforces <id>` marker next to the check logic:

```python
# Python / Shell / YAML:
# @enforces skill-frontmatter
```

```ts
// TypeScript / Go / Rust / PHP:
// @enforces no-raw-sql-interpolation
```

### 2. Honest Prose Admission — `[prose: reason]`

When a rule cannot yet be automated (or depends on human judgment), state it honestly instead of pretending it is enforced:

```markdown
- Commit messages MUST explain why a non-obvious trade-off was chosen. [prose: semantic intent requires human/auditor review]
- Avoid unnecessary abstractions for one-off helpers. [prose: architectural judgment; enforced during line-by-line audit]
```

#### Give an exception a last day

An exception that nobody reviews becomes permanent. Add a term when the gap is temporary. The checker accepts the rule through its last day and fails the day after:

```markdown
- Migrations MUST be reversible. [prose: no checker yet | on: 2026-01-01 | ttl: 180d]
- Releases MUST pass the load test. [hold: the lab is being rebuilt | expires: 2026-03-31]
```

- `on` with `ttl` counts days from a start date. `expires` names the last valid day. Use one of the two.
- `[hold: reason | ...]` marks a rule that is suspended for now, so it always needs a term.
- A `[prose: reason]` without a term stays valid and is counted as undated. `--require-ttl` refuses it.
- A term that cannot be read fails the check. `--as-of=YYYY-MM-DD` judges another day than today (UTC).

## Core Procedure

### 1. Audit Existing Rules

Run [scripts/verify-rule-coverage.py](../../scripts/verify-rule-coverage.py) against `AGENTS.md`, or against several rule files with `--files AGENTS.md CLAUDE.md` (default: `AGENTS.md`):

- Flags every normative rule missing a valid `[gate: path#id]` or `[prose: reason]` tag.
- Verifies every `[gate: path#id]` resolves to an existing file on disk.
- Verifies the target file actually contains `@enforces <id>`.
- Reports the total, gated and prose rule counts and the number of gate files checked.
- Reports undated, in-force and expired exceptions apart, and fails on every expired one.

Audit files that share a gate in the same command. The checker groups claims by the resolved script path and marker ID, then reports each unclaimed marker once. A marker in a different script cannot satisfy a claim.

### 2. Upgrade High-Risk Prose Into Gates

Prioritize converting `[prose: ...]` rules that guard security boundaries, build integrity, release safety, or formatting contracts into deterministic `[gate: path#id]` checks run in CI.

### 3. Prove Every New Gate With a Negative Control

Writing `# @enforces my-rule` in a script satisfies traceability, **not proof**. For every newly added or modified `[gate: path#id]`:

1. Run the gate against the clean repo (Check → passes).
2. Inject **one single-fault violation** of that exact rule in a disposable copy (Control → gate fails for the expected rule ID).
3. Record the D³ verdict ([frame-check-control](../frame-check-control/SKILL.md)) before marking the rule `[gate: ...]`.

### 4. Wire Coverage Check Into CI

Ensure [scripts/verify-rule-coverage.py](../../scripts/verify-rule-coverage.py) itself runs in CI (and has a `[gate: ...]` tag in `AGENTS.md`) so untagged rules or broken `@enforces` links fail builds immediately.

## Verification Checklist

- [ ] Every normative rule in `AGENTS.md` / `CLAUDE.md` ends with `[gate: path#id]` or `[prose: reason]`.
- [ ] [scripts/verify-rule-coverage.py](../../scripts/verify-rule-coverage.py) exits `0` with zero untagged rules and zero dangling gate IDs.
- [ ] Every `[gate: path#id]` target is actually executed by CI or local verification (never an orphaned script).
- [ ] Every new or changed gate passed a single-fault negative control proving it catches violations.
- [ ] `[prose: ...]` reasons are specific and honest, not generic filler.
- [ ] Temporary gaps carry a term, and renewing one is a reviewed edit with a new reason or date.

## Anti-Patterns to Refuse

- **Theater gating**: slapping `# @enforces rule-id` onto a script that does not actually check that invariant.
- **Orphaned gates**: pointing a gate tag at a script that CI never invokes.
- **Word-lawyering**: softening `MUST NOT` into "please try to avoid" just to hide an untagged rule from the checker.
- **Blanket tags**: pointing 15 unrelated rules to one generic `#all-checks` ID so nobody knows what breaks when it fails.
- **Leaving stale gate refs**: renaming or deleting a test without updating `AGENTS.md` (caught immediately if coverage runs in CI).

## Related Doctrine & Skills

- Portable checker: [scripts/verify-rule-coverage.py](../../scripts/verify-rule-coverage.py)
- Doctrine & guide: [docs/doctrine.md](../../docs/doctrine.md) and [docs/guide/05-ratchet-and-gates.md](../../docs/guide/05-ratchet-and-gates.md)
- Negative controls for gates: [frame-check-control](../frame-check-control/SKILL.md)
- Repo audit workflow: [repo-hygiene playbook](../milpa-mode/playbooks/repo-hygiene.md)
