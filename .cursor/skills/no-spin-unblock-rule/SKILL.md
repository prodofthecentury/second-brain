---
name: no-spin-unblock-rule
description: Use when blocked, looping on the same failure, waiting on a missing input, or tempted to keep patching after two failed rounds.
---

# No-spin unblock rule

Spinning burns review rounds and hides the real blocker. Unblock with a fact, or stop and report.

## When you are stuck

1. Name the blocker in one sentence: missing file, failed command, HALT, allowlist miss, Risk Gate WAIT, or a red gate.
2. Search `buildlog/playbooks`, `known-dead-ends.md`, and `python3 buildlog/tools/buildlog.py search <idea>` for a recorded workaround. Do not invent a workaround for a safety check, sign-in, permission block, or Risk-Gate item.
3. If the next step needs a measurement you cannot run, write `NOT MEASURED` and who can run it. Do not fake the number.
4. If two fix rounds still fail a gate, stop. Log FAILED. Write a new card with a different idea. Do not start a third round of narrow patches.
5. If the Risk Gate is silent, WAIT. Do not proceed.
6. If `buildlog/HALT` exists, stop. Do nothing else.
7. Hand off with the sha, the command, the red gate, and the one decision needed. Do not open a second line of work to look busy.

## Do not

- Force-push, rewrite history, or merge.
- Widen QUEUE.md or the allowlist to get unstuck.
- Retry a dead end unless its `unless` condition is met, and say why on the card.
