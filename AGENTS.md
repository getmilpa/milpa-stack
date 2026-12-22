# AGENTS.md

Operating rules for contributors and coding agents working inside `milpa-stack`.

This repository dogfoods its own Enforce-or-Admit doctrine ([docs/doctrine.md](docs/doctrine.md)): every rule after the first `##` heading declares either an executable `[gate: path#id]` or an honest `[prose: reason]`, with zero Markdown tables in normative sections.

Verification commands:

```bash
python3 -B scripts/verify-rule-coverage.py
python3 -B scripts/verify-stack.py --controls
python3 -B scripts/validate-surface.py --controls
```

## Repository Integrity & Automated Gates

- Every normative list item and every standalone normative directive after the first `##` heading in `AGENTS.md` must end with `[gate: path#id]` or `[prose: <reason>]`, every referenced gate marker must exist in both directions, and zero Markdown tables may appear after the first `##` heading. [gate: scripts/verify-rule-coverage.py#rule-coverage]
- Root `plugin.json`, `.claude-plugin/plugin.json`, and `.cursor-plugin/plugin.json` must be valid JSON with matching `name`, `version`, `license`, `homepage`, and `repository` fields plus required harness metadata. [gate: scripts/verify-stack.py#manifest-parity]
- Every `skills/*/SKILL.md` must start with valid YAML frontmatter containing a lowercase hyphenated `name` matching its directory name and a non-empty `description`. [gate: scripts/verify-stack.py#skill-frontmatter]
- Every `skills/*/SKILL.md` that declares `disable-model-invocation: true` must ship a sibling `agents/openai.yaml` setting `allow_implicit_invocation: false`. [gate: scripts/verify-stack.py#codex-policy-parity]
- Every relative Markdown link across `README.md`, `AGENTS.md`, `docs/**/*.md`, and `skills/**/*.md` must resolve to an existing file inside the repository root. [gate: scripts/verify-stack.py#markdown-links]
- No repository text file may leak private workstation home paths, credential or secret tokens, or unauthorized AI commit attribution outside explicit ban documentation. [gate: scripts/verify-stack.py#no-private-leaks]
- Every check in `scripts/verify-stack.py` must be calibrated by single-fault negative controls via `python3 -B scripts/verify-stack.py --controls` running in an isolated temporary copy with zero writes to the live working tree. [gate: scripts/verify-stack.py#negative-controls]
- `scripts/seal-review.py` must seal a disposable git range into `REVIEW.md`, `diffs/<nn>-<short-sha>.patch`, `total.diff`, `commits.txt`, `verify-bundle.py`, and `SHA256SUMS`, and the generated verifier must pass `verify-bundle.py --controls`. [gate: scripts/verify-stack.py#seal-bundle-layout]
- `docs/harness/codex.md` must list exactly the skills whose `agents/openai.yaml` sets `allow_implicit_invocation: false`. [gate: scripts/verify-stack.py#codex-doc-parity]
- `AGENTS.md` must stay within the configured line and byte budget so new prose requires trimming existing prose. [gate: scripts/validate-surface.py#agents-budget]
- Every `skills/<name>/SKILL.md` must have valid frontmatter and be referenced by the `milpa-mode` router, with skill manifests that declare skills pointing at `./skills/`. [gate: scripts/validate-surface.py#orphan-skills]
- Every Python script under `scripts/` must compile, and every script path referenced from `skills/` or `docs/` must exist. [gate: scripts/validate-surface.py#script-surface]
- Surface scans must report zero private workstation paths and zero secret-token patterns. [gate: scripts/validate-surface.py#surface-leaks]
- Every check in `scripts/validate-surface.py` must be calibrated by single-fault negative controls via `python3 -B scripts/validate-surface.py --controls` running in an isolated temporary copy with zero writes to the live working tree. [gate: scripts/validate-surface.py#surface-controls]

## Authoring, Workflow & Epistemic Standards

- Write all skills, playbooks, documentation, scripts, and commit messages in clear English without framework or single-language lock-in. [prose: linguistic clarity and cross-stack generality are reviewed during audit]
- Keep each `SKILL.md` concise (80-160 lines) with third-person trigger descriptions, delegating deep checklists and playbooks to sibling files. [prose: progressive disclosure quality requires human or auditor judgment]
- Separate behavior-preserving complexity cuts from feature or bug-fix commits so structural complexity does not ratchet upward. [prose: commit decomposition is evaluated during review]
- Seal local review bundles with `scripts/seal-review.py` and obtain independent auditor sign-off before pushing, opening pull requests, or publishing releases. [prose: maker-auditor sequencing is enforced by operator workflow]
- Use signed commits and annotated tags, avoid force pushes or admin bypasses, and never rewrite published tags. [prose: git transport and signing policy are enforced by local git config and remote branch protection]
- Never relax frozen thresholds, hide pre-fix failures, or extrapolate release readiness from a dirty development tree instead of a fresh cattle install. [prose: epistemic honesty is verified during sealed audit]
