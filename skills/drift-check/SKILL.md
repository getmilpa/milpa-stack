---
name: drift-check
description: "Measures the three kinds of workshop drift—declared-vs-installed dependencies, lockfile-vs-registry parity, and checkout-vs-remote git state—before trusting any green or red test run. Use before debugging failures, benchmarking, auditing branches, or cutting releases."
---

# Workshop Drift Check

> **Before trusting a green pass or chasing a red failure, prove your workshop matches reality.**

Hours of debugging evaporate when a developer investigates a "mystery failure" caused by stale `node_modules/`, an outdated `.venv/`, a path-linked local override, or a local `main` branch ten commits behind remote. Equally dangerous, a green test run on drifted dependencies or an unpushed local patch gives false confidence right before shipping. Measure all three kinds of drift upfront.

## When to Use

- Before trusting a failing test run during debugging or incident triage.
- Before trusting a green verification pass prior to sealing a review bundle or cutting a release.
- After switching branches, pulling upstream changes, or upgrading toolchains/runtimes.
- Whenever local behavior diverges from CI or another teammate's machine.

## The Three Kinds of Workshop Drift

| Drift Kind | What Diverges | Typical Failure Mode |
|---|---|---|
| **1. Declared vs. Installed** | Manifest + lockfile vs. actual files in `node_modules/`, `.venv/`, `vendor/`, build cache, or active runtime binary | False greens from stale installed versions; phantom reds after branch switch or missing reinstall |
| **2. Lockfile vs. Registry** | Local lockfile / path overrides / cached tarballs vs. what live registries (npm, PyPI, Go proxy, crates.io, Packagist) serve fresh | Passes locally via symlink or stale cache; breaks every external user on fresh install |
| **3. Checkout vs. Remote** | Local `HEAD`, dirty working tree, local tags, or stale base branch vs. remote `origin` | Testing yesterday's `main`, auditing the wrong SHA, or shipping with uncommitted/unfetched changes |

## Core Procedure

### 1. Measure Checkout-vs-Remote Drift (Git Topology)

Refresh remote refs without mutating your working tree and inspect divergence:

```bash
git fetch --prune --tags
git status --short --branch
git rev-list --left-right --count HEAD...@{u}   # ahead / behind tracking branch
git rev-list --left-right --count HEAD...origin/main
git submodule status 2>/dev/null || true
```

- Flag any dirty working tree, untracked files that alter builds, stale base branch, mismatched submodule SHA, or local tag diverging from remote.

### 2. Measure Declared-vs-Installed Drift (Local Environment)

Verify active runtime binaries (`which`, `--version`) and run non-mutating lock/integrity checks for your stack:

- **TypeScript / JS**: `pnpm install --frozen-lockfile --offline` or `npm ci --dry-run` (plus verify `node -v` matches `.nvmrc` / `engines`).
- **Python**: `uv sync --frozen --dry-run` or `pip check` + verify active interpreter matches project `.venv`.
- **Go**: `go version`, `go mod verify`, and check `git diff -- go.mod go.sum` after `go list ./...`.
- **Rust**: `rustc --version` and `cargo check --locked --offline`.
- **PHP**: `php -v`, `composer validate --strict`, and check installed `vendor/composer/installed.json` against `composer.lock`.

Also detect stale compiled artifacts (`dist/`, `build/`, `.next/`, `target/`, `__pycache__/`) when test output contradicts source edits.

### 3. Measure Lockfile-vs-Registry Drift (Supply-Chain Parity)

Required before publishing packages, triaging user install bugs, or finalizing release candidates:

- Inspect manifests for accidental local `file:`, `link:`, `path` repository overrides, or unreleased git-SHA pins.
- Check whether locked versions exist unaltered (not yanked, unpublished, or checksum-mismatched) in the authoritative registry.
- For release verification, confirm behavior on a **fresh unpinned install** in a clean disposable directory ([principle-cattle](../principle-cattle/SKILL.md)).

### 4. Reconcile Explicitly Before Testing

Record a concise drift summary (`git: clean, 0 behind origin/main | deps: locked & matched | registry: clean`). If any drift is found, reconcile it first and only **then** execute the [shift-left](../shift-left/SKILL.md) validation ladder.

| Detected Drift | Safe Reconciliation Action | Never Do Instead |
|---|---|---|
| **Checkout behind remote** | Rebase or merge updated base branch cleanly; sync submodules (`git submodule update --init`) | Debug failures against a stale local base |
| **Dirty working tree** | Inspect, commit intentionally, or stash/discard noise before testing | Run benchmarks or seal bundles over untracked edits |
| **Declared != Installed** | Reinstall strictly from lockfile (`npm ci`, `pnpm install --frozen-lockfile`, `uv sync --frozen`, `composer install`) and purge stale build dirs | Run unfrozen `update` or ignore mismatched runtime shims |
| **Lockfile != Registry** | Remove local path/link overrides, publish or yank-fix properly, and prove on a fresh clean-room install ([principle-cattle](../principle-cattle/SKILL.md)) | Ship after testing only a local symlink |

## Verification Checklist

- [ ] `git fetch --prune` ran and ahead/behind counts against tracking and base branches are known.
- [ ] Working tree cleanliness (`git status --porcelain`) and submodule SHAs were verified.
- [ ] Runtime version and installed dependencies match the repo's manifest and lockfile with zero drift.
- [ ] No unintended local path overrides, symlinks, or stale build caches contaminate execution.
- [ ] For releases or consumer-bug triage, live registry parity was verified on a fresh clean install.

## Anti-Patterns to Refuse

- **Debugging before fetching**: hunting a "regression" on a week-old local checkout already fixed on `origin/main`.
- **Trusting dirty dev trees**: claiming "tests pass" while untracked patches or stale `node_modules/`/`vendor/` sit on disk.
- **Path-repo illusion**: verifying a library release via a local symlink override instead of the published registry artifact.
- **Unfrozen reinstalls during triage**: running bare `npm install` or `composer update` mid-investigation, silently upgrading dependencies and erasing the original state.
- **Ignoring runtime shims**: assuming CI's Node/Python/Go/Rust/PHP version matches local without checking `which` and `--version`.

## Related Doctrine & Skills

- Doctrine overview: [docs/doctrine.md](../../docs/doctrine.md)
- Clean-room cattle testing: [principle-cattle](../principle-cattle/SKILL.md)
- Validation order & shipping: [shift-left](../shift-left/SKILL.md) and [safe-release](../safe-release/SKILL.md)
- Triage & audit workflows: [incident-triage playbook](../milpa-mode/playbooks/incident-triage.md) and [repo-hygiene playbook](../milpa-mode/playbooks/repo-hygiene.md)
