# milpa-stack

**Language-agnostic Agent Skills and rigorous engineering doctrine for AI-assisted software development.**

`milpa-stack` distills the Milpa & Greenhouse engineering doctrine—forged across 40+ repositories, 650+ architecture decisions, and 1,300+ verified evidence records—into portable, composable [Agent Skills](https://agentskills.io). It works across **TypeScript, Python, Go, Rust, PHP, and infrastructure repositories** with zero framework lock-in.

Installable across **Antigravity**, **Codex**, **Claude Code**, **Cursor**, **OpenCode**, and **Pi**.

---

## Install

```bash
# Universal Agent Skills CLI (Claude Code, Codex, Cursor, OpenCode, Pi, Antigravity)
npx skills add getmilpa/milpa-stack

# Antigravity native plugin
agy plugin install https://github.com/getmilpa/milpa-stack
```

Harness-specific setup and invocation details:
- **Antigravity**: installs directly via `plugin.json`; see [docs/harness/antigravity.md](docs/harness/antigravity.md).
- **Codex**: orchestrator and heavy skills ship `agents/openai.yaml` with `allow_implicit_invocation: false` so startup context stays lean while explicit invocation works on demand; see [docs/harness/codex.md](docs/harness/codex.md).
- **Claude Code**: packaged with `.claude-plugin/plugin.json` pointing to `./skills/`; see [docs/harness/claude-code.md](docs/harness/claude-code.md).
- **Cursor**: packaged with `.cursor-plugin/plugin.json` pointing to `./skills/`; see [docs/harness/cursor.md](docs/harness/cursor.md).

---

## Core Thesis & Eight Doctrine Pillars

Coding agents rarely fail because they cannot write syntax. They fail because they trust uncalibrated green checks, grow complexity silently, blur builder and reviewer roles, leak local state, or ship against dirty workspaces instead of fresh installs.

`milpa-stack` encodes **eight falsifiable engineering laws** (full specification in [docs/doctrine.md](docs/doctrine.md)):

| # | Pillar | Core Law |
|---|---|---|
| 1 | **D³ Epistemic Discipline** | Follow `Frame / Check / Control / Verdict`. Never trust a green check until a single-fault negative control proves it rejects a real failure. |
| 2 | **Shift-Left Validation Ladder** | Run cheapest deterministic layers first. Stop parallel fan-out immediately on any reproducible P0 defect and isolate a minimal reproducer before patching. |
| 3 | **Structural Ratchet** | Before modifying a heavy module, land a dedicated behavior-preserving cut commit so net complexity, statements, long functions, and clones stay `<= 0`. |
| 4 | **Maker / Auditor & Sealed Review** | Separate builder from line-by-line auditor via a frozen branch, exact diff, commit log, `SHA256SUMS`, and standalone bundle verifier. Zero push or release before APPROVED. |
| 5 | **Fail-Closed Boundaries** | Shortcuts and fallbacks that cannot verify identity or scope must deny or fall back to full validation. Tests run isolated with zero collateral writes to the live tree. |
| 6 | **Enforce or Admit It** | Every rule in `AGENTS.md` / `CLAUDE.md` declares either an executable `[gate: path#id]` or an honest `[prose: reason]`, checked in both directions. |
| 7 | **Safe Release & Cattle Verification** | Signed commits and annotated tags, ordinary merges with head-commit guards, never `--force`/`--admin` or mutating public tags, verified on a fresh unpinned registry install. |
| 8 | **Blind Evals & Epistemic Honesty** | Evaluate with blind user-facing prompts, frozen external oracles, pre-registered hard budgets, and honest root-cause taxonomy without relaxing thresholds. |

---

## Skill Index (17 Skills)

Every skill works standalone and composes cleanly under `milpa-mode`.

### Orchestration & Setup

| Skill | Purpose |
|---|---|
| [`milpa-mode`](skills/milpa-mode/SKILL.md) | Central engineering router and 12 task playbooks (investigation, bug fix, feature, refactor, ratchet cut, sealed audit, maker pair, safe release, blind eval, incident triage, repo hygiene, overnight goal). |
| [`milpa-setup`](skills/milpa-setup/SKILL.md) | Bootstrap `milpa-stack` conventions in any repository: rule-coverage gates, decision/evidence ledger, and harness integration. |

### Verification, Quality & Architecture

| Skill | Purpose |
|---|---|
| [`frame-check-control`](skills/frame-check-control/SKILL.md) | Enforce D³ `Frame / Check / Control / Verdict` discipline and mandatory single-fault negative controls. |
| [`shift-left`](skills/shift-left/SKILL.md) | Execute the cheapest deterministic validation layers first and halt fan-out on reproducible P0 defects. |
| [`ratchet`](skills/ratchet/SKILL.md) | Apply a language-agnostic structural complexity ratchet with dedicated pre-cut commits. |
| [`fail-closed`](skills/fail-closed/SKILL.md) | Design fail-closed auth/scope boundaries, zero-write isolated tests, and leak-free repository hygiene. |
| [`rule-coverage`](skills/rule-coverage/SKILL.md) | Audit and enforce `[gate: path#id]` vs `[prose: reason]` coverage across `AGENTS.md` and `CLAUDE.md`. |
| [`drift-check`](skills/drift-check/SKILL.md) | Verify lockfile, source, build artifact, and registry parity before trusting any green or red result. |

### Review, Governance, Shipping & Evals

| Skill | Purpose |
|---|---|
| [`sealed-review`](skills/sealed-review/SKILL.md) | Build and verify self-contained local review bundles (`REVIEW.md`, `diffs/`, `total.diff`, `commits.txt`, `SHA256SUMS`, `verify-bundle.py`). |
| [`maker-auditor`](skills/maker-auditor/SKILL.md) | Coordinate strict builder/auditor separation across paired panes, subagents, or independent sessions. |
| [`safe-release`](skills/safe-release/SKILL.md) | Execute signed releases, supply-chain parity checks, and fresh cattle-install verification from live registries. |
| [`decision-ledger`](skills/decision-ledger/SKILL.md) | Maintain lightweight `.decisions/`, `.evidence/`, and `HANDOFF.md` records for durable engineering memory. |
| [`blind-eval`](skills/blind-eval/SKILL.md) | Run anti-spoiler agent/LLM benchmarks with frozen external oracles, hard budgets, and honest failure taxonomy. |
| [`clean-git`](skills/clean-git/SKILL.md) | Enforce GPG-signed English commits, safe merges, zero unauthorized AI attribution, and clean git history. |

### Atomic Principles

| Skill | Purpose |
|---|---|
| [`principle-cattle`](skills/principle-cattle/SKILL.md) | Measure release and installation behavior only on fresh disposable installs, never dirty development trees. |
| [`principle-mutate`](skills/principle-mutate/SKILL.md) | Mutate and execute to test hypotheses; never trust static text reading over live execution. |
| [`principle-honesty`](skills/principle-honesty/SKILL.md) | Never relax frozen thresholds, cherry-pick runs, or hide pre-fix failures. |

---

## Documentation & Portable Scripts

- **Core Doctrine**: [docs/doctrine.md](docs/doctrine.md)
- **Practical Guides**: [docs/guide/README.md](docs/guide/README.md)
- **Harness Adapters**: [Antigravity](docs/harness/antigravity.md) · [Codex](docs/harness/codex.md) · [Claude Code](docs/harness/claude-code.md) · [Cursor](docs/harness/cursor.md)
- **Repository Rules (dogfooded)**: [AGENTS.md](AGENTS.md)
- **Executable Scripts (Python 3 stdlib only)**:
  - [scripts/verify-stack.py](scripts/verify-stack.py) — Self-verifier for manifests, skill frontmatter, Codex policy parity, Markdown links, rule coverage, leak scanning, and negative controls.
  - [scripts/verify-rule-coverage.py](scripts/verify-rule-coverage.py) — Portable `[gate: path#id]` / `[prose: reason]` rule-coverage checker for any repository's `AGENTS.md` or `CLAUDE.md`.
  - [scripts/seal-review.py](scripts/seal-review.py) — Seals a local git diff range into a checksummed review bundle with a standalone verifier.
  - [scripts/validate-surface.py](scripts/validate-surface.py) — Enforces the `AGENTS.md` text budget, skill routing, script syntax, hook validation, and path hygiene.

---

## Self-Verification (Dogfooding)

`milpa-stack` verifies itself and calibrates its own checks by injecting single-fault negative controls into a disposable temporary copy:

```bash
python3 -B scripts/verify-stack.py --controls
python3 -B scripts/validate-surface.py --controls
```

You can also run the standalone helpers directly in any repository:

```bash
# Audit AGENTS.md or CLAUDE.md rule coverage in any repo
python3 -B scripts/verify-rule-coverage.py --root /path/to/repo --file AGENTS.md

# Seal a local branch range for independent audit
python3 -B scripts/seal-review.py --repo /path/to/repo --base main --out /tmp/review-bundle
```

---

## License

[Apache-2.0](LICENSE) — Copyright Rodrigo Vicente, TeamX Agency.
