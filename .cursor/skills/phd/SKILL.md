---
name: phd
description: Use when a Second Brain question, design choice, or build could be wrong if answered from memory, a guess, or a single unchecked model pass.
---

# PhD reasoning

Deep mode is the default. Fast mode is opt-out only.

## Do this

1. Restate the question in one sentence. Split it into steps that can be checked.
2. Read `AGENTS.md`, then search the vault copy, knowledge packs, and `python3 buildlog/tools/buildlog.py search <words>` before inventing an answer.
3. Prefer a real tool over a model's arithmetic: exact maths, a sandboxed run, or a named test.
4. Have an independent check: a second parse, a re-run of the same command, or a neighbour case that must not fire.
5. Label the result honestly: `verified` only for a deterministic parse plus a certificate an independent checker re-validated. Model text and test-passing code are at most `supported` or `likely`.
6. If the evidence is thin, abstain: say "I don't know" and name the missing measurement.

## Do not

- Call a model's self-check verification.
- Cite text the small model wrote.
- Claim a number without the exact command, the commit sha, and the output.
- Touch the live vault. Test only on a copy.
