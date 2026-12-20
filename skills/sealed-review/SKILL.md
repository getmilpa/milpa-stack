---
name: sealed-review
description: "Freezes a local branch into a self-contained, SHA-256 verified review bundle with REVIEW.md, exact diffs, executable verification, and negative controls for independent auditing before push or release. Use when sealing work for handoff or independently auditing a review bundle."
disable-model-invocation: true
---

# Sealed Review Bundle

> **Audit the exact frozen artifact that will ship — never a moving working tree or a verbal summary.**

A Sealed Review Bundle creates a cryptographic, self-contained handoff package between a **Maker** (who implements and seals on a local branch) and an **Auditor** (who independently verifies every line and authorizes push, PR, or release). Because every artifact is hashed and tied to an exact git commit SHA, nothing can drift silently between build and review.

## When to Use

- Handing off a finished feature, bug fix, or release candidate from a Maker to an Auditor ([maker-auditor](../maker-auditor/SKILL.md)).
- Auditing high-stakes changes (security boundaries, schema migrations, release engineering, public API contracts).
- Whenever review happens asynchronously across terminals, subagents, or human/agent pairs.

## Bundle Anatomy

Create the bundle **outside tracked repository files** (e.g., an ephemeral staging path or ignored bundle directory) so the repository working tree remains 100% clean:

```text
<bundle-dir>/
├── REVIEW.md          # Scope, base SHA, frozen HEAD SHA, risk surface, receipts, open questions
├── diffs/             # Exact `git diff <base>..<head>` plus per-area patches & commit log
├── verify             # Executable script reproducing all build, lint, and test checks on frozen HEAD
├── controls           # Executable single-fault negative controls proving `verify` catches regressions
└── SHA256SUMS         # SHA-256 checksums covering every file in the bundle
```

Use [scripts/seal-review.py](../../scripts/seal-review.py) (run `--help` for flags) to assemble the manifest metadata and generate `SHA256SUMS` deterministically.

## Core Procedure

### Maker Side — Sealing a Frozen Branch

1. **Freeze the branch**: ensure `git status --porcelain` is empty, all commits are on the local feature branch, and `HEAD` is the exact revision to audit. Do **not** push.
2. **Export exact diffs**: capture `git diff <base-sha>..<head-sha>` and `git log --stat <base-sha>..<head-sha>` into `diffs/`.
3. **Author `REVIEW.md`**: record exact `base` SHA, `head` SHA, branch name, summary of changes, structural ratchet receipts (if applicable), risk surface, and verification commands.
4. **Write executable `verify` and `controls`**:
   - `verify` checks out or archives the frozen `head` SHA into a disposable temp directory and executes the full required validation ladder with **0 writes** to the live repo ([fail-closed](../fail-closed/SKILL.md)).
   - `controls` injects single-fault mutations into disposable copies and proves `verify` (or targeted gates) rejects each fault for the expected reason ([frame-check-control](../frame-check-control/SKILL.md)).
5. **Seal with checksums**: run [scripts/seal-review.py](../../scripts/seal-review.py) to write `SHA256SUMS` covering all bundle files.
6. **Self-test the sealed bundle**: execute `sha256sum -c SHA256SUMS`, `./verify`, and `./controls` from the bundle directory. Once sealed, **do not edit the branch**; any change invalidates the seal and requires a fresh bundle revision (`v2`, `v3`, ...).

### Auditor Side — Independent Verification

1. **Verify bundle integrity**: run `sha256sum -c SHA256SUMS` and confirm zero missing, extra, or altered files.
2. **Verify git parity**: confirm `git rev-parse <branch>` equals `head` SHA in `REVIEW.md`, and `git diff <base>..<head>` matches `diffs/` byte-for-byte.
3. **Read every diff line-by-line**: inspect all hunks in `diffs/` directly. Treat `REVIEW.md` as an index, never as proof.
4. **Execute `verify` and `controls` independently**: run both scripts yourself (never rely on screenshots or pasted Maker logs) and inspect failure messages on every negative control.
5. **Emit explicit verdict**:
   - `LGTM`: record exact verified `head` SHA and `SHA256SUMS` digest; push, PR, or release is now authorized.
   - `CHANGES_REQUESTED`: list concrete `file:line` findings and broken invariants. Do not approve partial fixes; require a freshly sealed bundle.

## Minimum `REVIEW.md` & Auditor Verification Commands

Every `REVIEW.md` MUST include exact immutable coordinates so the Auditor can verify parity mechanically:

```markdown
# Review Bundle — <short-title>
- Branch: `<local-branch-name>`
- Base SHA: `<40-char-base-sha>`
- Frozen HEAD SHA: `<40-char-head-sha>`
- Risk Surface: <auth / schema / API / build / docs>
- Receipts: <ratchet deltas, D³ verdicts, zero-write git status confirmation>
- Open Questions: <explicit decisions or "None">
```

Standard Auditor verification sequence run from inside `<bundle-dir>`:

```bash
sha256sum -c SHA256SUMS
diff -u diffs/full.patch <(git -C "$REPO_DIR" diff "<base-sha>..<head-sha>")
./verify
./controls
```

## Verification Checklist

- [ ] Repository working tree is clean (`git status --porcelain` empty) and branch is not prematurely pushed.
- [ ] `REVIEW.md` pins exact `base` and `head` commit SHAs matching local git history.
- [ ] `SHA256SUMS` verifies cleanly (`sha256sum -c SHA256SUMS` exits `0`) with all bundle files covered.
- [ ] Bundle `diffs/` matches `git diff <base>..<head>` byte-for-byte.
- [ ] `verify` passes against the frozen commit with 0 collateral writes to the live repo.
- [ ] `controls` demonstrates at least one single-fault regression caught for the expected reason.
- [ ] Auditor read every diff hunk line-by-line before issuing `LGTM`.

## Anti-Patterns to Refuse

- **Post-seal silent edits**: amending a commit or tweaking a file after `SHA256SUMS` was generated without resealing.
- **Unanchored bundles**: `REVIEW.md` referencing branch names (`main..feature`) without immutable 40-character commit SHAs.
- **Prose-only sign-off**: approving from `REVIEW.md` summaries without reading the actual diff hunks.
- **Non-executable or live-mutating `verify`**: scripts that assume dirty local env state or mutate tracked repo files.
- **Missing `controls`**: shipping a `verify` script with no proof that it fails when invariants break.

## Related Doctrine & Skills

- Helper script: [scripts/seal-review.py](../../scripts/seal-review.py)
- Role split & workflow: [maker-auditor](../maker-auditor/SKILL.md) and [docs/guide/04-maker-auditor.md](../../docs/guide/04-maker-auditor.md)
- Audit playbook: [sealed-audit playbook](../milpa-mode/playbooks/sealed-audit.md)
- Verification & hygiene: [frame-check-control](../frame-check-control/SKILL.md), [fail-closed](../fail-closed/SKILL.md), [docs/doctrine.md](../../docs/doctrine.md)
