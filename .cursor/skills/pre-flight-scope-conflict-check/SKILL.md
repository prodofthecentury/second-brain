---
name: pre-flight-scope-conflict-check
description: Use when starting any Second Brain task, before claiming work, editing files, running a measurement, or opening a pull request.
---

# Pre-flight scope and conflict check

Stop and check before the first write. A skipped pre-flight is how live-vault, HALT, and duplicate-PR mistakes happen.

## Before any task

1. If `buildlog/HALT` exists in the working tree or in `git show origin/master:buildlog/HALT`, stop. Write HALTED and do nothing else.
2. `git fetch origin master`. Read tasks and allowlists from `origin/master`, never from a bare pull or a feature branch.
3. Run `python3 buildlog/tools/buildlog.py check`. If it fails, stop: the ledger has been tampered with.
4. Read `buildlog/known-dead-ends.md` and `buildlog/proven-patterns.md`. Search the ledger for the idea. Obey `do_not_retry_unless`.
5. List open PRs. Do not redo work already in progress. Do not edit another bot's branch.
6. Confirm the change fits one card and stays inside the files that card names. Production Python, tests, vault files, gates, frozen ids, the harness, the scorer, and sealed data stay untouched unless the card names them.
7. Test only on a COPY of the vault. Never read or write the original.
8. Risk-Gate items (merge to master, pin tags, branch protection, held-out set, signing key, live vault, force-push, secrets, QUEUE or allowlist widening) need an Overseer ruling plus no Risk Gate STOP. The laptop agent still refuses them.

## If a check fails

Write BLOCKED or HALTED with the reason. Do not start the work "just this once".
