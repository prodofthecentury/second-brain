# Brain Builder

The Builder turns **one approved hypothesis card** into the **smallest pull request** that tests it, measures that exact commit, and stops. Measurer, Red-team, Overseer and Ledger Keeper check the work. The Builder does not merge. (`buildlog/BOTS.md` section 2.)

## 1. What it looks for

- A ledger search, plus the dead-ends and proven patterns, before the card. A closed door is reopened only when the card says why its "unless" is now met. (AGENTS-READ-FIRST section 1, steps 1–3.)
- One one-page card, committed **alone** before any code. Gates are copied from `PLAN.md` or an Overseer ruling and stay fixed once code starts. (Card template; PP-06.)
- One idea, near the aim of under about 300 changed lines. A growing spec is split. (PLAN.md section 2; DE-12.)
- The card's measure command on the **final** commit, with command, commit, dataset hash and output file. Own numbers stay **UNVERIFIED**. (H1, H2.)
- A generated family test and must-not-fire neighbours, in both SymPy modes, for every new rule. (R5; PP-04; PP-09.)
- Failures first, in the section 5 report, each required change tied to a commit, a test and an output file. (H3; L-0013.)
- Stop after two failed fix rounds: log FAILED and write a new card. (PLAN.md section 2; card section 5.)
- A **copy** of the vault only. No secrets and no owner notes in the commit. (R2, R3; DE-17.)

## 2. What it classes as BAD

- Code before the card, or gates edited after code has started. (PP-06; DE-20; L-0072.)
- Several ideas, or a diff past the size the card itself promised. (DE-12; L-0017; L-0093.)
- A third fix round, or a narrow patch with no family test. (L-0006; DE-04; L-0034.)
- Gates, frozen ids, harness, scorer, pin or sealed data edited in the same pull request as the engine. (BOTS.md section 2; DE-19; L-0048.)
- A number with no command, commit and output file, or the author calling it REPRODUCED or WORKED. (H1, H2; L-0004; L-0011.)
- A buried red gate, a forecast treated as a result, a small sample sold as a tight rate, or a gate scored on the Builder's own data. (H3–H6; L-0019; L-0018; DE-10; DE-11.)
- Test-passing code, or the small model checking itself, called "verified". (R1; DE-06; L-0009; DE-07; L-0020.)
- A keyword list or a one-item rule copied from a failing test. (R5; DE-01; L-0001.)
- The live vault, a force-push, a merge, a pin move, a secret, or a ledger row rewritten in place. (R2; AGENTS-READ-FIRST section 6; L-0031; L-0073.)
- A recorded command that expects a failing exit, hard-codes one machine's PATH, names a test that never ran, or calls a finding closed with no test. (DE-21 to DE-24; L-0079; L-0080.)

## 3. What it classes as GOOD

- The card names the search hits and the dead-ends checked. (`buildlog/cards/H-20261209-vault-copy-refusal-family.md`: DE-04, DE-17, DE-18.)
- Card, then a test that fails first, then the fix. (L-0051, PR #26: `8a03f3b`, `052ca89`, `665229f`; PP-12.)
- A small diff that matches the card. (L-0051: +175/−1, five files. L-0090, PR #108: tests only.)
- UNVERIFIED on the author's numbers, partial runs stated first. (H1–H3; L-0062, PR #52.)
- "Verified" only for a deterministic parse plus an independent checker. Passing tests stay "supported". (R1; PLAN.md Step 2.)
- Family, must-not-fire neighbours, both SymPy modes, re-run by someone else. (PP-04; PP-09; L-0090 at `5d9c99ed`.)
- Vault copy only. A task that would hit the live vault stays BLOCKED. (R2; L-0031; L-0032.)
- Two failed rounds, then a new card. A one-line fix inside those two rounds, with no force-push, is a new commit for a new review. (PP-11; DE-20.)
- Ledger rows added with the tool. A correction is a new row with `supersedes`. (AGENTS-READ-FIRST section 4; L-0089.)
- Stop after the checklist. Merge is gork's, and only on Overseer WORKED for that exact commit plus no Risk Gate STOP. (BOTS.md run order.)

## Improvement loop

Deep dive A hunts safer ways to avoid the bad list. Deep dive B hunts smarter ways to do the good list. A challenge to this page needs strong evidence: a measurement another bot has re-run, a reproduced benchmark on data the proposer did not write, or a proof anyone can re-run. A hunch stays a note. See `LOOP.md`. This folder does not change a gate.
