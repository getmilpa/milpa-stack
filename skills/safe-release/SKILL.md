---
name: safe-release
description: "Ships GPG-signed releases, checks registry parity, and proves live installs on fresh cattle environments. Use when cutting version tags, merging release PRs, publishing packages, or auditing public distribution."
disable-model-invocation: true
---

# Safe Release

A release is not complete when CI passes on the source repository. A release is complete only when a signed, immutable tag matches the published registry artifact and installs cleanly on a fresh, unpinned cattle environment.

## When to Use

- Merging a release PR to the default branch.
- Cutting a version tag (`vX.Y.Z`) and publishing to npm, PyPI, Packagist, crates.io, Go module proxy, or an OCI registry.
- Auditing whether a live published version matches its tagged source commit.

## Non-Negotiable Prohibitions

1. **Never force or bypass controls:** do not run `git push --force`, `git push --force-with-lease` on release branches, or `--admin` merge overrides to skip required checks or branch protection.
2. **Never move a public tag:** once a tag is pushed to a public remote, treat it as immutable. Never run `git tag -f` or delete and re-create a published tag. If a tag is defective, fix the cause and cut `vX.Y.(Z+1)`.
3. **Never release from a dirty or unreviewed tree:** every release commit must be clean, GPG-signed, and reviewed (use [`sealed-review`](../sealed-review/SKILL.md) for high-impact changes).
4. **Never trust source CI as proof of distribution:** registry metadata, build provenance, tarball contents, and fresh installs must be verified directly after publishing.

## Release Procedure

### 1. Pre-Flight Hygiene and Drift Check

- Confirm clean working tree and exact remote alignment using [`drift-check`](../drift-check/SKILL.md).
- Confirm verified git identity and GPG signing config without `-c` overrides using [`clean-git`](../clean-git/SKILL.md).
- Confirm version bumps, changelog entries, lockfiles, and manifest metadata agree on `vX.Y.Z`.

### 2. Merge with Exact Head-Commit Pinning

Merge release PRs with an ordinary squash pinned to the exact reviewed head SHA so no unreviewed commit slips in during the merge race:

```bash
gh pr merge <PR_NUMBER> --squash --match-head-commit <REVIEWED_HEAD_SHA>
```

Pull the updated default branch with `git pull --ff-only` and record the resulting merge SHA.

### 3. Cut and Verify a Signed Annotated Tag

Tag the exact default-branch SHA with an annotated GPG signature, verify it locally, and push only that tag:

```bash
git tag -s vX.Y.Z <MERGED_SHA> -m "Release vX.Y.Z"
git tag -v vX.Y.Z
git push origin vX.Y.Z
```

### 4. Verify Public Registry Parity

Wait for the target registry to index `vX.Y.Z`, then inspect the published metadata directly (npm registry view, PyPI JSON endpoint, Packagist package metadata, `cargo info`, or OCI manifest digest). Verify:

- Published version equals `vX.Y.Z`.
- Source reference, commit SHA, or artifact digest matches the signed tag.
- Required runtime files are present and private/test/dev files are excluded.
- Dependency bounds match the released manifest.

### 5. Prove a Fresh Unpinned Cattle Install

Follow [`principle-cattle`](../principle-cattle/SKILL.md): create a disposable directory outside the repository (`mktemp -d`), install the package unpinned from the public registry, confirm `vX.Y.Z` resolved, run a smoke test against the public entrypoint, and remove the disposable directory.

```bash
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
cd "$WORK"
# Example (adapt to ecosystem: npm, uv/pip, composer, cargo, go):
npm init -y && npm install <package-name>
node -e "import('<package-name>').then(m => console.log(Object.keys(m)))"
```

### 6. Record Release Evidence

Record the verification using [`frame-check-control`](../frame-check-control/SKILL.md) and [`decision-ledger`](../decision-ledger/SKILL.md):

- **Frame:** version, target commit SHA, registries checked, cattle OS/runtime version.
- **Check:** outputs of `git tag -v`, registry parity query, and fresh cattle install + smoke test.
- **Control:** confirm the verifier fails on a fault (e.g., mismatched checksum or unsigned tag fails `git tag -v`).
- **Verdict:** `PASS` only when tag signature, registry parity, and cattle install all succeed.

## Failure and Recovery

If registry parity or cattle installation fails:

1. Stop immediately; do not delete or move `vX.Y.Z`.
2. Reproduce the packaging or runtime defect in a minimal cattle test.
3. Patch the root cause, prove the fix with a negative control, and ship `vX.Y.(Z+1)`.

## Related

- [Safe Release Playbook](../milpa-mode/playbooks/safe-release.md)
- [Clean Git](../clean-git/SKILL.md)
- [Drift Check](../drift-check/SKILL.md)
- [Principle: Cattle, Not Pets](../principle-cattle/SKILL.md)
- [Core Doctrine](../../docs/doctrine.md)
