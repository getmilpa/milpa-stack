---
name: fail-closed
description: "Enforces fail-closed security boundaries, isolated zero-write test hygiene, and strict secret and privacy custody. Use when implementing auth, fast-paths, repair fallbacks, parsers, test fixtures, or auditing changes before commit and release."
---

# Fail-Closed Boundaries & Test Hygiene

> **When identity, scope, freshness, or integrity cannot be proven, refuse or fall back to full validation — never fail open.**

Silent fallbacks, sloppy test harnesses that mutate live files, and leaked local metadata create high-severity incidents that rarely fail happy-path tests. Fail-closed discipline enforces defensive defaults across runtime boundaries, test execution, and artifact hygiene.

## When to Use

- Implementing authentication, authorization, webhook verification, caching, fast-paths, or auto-repair logic.
- Parsing untrusted input, filesystem paths, configs, locks, or external API payloads.
- Writing test suites, negative controls, fixtures, or local verification scripts.
- Auditing diffs, logs, or sealed bundles before committing, pushing, or publishing.

## Core Procedure

### 1. Enforce Fail-Closed Fast-Paths & Repair Paths

Every shortcut, cache lookup, retry, or self-healing fallback MUST obey one invariant: **if proof fails, escalate to full validation or deny explicitly.**

- **Unknown or malformed state denies**: missing secret keys, unset allowlists, expired timestamps, parse errors, or unknown enum variants MUST return an explicit error/deny — never skip validation or default to permissive access.
- **Fast-paths degrade to full verification**: if a cached token, incremental index, or optimistic lock cannot prove freshness and ownership, discard the fast-path and run the full authoritative check (or abort cleanly).
- **Canonicalize before enforcing boundaries**: resolve filesystem paths, URLs, and identifiers to canonical form before checking prefix/allowlist containment so traversal or encoding tricks cannot bypass guards.

```text
Fast-Path / Repair Decision Rule:
  Can we prove (identity + scope + freshness + integrity)?
    YES -> take fast-path or proceed
    NO  -> does an authoritative full-validation path exist?
             YES -> discard shortcut and run full validation
             NO  -> refuse explicitly (deny / non-zero error)
```

| Boundary Pattern | Fail-Open Bug (FORBIDDEN) | Fail-Closed Implementation (REQUIRED) |
|---|---|---|
| **Auth / JWT** (TS) | `if (!secret) return next();` | Throw startup error / return `401 Unauthorized` when secret or signature verification is unavailable |
| **Webhook verify** (Python) | `except ValueError: return True` | Log redacted warning and return `403` on any signature/timestamp parse error |
| **Cache fast-path** (Go) | Serve stale tenant record when tenant ID missing from key | Require `(tenantID, key)` proof; on mismatch, fall back to authoritative DB lookup or error |
| **Path guard** (Rust) | `path.starts_with(root)` on raw uncanonicalized string | Canonicalize both paths, reject symlinks/parent escapes, return `Err(PermissionDenied)` |
| **Repair lock** (PHP) | Proceed with write if lock file cannot be read | Abort operation with explicit lock error; never assume "unreadable means unlocked" |

### 2. Enforce Isolated Zero-Write Test Hygiene

Tests, linters, and negative controls MUST produce **0 collateral writes** to the live repository, user home directory, or shared caches:

- Run all filesystem writes inside disposable temp directories (`mktemp -d`, `tmp_path` in pytest, `t.TempDir()` in Go, `tempfile::tempdir()` in Rust, `sys_get_temp_dir()` scoped subfolder in PHP) and register cleanup even on failure/panic.
- Point tool caches, config paths, and databases at the disposable directory via explicit env vars or CLI flags (`HOME`, `XDG_CONFIG_HOME`, isolated SQLite/DSN).
- Verify `git status --porcelain` is identical before and after running the suite; any mutated tracked file or stray untracked artifact is a test failure.

```bash
# Portable zero-write guard for verification scripts and negative controls
BEFORE="$(git status --porcelain)"
TMP_WORK="$(mktemp -d)"
trap 'rm -rf "$TMP_WORK"' EXIT
HOME="$TMP_WORK/home" XDG_CONFIG_HOME="$TMP_WORK/xdg" ./run-isolated-checks.sh "$TMP_WORK"
AFTER="$(git status --porcelain)"
test "$BEFORE" = "$AFTER" || { echo "FAIL: verification mutated live working tree" >&2; exit 1; }
```

### 3. Enforce Secret Custody & Privacy / Redaction Hygiene

- **Zero real credentials**: never store API keys, tokens, private keys, cookies, or `.env` values in source, tests, snapshots, logs, or review bundles. Use obvious synthetic placeholders (`TEST_API_KEY_PLACEHOLDER`, `user@example.invalid`).
- **Redact at serialization boundaries**: strip `Authorization`, `Cookie`, token query params, and secret env vars before writing structured logs, crash dumps, or error responses.
- **Zero environment leakage**: scrub machine-local home paths, private hostnames, internal IP addresses, customer PII, and unauthorized tool-attribution banners from committed files, docs, and diffs ([clean-git](../clean-git/SKILL.md)).
- **Fail-closed pre-commit audit**: run automated secret and hygiene scanners (`gitleaks protect --staged`, `trufflehog`, or your repo's hygiene script) before committing or sealing; if a scanner fails to parse a generated artifact, refuse the commit until inspected rather than skipping the file silently.
- **Test redaction explicitly**: add at least one unit test passing synthetic credential headers (`Authorization: Bearer TEST_TOKEN_PLACEHOLDER`) through your logger or error serializer and assert the raw token never appears in serialized output.

## Verification Checklist

- [ ] Every auth, scope, parser, cache fast-path, and repair fallback fails closed or escalates to full validation on uncertainty.
- [ ] At least one single-fault negative control ([frame-check-control](../frame-check-control/SKILL.md)) proves each security boundary rejects malformed/missing proof.
- [ ] Full test suite runs in disposable temp directories with **0 collateral writes** (`git status --porcelain` unchanged).
- [ ] Diffs, fixtures, logs, and bundles contain zero real secrets, local home paths, private hostnames, or PII.
- [ ] Error handlers and logs redact tokens and credentials before output.

## Anti-Patterns to Refuse

- **Catch-and-allow**: `try { verify(); } catch { /* ignore */ }` or defaulting missing config to permissive mode.
- **Test-in-place mutation**: tests that edit tracked fixture files and only restore them at the end of a passing test.
- **Global home pollution**: test scripts reading or writing real user config files (`~/.config`, `~/.ssh`, global gitconfig).
- **Redaction by wishful thinking**: dumping raw request headers or full `env` objects into debug logs or snapshots.
- **Bypass flags in production**: `SKIP_AUTH=1` or `INSECURE_TLS=true` defaults reachable outside isolated test builds.

## Related Doctrine & Skills

- Doctrine overview: [docs/doctrine.md](../../docs/doctrine.md)
- Negative controls: [frame-check-control](../frame-check-control/SKILL.md)
- Clean-room execution: [principle-cattle](../principle-cattle/SKILL.md)
- Clean commits & attribution hygiene: [clean-git](../clean-git/SKILL.md)
- Sealed handoff verification: [sealed-review](../sealed-review/SKILL.md)
