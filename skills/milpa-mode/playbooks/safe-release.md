# Playbook: Safe Release

Ship a verified version with GPG-signed commits and annotated tags, race-safe merges, zero force-pushes or tag rewrites, and a live unpinned cattle install check against the public registry.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [safe-release](../../safe-release/SKILL.md), [clean-git](../../clean-git/SKILL.md), [drift-check](../../drift-check/SKILL.md), [principle-cattle](../../principle-cattle/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [decision-ledger](../../decision-ledger/SKILL.md)

## Entry Criteria

Changes have passed all verification gates (and received Auditor `APPROVED` via [sealed-audit.md](./sealed-audit.md) when paired) and are ready to merge, tag, and publish.

## Non-Negotiable Release Guardrails

- **Never** use `--force`, `--force-with-lease` on protected/shared branches, or `--admin` to bypass required checks or branch protection.
- **Never** delete, overwrite, or move an already published tag (`vX.Y.Z`) — if a published release has a defect, ship `vX.Y.(Z+1)`.
- **Never** claim a release works based solely on the local dev tree or pinned path overrides; prove it on a fresh cattle install from the live registry.

## Ordered Steps

### 1. Pre-Flight Parity and Drift Check
Apply [drift-check](../../drift-check/SKILL.md) and [clean-git](../../clean-git/SKILL.md):
- Confirm clean working tree (`git status --porcelain` empty) and verified CI green on the exact candidate `HEAD` SHA.
- Confirm version parity across manifests, lockfiles, changelog, and release notes (`package.json`, `pyproject.toml`, `Cargo.toml`, `composer.json`, Go module path).
- Confirm zero leaked credentials, private paths, or AI attribution trailers in diffs or commit messages.

### 2. Merge Safely with Exact Head Guard
- Merge the approved PR via ordinary squash or fast-forward merge pinned to the exact verified commit SHA:
  - Example: `gh pr merge <pr> --squash --match-head-commit <expected-sha>`
- Fetch and verify local `main` matches `origin/main` before tagging. Confirm merge commit signature and green CI on `main`.

### 3. Cut Signed Release Commit and Annotated GPG Tag
Apply [safe-release](../../safe-release/SKILL.md):
- If a release-bump commit is needed, sign it (`git commit -S`) with a clear English message.
- Create a GPG-signed annotated tag on the exact verified commit:
  - `git tag -s vX.Y.Z -m "Release vX.Y.Z"`
- Verify signatures locally (`git tag -v vX.Y.Z` and `git verify-commit HEAD`) before pushing.
- Push commit and tag explicitly (`git push origin main && git push origin vX.Y.Z`) — never `git push --tags` blindly.

### 4. Wait for Publish Pipeline and Registry Propagation
- Monitor the release workflow until the exact artifact/version resolves cleanly in the target registry.
- Inspect the published tarball/wheel/crate/package manifest to confirm dev fixtures, caches, and private files were excluded.

### 5. Fresh Unpinned Cattle Install Verification
Apply [principle-cattle](../../principle-cattle/SKILL.md) and [frame-check-control](../../frame-check-control/SKILL.md) inside a brand-new disposable directory outside the repo (`/tmp/cattle-release-...`) with zero local overrides:

| Ecosystem | Fresh Unpinned Registry Install | Version & Smoke Verification |
|---|---|---|
| **TypeScript / JS** | `npm init -y && npm install <pkg>` | Check resolved `package-lock.json` = `X.Y.Z`; run smoke + invalid-input test |
| **Python** | `uv init && uv add <pkg>` | Check `uv.lock` / `pip show <pkg>` = `X.Y.Z`; import + CLI negative control |
| **Go** | `go mod init tmp/cattle && go get <mod>@latest` | Check `go.mod` = `vX.Y.Z`; compile & run smoke + error path |
| **Rust** | `cargo init && cargo add <crate>` | Check `Cargo.lock` = `X.Y.Z`; `cargo run` smoke + invalid input |
| **PHP** | `composer require <vendor/pkg>` | Check `composer show <vendor/pkg>` = `vX.Y.Z`; run smoke + negative control |

- Run at least one **negative control** against the installed artifact confirming invalid usage fails closed as documented, then remove the disposable directory cleanly.

### 6. Record Release Evidence
Apply [decision-ledger](../../decision-ledger/SKILL.md): record merged SHA, `git tag -v` output, resolved registry version, and cattle test results in `.evidence/`, then update `HANDOFF.md`.

## Stop Conditions

- **Abort before tagging** if `HEAD` SHA drifts, GPG verification fails, or CI is red/pending.
- **Cut a patch release** (never move the tag) if the cattle install reveals packaging, dependency, or runtime breakage after publish.
