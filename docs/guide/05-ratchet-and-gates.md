# 05 — Complexity Ratchet & Rule Gates

Most codebases do not rot in one dramatic commit. They rot through dozens of "just one more `if` branch" edits and `AGENTS.md` / `CLAUDE.md` rulebooks filled with unenforceable wishful prose. `milpa-stack` stops both forms of decay with two lightweight, incremental mechanisms: the **Structural Ratchet** and **Enforce-or-Admit Rule Coverage**.

## Part 1: Adopting the Complexity Ratchet

The [`ratchet`](../../skills/ratchet/SKILL.md) skill prevents large files and functions from growing monotonically without forcing big-bang rewrites.

### The Core Rule: Cut Before You Add

Whenever you must modify a heavy module (file `> 300` lines, a function `> 50` lines, or cyclomatic complexity `> 10`):

1. **Measure the baseline first:** record file lines, longest function, cyclomatic/cognitive complexity, and duplicate blocks using your ecosystem's standard tool (ESLint complexity, `ruff`/`radon`, `gocyclo`, `clippy`, PHPStan/PMD, or line/branch counts).
2. **Land a dedicated `cut/` commit first:** follow the [Ratchet Cut playbook](../../skills/milpa-mode/playbooks/ratchet-cut.md) to extract cohesive helpers, collapse dead branches, or remove duplication **without changing observable behavior**.
3. **Prove behavioral equivalence:** run existing tests plus a negative control proving the extracted unit behaves identically.
4. **Land the feature/fix commit second:** with headroom created by the cut commit, net complexity across the pair of commits stays `<= 0`.

### Why Separate Commits Matter

Mixing structural refactoring and behavioral changes in one diff makes code review exponentially harder. A standalone `cut/` commit is trivial for an auditor to verify as behavior-preserving, and the follow-up behavioral diff stays small and surgical.

## Part 2: Enforce-or-Admit Rule Coverage

Long `AGENTS.md` and `CLAUDE.md` files create an illusion of governance: rules sound strict in prose, yet nothing stops an agent or contributor from violating them. [`rule-coverage`](../../skills/rule-coverage/SKILL.md) forces complete honesty.

### The Two Legal Tags

Every actionable rule line in `AGENTS.md` or `CLAUDE.md` MUST end with exactly one tag:

- **`[gate: path/to/file#check-id]`** — enforced by an executable test, linter, hook, or verifier script that fails CI when violated.
- **`[prose: brief reason]`** — explicitly admitted as non-mechanized human/agent judgment (not falsely presented as an automated guarantee).

A temporary gap can carry a last day, as in `[prose: no checker yet | on: 2026-01-01 | ttl: 180d]` or `[prose: no checker yet | expires: 2026-06-30]`. The checker fails the day after. A suspended rule uses `[hold: reason | ...]` and always needs a term. See [rule-coverage](../../skills/rule-coverage/SKILL.md).

### Before vs. After Example

Before (wishful prose):
```markdown
## Rules
- Never leave dead links in documentation.
- Keep commit messages concise and written in English.
- All skills must include valid YAML frontmatter.
```

After (honest, auditable coverage):
```markdown
## Rules
- Never leave dead links in documentation. [gate: scripts/verify-stack.py#markdown-links]
- Keep commit messages concise and written in English. [prose: reviewed during PR and sealed audit]
- All skills must include valid YAML frontmatter. [gate: scripts/verify-stack.py#skill-frontmatter]
```

### Running the Portable Checker

Validate rule coverage locally and in CI using [`scripts/verify-rule-coverage.py`](../../scripts/verify-rule-coverage.py):

```bash
python3 scripts/verify-rule-coverage.py --file AGENTS.md
python3 scripts/verify-rule-coverage.py --files AGENTS.md CLAUDE.md
```

The script verifies bidirectional coverage:

1. Every rule list item and every standalone normative directive after the first `##` heading ends with `[gate: path#id]` or `[prose: reason]` (tables in normative rule sections are rejected).
2. Every `[gate: path#id]` points to a real in-repo file declaring `# @enforces <id>` (or `//`, `/*`, `--`, `;` comment syntax).
3. Reverse coverage: every `@enforces <id>` declared in a referenced gate file is claimed by at least one rule.

## Incremental Adoption Plan for Existing Repos

You do not need to refactor your whole codebase on day one:

1. **Day 1 — Tag honestly:** add `[gate: ...]` to rules already enforced by linters/tests and `[prose: ...]` to the rest. Wire `verify-rule-coverage.py` into CI so coverage never regresses.
2. **Week 1 — Ratchet on touch:** enforce the pre-cut rule *only* on files you actually modify ("leave touched modules simpler than you found them").
3. **Ongoing — Promote painful prose to gates:** whenever a `[prose:]` rule gets violated twice, write a 20-line check script (with a single-fault negative control per [03 — Writing Negative Controls](./03-negative-controls.md)) and promote the tag to `[gate:]`.

## Related

- [Structural Ratchet Skill](../../skills/ratchet/SKILL.md)
- [Rule Coverage Skill](../../skills/rule-coverage/SKILL.md)
- [Repo Hygiene Playbook](../../skills/milpa-mode/playbooks/repo-hygiene.md)
- [Core Doctrine](../doctrine.md)
