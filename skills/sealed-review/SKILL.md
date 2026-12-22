---
name: sealed-review
description: "Freezes a local branch into a self-contained, SHA-256 verified review bundle with REVIEW.md, per-commit patches, total.diff, commits.txt, a standalone verifier, and negative controls. Use when sealing work for handoff or independently auditing a review bundle."
disable-model-invocation: true
---

# Sealed Review Bundle

> **Audit the exact frozen artifact that will ship — never a moving working tree or a verbal summary.**

A Sealed Review Bundle creates a cryptographic, self-contained handoff package between a **Maker** (who implements and seals on a local branch) and an **Auditor** (who independently verifies every line and authorizes push, PR, or release). Every artifact is hashed and tied to an exact git commit SHA, so nothing can drift silently between build and review.

## When to Use

- Handing off a finished feature, bug fix, or release candidate from a Maker to an Auditor ([maker-auditor](../maker-auditor/SKILL.md)).
- Auditing high-stakes changes (security boundaries, schema migrations, release engineering, public API contracts).
- Whenever review happens asynchronously across terminals, subagents, or human/agent pairs.

## Bundle Anatomy

Create the bundle **outside tracked repository files** (an ephemeral staging path or ignored bundle directory) so the working tree stays clean. [scripts/seal-review.py](../../scripts/seal-review.py) writes this layout:

```text
<bundle-dir>/
├── REVIEW.md                      # Repo, base/head SHAs, commit count, file stat, verification commands
├── diffs/<nn>-<short-sha>.patch   # One binary-safe patch per commit, chronological order
├── total.diff                     # Exact binary-safe diff for merge-base(base, head)..head
├── commits.txt                    # Exact commit metadata and log
├── verify-bundle.py               # Standalone checksum, leak, and attribution verifier
└── SHA256SUMS                     # SHA-256 checksums covering every bundle artifact
```

`verify-bundle.py --controls` is the executable negative-control mode. There is no separate `verify` or `controls` script.

## Core Procedure

### Maker Side — Sealing a Frozen Branch

1. **Freeze the branch**: ensure `git status --porcelain` is empty, the range from the merge base to the head contains at least one commit, and `HEAD` is the exact revision to audit. Do **not** push.
2. **Seal the range**: run `python3 -B scripts/seal-review.py --base <base-ref> --out <bundle-dir>`. A range with zero commits fails before the script writes any files. A valid range produces `REVIEW.md`, one `diffs/<nn>-<short-sha>.patch` per commit, `total.diff`, `commits.txt`, `verify-bundle.py`, and `SHA256SUMS`.
3. **Self-test the sealed bundle**: from the bundle directory, run `python3 -B verify-bundle.py --controls`. Once sealed, **do not edit the branch**; any change invalidates the seal and requires a fresh bundle revision.

### Auditor Side — Independent Verification

1. **Verify bundle integrity**: run `python3 -B verify-bundle.py` and confirm every file listed in `SHA256SUMS` matches, including `REVIEW.md`, `diffs/*.patch`, `total.diff`, `commits.txt`, and `verify-bundle.py`.
2. **Verify git parity**: confirm the head SHA in `REVIEW.md` matches the frozen commit, and `total.diff` matches `git diff --binary --full-index <merge-base>..<head>` byte-for-byte.
3. **Read every diff line-by-line**: inspect `total.diff` and each per-commit patch. Treat `REVIEW.md` as an index, never as proof.
4. **Execute the verifier independently**: run `python3 -B verify-bundle.py --controls` yourself. Never rely on screenshots or pasted Maker logs.
5. **Emit explicit verdict**:
   - `APPROVED`: record the exact verified head SHA and `SHA256SUMS` digest; push, PR, or release is now authorized.
   - `CHANGES_REQUESTED`: list concrete `file:line` findings and broken invariants. Do not approve partial fixes; require a freshly sealed bundle.
   - `BLOCKED`: the audit cannot proceed (checksum mismatch, dirty tree, missing controls, or a fail-open boundary). Do not approve.

## Minimum `REVIEW.md` & Auditor Verification Commands

Every `REVIEW.md` includes the immutable coordinates the Auditor checks mechanically:

```markdown
# Review Bundle
- Repo: `<repo-name>`
- Base SHA: `<40-char-base-sha>`
- Head SHA: `<40-char-head-sha>`
- Commit count: `<n>`
- File stat: `<git diff --stat summary>`
- Verification commands: `sha256sum -c SHA256SUMS`, `python3 -B verify-bundle.py --controls`
```

Standard Auditor verification sequence run from inside `<bundle-dir>`:

```bash
sha256sum -c SHA256SUMS
python3 -B verify-bundle.py
python3 -B verify-bundle.py --controls
```

## Verification Checklist

- [ ] Repository working tree is clean (`git status --porcelain` empty) and the branch is not prematurely pushed.
- [ ] `REVIEW.md` pins exact base and head commit SHAs, the commit count, the file stat, and the verification commands.
- [ ] `SHA256SUMS` covers `REVIEW.md`, every `diffs/<nn>-<short-sha>.patch`, `total.diff`, `commits.txt`, and `verify-bundle.py`.
- [ ] `total.diff` matches `git diff --binary --full-index <merge-base>..<head>` byte-for-byte.
- [ ] `verify-bundle.py --controls` rejects each single-fault mutation for the expected reason.
- [ ] Auditor read every diff hunk line-by-line before issuing `APPROVED`.

## Anti-Patterns to Refuse

- **Post-seal silent edits**: amending a commit or tweaking a file after `SHA256SUMS` was generated without resealing.
- **Unanchored bundles**: `REVIEW.md` referencing branch names without immutable 40-character commit SHAs.
- **Prose-only sign-off**: approving from `REVIEW.md` summaries without reading the actual diff hunks.
- **Missing negative controls**: trusting a bundle whose `verify-bundle.py --controls` run was skipped.
- **Documented layout that the sealer does not write**: describing `verify` / `controls` executables or a `diffs/` tree that `seal-review.py` does not emit.

## Related Doctrine & Skills

- Helper script: [scripts/seal-review.py](../../scripts/seal-review.py)
- Role split & workflow: [maker-auditor](../maker-auditor/SKILL.md) and [docs/guide/04-maker-auditor.md](../../docs/guide/04-maker-auditor.md)
- Audit playbook: [sealed-audit playbook](../milpa-mode/playbooks/sealed-audit.md)
- Verification & hygiene: [frame-check-control](../frame-check-control/SKILL.md), [fail-closed](../fail-closed/SKILL.md), [docs/doctrine.md](../../docs/doctrine.md)
