---
name: tight-handoffs
description: Use when handing work to another bot, writing STATUS, opening a pull request, or reporting a result the Overseer or owner must act on.
---

# Tight handoffs

The next reader cannot see your screen. Give them the facts they need to continue or to reject the work.

## Every handoff includes

1. Red gates and failures first. Do not bury a red result.
2. The exact head sha, the base sha, and the branch or PR URL.
3. What changed, in files, and what did not change.
4. The exact command run, the machine, and the raw outcome. Mark your own numbers `UNVERIFIED`.
5. What you did not do, and who can measure it (`NOT MEASURED`).
6. The next action, and any HALT, BLOCKED, or Risk Gate WAIT.

## Keep it tight

- One task, one card, one PR. Do not mix unrelated work into the handoff.
- Quote paths and commands. Do not paraphrase a gate.
- No secrets, tokens, vault paths, or held-out material.
- A claim without a command is not a claim.
- Silence from the Risk Gate is WAIT, never GO.
