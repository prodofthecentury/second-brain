# Improvement loop (Brain Builder)

Reference only. This page does not change a gate, an R-rule, an H-rule, or any frozen or sealed data. `PLAN.md` and `AGENTS-READ-FIRST.md` win if they disagree with this folder.

The specialist is the Brain Builder (`buildlog/BOTS.md` section 2). Two sub-agents work for it:

- **A** deep-dives the bad patterns (`BAD.md`): how to avoid them more reliably.
- **B** deep-dives the good patterns (`GOOD.md`): how to do them better, with less waste.

## a. Hunt

Each sub-agent keeps looking for a better method in its own area. Sources, in this order: evidence already in this repo (ledger, cards, reviews), a local experiment on a **copy** of the vault, and general practice. Anything that is only general practice is labelled "general practice, not yet tested in this repo".

## b. Evidence bar

A sub-agent may challenge the specialist's definitions or methods only with **strong evidence**. That means one of:

1. A measured result with the exact command, commit, dataset hash and output file (H1), which a different bot, normally the Measurer, has re-run and marked REPRODUCED (H2).
2. A reproduced benchmark on data the proposer did not write and has not seen (H6). A held-out set the agent wrote does not count (DE-10).
3. A deterministic proof, such as a checker or a counter-example anyone can re-run.

Say what the sample can prove (H5). Zero errors on n items only shows the rate is under about 3/n.

These do **not** qualify: a hunch, an opinion, a forecast (H4), a single unreproduced run, the model's own self-check, or an untested hypothesis. Weak evidence dies at the sub-agent. It may be noted as an idea. It is not escalated.

The first pass of A and B (this folder's `BAD.md` and `GOOD.md`) found only weak ideas: a CI check that the first commit is the card, a line-budget warning, pasting the ledger search, and running the measure command twice locally. None of those has a reproduced measurement. They stay notes.

## c. Escalate

When the evidence is strong, the sub-agent sends the specialist one package in the AGENTS-READ-FIRST section 5 format. Failures and red gates go first. The package names the command, the commit, the dataset and the output file.

## d. Decide jointly

The specialist and both sub-agents review that package. They change a definition or a method only if all three agree the alternative is better on the evidence. They write down the decision and the reason. A 2–1 split changes nothing.

## e. Build

An agreed change goes through the normal pipeline, one card at a time. It does not go around it.

- A hypothesis card is committed before any code. Gates are copied from `PLAN.md`.
- Then Builder, Measurer, Red-team, Overseer, Ledger Keeper.
- A change to this folder (`BRIEF.md`, `BAD.md`, `GOOD.md`, `LOOP.md`) is a docs pull request that cites the evidence.
- Anything that would change a gate, an R-rule, an H-rule, or frozen or sealed data is only a **proposal** for an Overseer ruling plus no Risk Gate STOP, and for owner sign-off where the rules require it.
- Nobody merges except as AGENTS-READ-FIRST section 6 says: gork, and only on an Overseer WORKED for that exact commit plus no Risk Gate STOP.

## f. Fully local

Hunting, experiments and evidence stay on local machines and on vault copies. No web, no external API, no online model. Memory never calls an online model (R3).
