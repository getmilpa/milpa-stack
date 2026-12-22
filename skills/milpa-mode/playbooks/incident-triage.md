# Playbook: Incident Triage

Contain a live production, CI, or release outage immediately, measure environment and artifact drift before blaming code, isolate a minimal reproducer, fix fail-closed, and capture permanent prevention evidence.

- **Parent router:** [milpa-mode](../SKILL.md)
- **Core skills:** [fail-closed](../../fail-closed/SKILL.md), [drift-check](../../drift-check/SKILL.md), [shift-left](../../shift-left/SKILL.md), [frame-check-control](../../frame-check-control/SKILL.md), [decision-ledger](../../decision-ledger/SKILL.md), [rule-coverage](../../rule-coverage/SKILL.md)

## Entry Criteria

Active service degradation, broken main branch/CI, bad published artifact, security boundary failure, or data-integrity hazard requiring urgent containment and verified recovery.

## Ordered Steps

### 1. Contain First — Without Destroying Evidence
Apply [fail-closed](../../fail-closed/SKILL.md):
- Stop user or data impact using the safest reversible lever: roll back to the last known-good release, disable the offending feature flag, pause failing workers, or shed/quarantine malformed traffic.
- **Preserve forensic state before cleanup:** capture deployed commit SHA, container image digest, error logs, failing request/job payloads (redacted of secrets), and UTC timestamps.
- If an auth, permission, or tenant boundary failed open, shut the boundary down immediately rather than leaving it exposed while debugging.

### 2. Measure Drift Before Diagnosing Code
Apply [drift-check](../../drift-check/SKILL.md) across every runtime layer before reading source files:

| Layer | Drift Question to Verify Live |
|---|---|
| **Deployed artifact** | Does the live binary/image/package version match the expected git tag and `HEAD`? |
| **Dependencies & locks** | Did an unpinned transitive dependency or lockfile skew enter the build? |
| **Runtime & OS** | Do interpreter/compiler versions, libc, TLS certs, or system limits match staging/CI? |
| **Config & schema** | Did env vars, feature flags, secrets, or database migrations diverge from code? |

Confirm whether the trigger is code regression, dependency drift, config skew, or upstream outage before writing a patch.

Classify the broken surface before patching. **INV** failures live in harness, tooling, budgets, hooks, CI, manifests, and gate scripts. **DOM** failures live in domain logic and contracts. Fix the surface that actually failed: do not loosen an INV gate to hide a DOM bug, and do not rewrite domain code to paper over a broken verifier. If both are red, contain the DOM user impact first, then restore the INV gate.

### 3. Isolate a Minimal Deterministic Reproducer
Apply [shift-left](../../shift-left/SKILL.md):
- Halt unrelated workstreams on P0 incidents.
- Shrink the live failure into the smallest repeatable test or command outside production (unit test, container fixture, or standalone reproducer across TS, Python, Go, Rust, or PHP).
- Verify the reproducer triggers the exact failure mode deterministically.

### 4. Prove Cause and Ship a Fail-Closed Fix
Follow [bug-fix.md](./bug-fix.md) with heightened rigor:
- Lock the failing regression test first and prove it fails for the exact incident mechanism ([frame-check-control](../../frame-check-control/SKILL.md), [principle-mutate](../../principle-mutate/SKILL.md)).
- Patch the root cause so missing config, corrupt payloads, expired credentials, or upstream errors **fail closed** instead of cascading or succeeding silently.
- Verify the full shift-left ladder plus zero-write test isolation; for release-impacting fixes, audit via [sealed-audit.md](./sealed-audit.md) and deploy via [safe-release.md](./safe-release.md).

### 5. Confirm Live Recovery
- Verify health metrics, error rates, and smoke checks on the recovered target (or fresh cattle install for published packages per [principle-cattle](../../principle-cattle/SKILL.md)).

### 6. Write Post-Incident Evidence and Convert Lessons to Gates
Apply [decision-ledger](../../decision-ledger/SKILL.md) and [rule-coverage](../../rule-coverage/SKILL.md):
- Write a blameless record in `.evidence/NNNN-slug.md` (for example `.evidence/0007-incident-api-timeout.md`):

```text
Incident:     <short title> | Severity: P0/P1
Timeline UTC: detected <T0> -> contained <T1> -> fixed <T2> -> recovered <T3>
Drift check:  <deployed SHA/image/locks vs expected>
Root cause:   <file:line> — <mechanism proven by minimal reproducer>
Fix & proof:  <commit SHA / release tag> + <live recovery or cattle install proof>
New gate:     <AGENTS.md rule> [gate: <path>#<id>] (verified by negative control)
```

- Convert every prevention item into an automated check wired via `[gate: path#id]` in `AGENTS.md` — never settle for wishful prose reminders ("be more careful next time").

## Stop Conditions & Anti-Patterns

- **Never** push speculative hotfixes directly to production without a confirmed reproducer or explicit emergency rollback path.
- **Never** wipe logs, force-push incident branches, or bypass signing/verification gates ([clean-git](../../clean-git/SKILL.md)).
- **Never** close an incident before both live recovery and permanent regression coverage are verified.
