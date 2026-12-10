# Improvement loop

This is the standing job of the Ledger Keeper and its two helpers. Deep dive A hunts the bad classes in BAD.md. Deep dive B hunts the good classes in GOOD.md. The Keeper is their boss. This page is not a gate. Gates come only from PLAN.md.

## Hunt

Each helper keeps looking for a better method in its own area: a more reliable way to catch a bad class, or a smarter way to do a good one.

Sources, in this order:

- This repo: ledger rows, dead ends, patterns, open questions, cards and reviews.
- A local experiment on a COPY of the vault. Never the original (R2).
- General practice, labelled "general practice, not yet tested in this repo".

## Evidence bar

A helper may challenge a definition or a method in BRIEF.md, BAD.md, GOOD.md or this file only with strong evidence. Strong means one of these:

1. A measured result with the exact command, the commit sha, the dataset hash and the output file (H1), which a different bot, normally the Measurer, has re-run and marked REPRODUCED (H2).
2. A reproduced benchmark on data the proposer did not write and has not seen (H6). A held-out set an agent wrote never counts (DE-10).
3. A deterministic proof, such as a checker or a counterexample anyone can re-run.

Say what the sample size can prove (H5). Zero errors on n items only shows the error rate is below about 3/n.

A vibe, an opinion, a forecast (H4), a single unreproduced run, a model's own self-check, and an untested hypothesis do not qualify. If the evidence is weak, the challenge dies with the helper. It can be noted as an idea. It is not escalated.

## Escalate

When the bar is met, the helper sends the Keeper one package in the shape of AGENTS-READ-FIRST section 5. Failures and red gates come first, then the command, the dataset, the machine, the numbers, the checklist, and what was not measured.

## Decide jointly

The Keeper and both helpers review that package. A line in the reference changes only if all three agree the alternative is better on the evidence. They record the decision and the reason.

## Build

An agreed change goes through the normal pipeline. It does not go around it.

- A hypothesis card is committed before any code. The gates are copied from PLAN.md.
- Then Builder, Measurer, Red-team, Overseer, Ledger Keeper, one card at a time.
- A change to BRIEF.md, BAD.md, GOOD.md or LOOP.md is a docs pull request that cites the evidence.
- A change to a gate, an R-rule, an H-rule, or frozen or sealed data is only a proposal. It needs an Overseer ruling plus no Risk Gate STOP, and the owner's sign-off where the rules require it.

Nobody merges except as AGENTS-READ-FIRST section 6 says. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots still never merge.

## Fully local

Hunting, experiments and evidence stay on local machines and on vault copies. No web, no external APIs, no online models (R3).
