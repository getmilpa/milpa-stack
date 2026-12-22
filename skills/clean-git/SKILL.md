---
name: clean-git
description: "Enforces clean git hygiene including verified GPG-signed identity without ad-hoc overrides, non-interactive commands, English commit messages, zero AI attribution, and clean topic branches. Use before any commit, branch operation, pull, or push."
---

# Clean Git

Repository history is an engineering record, not a scratchpad. Clean git hygiene ensures every commit is verifiably authored, readable in plain English, safe to automate without hanging prompts, and free of attribution noise or destructive rewrites.

## Identity and GPG Signing

1. **Use configured repository/user identity only:** verify `user.name`, `user.email`, `user.signingkey`, and `commit.gpgsign` before committing.
2. **Never use `-c` overrides or bypass signing:** never run `git -c user.name=...`, `git -c user.email=...`, or `git commit --no-gpg-sign` to paper over a broken git setup. If identity or signing is unconfigured or the GPG agent is locked, stop and report the blocker to the maintainer.
3. **Verify the signature after committing:** confirm the new HEAD carries a valid signature (`git log -1 --show-signature`).

## Non-Interactive Execution

Automated shells hang silently when git invokes an editor, pager, or terminal prompt. Always keep commands deterministic and non-interactive:

- Disable pagers (`GIT_PAGER=cat` or `git --no-pager`).
- Close standard input on commands that could prompt (`< /dev/null`).
- Supply explicit messages (`-m`, `-F`) or `--no-edit` so no interactive editor launches.
- Stage explicit paths (`git add path/a path/b`) instead of blind `git add -A` or `git add .`, and inspect `git diff --cached --stat` before committing.

```bash
git --no-pager diff --cached --stat
git commit -m "Add negative control for rule coverage checker" < /dev/null
git --no-pager log -1 --show-signature
```

## Commit Message Hygiene

- **Language:** write clear, concise English in every commit subject, commit body, tag annotation, and PR description.
- **Structure:** imperative subject line (`<= 72` characters) describing *what* changed and *why*; add a short body when trade-offs, invariants, or decision IDs matter.
- **Zero AI attribution:** never include co-author trailers naming AI assistants or models, tool-generated footers, prompt transcripts, or chat/session URLs.
- **Zero private leaks:** never commit secrets, API tokens, personal filesystem paths, or internal hostnames in commit messages or diffs.

## Branching and Sync Discipline

- **Focused topic branches:** work on purpose-named branches (`feat/<slug>`, `fix/<slug>`, `refactor/<slug>`, `cut/<slug>`) so each unit of work is reviewable and revertible cleanly.
- **Fast-forward pulls only:** sync with `git pull --ff-only` so upstream divergence fails loudly instead of introducing accidental merge commits.
- **No destructive history rewrites:** never run `git push --force`, `git reset --hard`, or `git clean -fd` over unverified work, and never rewrite shared/public branch history or published tags.
- **Separate structural cuts from feature changes:** keep complexity-reduction refactors in dedicated commits per [`ratchet`](../ratchet/SKILL.md) so diffs stay easy to audit.

## Handling Common Blockers Safely

| Blocker | Correct Response | Forbidden Shortcut |
|---|---|---|
| GPG agent locked or key expired | Stop and ask the maintainer to unlock or renew the key. | Adding `--no-gpg-sign` to force a commit through. |
| `user.name` or `user.email` unset | Stop and configure repo/global git identity cleanly. | Passing ad-hoc `-c user.name=...` overrides on commit commands. |
| `git pull --ff-only` rejected | Inspect `git log --oneline --graph --decorate -n 10` and reconcile intentionally. | Running `git push --force` or discarding commits blindly. |
| Untracked test artifacts in `git status` | Clean up test temp files and fix test isolation ([`fail-closed`](../fail-closed/SKILL.md)). | Staging everything with `git add -A` or silencing via ad-hoc ignores. |
| Editor or pager hangs in automation | Set `GIT_PAGER=cat`, pass `-m` / `--no-edit`, and redirect `< /dev/null`. | Killing git mid-write and leaving `.git/index.lock` behind. |

## Tag and Push Safety

- Push only explicit branches (`git push -u origin feat/<slug>`) or explicit signed tags (`git push origin vX.Y.Z`) — never run broad `git push --all` or `git push --tags` that can leak scratch refs.
- Before pushing a branch to a shared remote, ensure any required independent review has reached explicit APPROVED ([`sealed-review`](../sealed-review/SKILL.md)).
- Never amend or rebase commits that have already been published or reviewed under a sealed bundle; append a new signed commit instead so history stays auditable.

## Pre-Commit Checklist

Run these checks before every commit:

```bash
git --no-pager status --short
git config --get-regexp '^(user\.(name|email|signingkey)|commit\.gpgsign)$'
git --no-pager diff --cached --check
```

Confirm all five hold before running `git commit`:

1. Only intended files are staged (zero scratch artifacts, logs, or test collateral per [`fail-closed`](../fail-closed/SKILL.md)).
2. Configured identity and GPG signing are active without overrides.
3. No secrets, personal paths, or attribution footers appear in staged diffs or message text.
4. Commit message is concise English describing the exact change.
5. Branch matches the intended topic branch and is synced cleanly (`--ff-only`).

## Related

- [Safe Release](../safe-release/SKILL.md)
- [Structural Ratchet](../ratchet/SKILL.md)
- [Fail-Closed Boundaries](../fail-closed/SKILL.md)
- [Drift Check](../drift-check/SKILL.md)
- [Core Doctrine](../../docs/doctrine.md)
