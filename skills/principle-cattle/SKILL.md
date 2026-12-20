---
name: principle-cattle
description: "Applies the atomic principle that apps and environments are cattle, not pets, requiring verification on fresh unpinned installs in disposable directories rather than dirty developer checkouts. Use when validating releases, onboarding flows, builds, or benchmarks."
---

# Principle: Cattle, Not Pets

**Law:** Apps, workspaces, and test environments are cattle, not pets. Never declare a package, CLI, template, or benchmark verified based solely on a long-lived developer checkout. Always measure and verify on a fresh, unpinned install inside a disposable directory.

## Why Dirty Checkouts Lie

A developer machine quietly accumulates state that hides real defects:

- Cached dependencies (`node_modules`, `.venv`, `vendor`, `target`) that satisfy imports missing from the published manifest.
- Locally linked editable installs or path overrides masking broken published tarballs.
- Untracked `.env` files, global CLI shims, or manually patched config files.
- Stale build artifacts from prior branches that make a broken clean build appear to succeed.

When a fresh user runs the documented install command on a clean machine, none of that hidden state exists.

## What Defines a Cattle Verification

1. **Disposable location:** create a fresh directory completely outside the repository (`WORK=$(mktemp -d)`) and delete it automatically on exit (`trap 'rm -rf "$WORK"' EXIT`).
2. **Unpinned or clean artifact install:** resolve from the real public registry (for release checks) or install the exact built archive/tarball (for pre-release checks) with zero symlinks to the source tree.
3. **Minimal environment:** avoid inheriting ad-hoc project variables or local `PATH` hacks; rely only on documented runtime prerequisites.
4. **End-to-end public smoke test:** exercise the documented user entrypoint (CLI command, library import, server start, or scaffold flow) and assert both exit code and observable behavior.

## Ecosystem Examples

```bash
# Node / TypeScript
WORK=$(mktemp -d) && trap 'rm -rf "$WORK"' EXIT
(cd "$WORK" && npm init -y && npm install <pkg> && npx <bin> --version)

# Python
WORK=$(mktemp -d) && trap 'rm -rf "$WORK"' EXIT
(cd "$WORK" && python3 -m venv .venv && .venv/bin/pip install <pkg> && .venv/bin/python -c "import <pkg>")

# Go
WORK=$(mktemp -d) && trap 'rm -rf "$WORK"' EXIT
(cd "$WORK" && go mod init cattle && go get <module>@latest && go test ./...)

# Rust
WORK=$(mktemp -d) && trap 'rm -rf "$WORK"' EXIT
(cd "$WORK" && cargo init --bin && cargo add <crate> && cargo run)

# PHP
WORK=$(mktemp -d) && trap 'rm -rf "$WORK"' EXIT
(cd "$WORK" && composer require <vendor>/<pkg> && php -r 'require "vendor/autoload.php";')
```

## When Cattle Verification Is Mandatory

- **Post-publish release sign-off:** every public release must pass an unpinned cattle install ([`safe-release`](../safe-release/SKILL.md)).
- **AI / agent benchmarks:** every trial runs in its own fresh disposable directory so no state leaks across runs ([`blind-eval`](../blind-eval/SKILL.md)).
- **Onboarding, templates, and build changes:** verify that documented quickstart steps work from zero.
- **"Works on my machine" discrepancies:** recreate in a clean cattle directory immediately to isolate environment drift ([`drift-check`](../drift-check/SKILL.md)).

## Pet Checkout vs. Cattle Verification

| Dimension | Pet Checkout (Untrusted for Ship Proof) | Cattle Directory (Trusted Proof) |
|---|---|---|
| **Location** | Long-lived developer clone | Fresh `mktemp -d` outside the repo, deleted on exit |
| **Dependencies** | Cached `node_modules` / `.venv` / `vendor` / `target` | Installed from scratch via public registry or built tarball |
| **Environment** | Accumulated `.env`, global tools, local path links | Clean shell with only documented prerequisites |
| **Failure meaning** | Often masked by local state | Exposes real packaging, dependency, and doc defects |

## Pre-Release Artifact Cattle Check

Before publishing to a public registry, apply the same principle to your locally built distribution archive so packaging bugs are caught *before* cutting a tag:

1. Build the exact distribution artifact (`npm pack`, `python -m build`, `cargo package`, or archive tarball).
2. Copy only that artifact into a fresh `mktemp -d` directory outside the repository.
3. Install from the archive and run the public smoke test with zero access to the source checkout.

## Failure Discipline

If a check passes in the working checkout but fails in a fresh cattle directory, **the cattle directory is right**. You have uncovered a real packaging, dependency, lockfile, or documentation bug. Fix the product or manifest and re-run on a brand-new disposable directory — never patch the cattle directory manually to nurse it to green.

## Related

- [Safe Release](../safe-release/SKILL.md)
- [Drift Check](../drift-check/SKILL.md)
- [Blind Eval](../blind-eval/SKILL.md)
- [Fail-Closed Boundaries](../fail-closed/SKILL.md)
- [Core Doctrine](../../docs/doctrine.md)
