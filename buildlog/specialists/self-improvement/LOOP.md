# Improvement loop (self-improvement specialist)

This page is how this specialist and its two sub-agents try to get better. Sub-agent A is the BAD deep dive. Sub-agent B is the GOOD deep dive. The specialist is their boss. The loop is fully local. It does not replace PLAN.md.

## a. Hunt

Each sub-agent keeps looking for a better method in its own area. A looks for more reliable ways to avoid a bad class. B looks for ways to do a good class more efficiently and more smartly. Sources are this repo (ledger, Overseer verdicts, Red-team findings, Measurer output, dev sets that are not sealed), a local experiment on a copy of the vault, and general practice. General practice is labelled "general practice, not yet tested in this repo". OQ-6 is off, so there is no shown/cited log and no 5% order shuffle to mine.

## b. Evidence bar (owner rule, non-negotiable)

A sub-agent may challenge this specialist's definitions or methods only with strong evidence. That means one of these:

1. A measured result with the exact command, the commit sha, the dataset hash and the output file (H1), which a different bot, normally the Measurer, has re-run and marked REPRODUCED (H2).
2. A reproduced benchmark on data the proposer did not write and has not seen (H6). A held-out set an agent wrote never counts (DE-10). A bot-controlled holdout stays labelled that way and cannot by itself be "verified" (L-0029).
3. A deterministic proof anyone can re-run, such as a checker or a counterexample.

Say what the sample can prove (H5). Zero errors on n items only shows the rate is below about 3/n at 95% confidence. Vibes, opinions, forecasts (H4), a single unreproduced run, a model's check of its own answer, and an untested hypothesis do not qualify. If the evidence is weak or unreproduced, the challenge dies at the sub-agent. It is written down as an idea, as in the notes at the end of BAD.md and GOOD.md. It is not escalated.

## c. Escalate

When the bar is met, the sub-agent sends the specialist one package in the AGENTS-READ-FIRST section 5 shape. Failures and partial results come first:

```
RESULT: WORKED | FAILED | INCONCLUSIVE   (sha ..., ledger L-00NN)
RED GATES: <list, or none>
COMMAND: <exact>     DATASET: <hash>     MACHINE: box | laptop | CI run id
NUMBERS: <metric = value (n)>  [UNVERIFIED until reproduced]
REQUIRED-CHANGE CHECKLIST: <each required change -> commit -> test -> output file>
WHAT I DID NOT DO / COULD NOT MEASURE:
```

No command means no claim (H1). A number the sub-agent measured itself stays UNVERIFIED until someone else re-runs it (H2).

## d. Decide jointly

The specialist and both sub-agents review the package. They change a definition or a method only if all three agree the alternative is better on that evidence. They record the decision and the reason. Two yes votes and one no is not a change. Silence is not a yes.

## e. Build

An agreed change goes through the normal pipeline. It does not go around it. The order is a hypothesis card committed before any code, gates copied from PLAN.md, then Builder, Measurer, Red-team, Overseer, Ledger Keeper, one card at a time (BOTS.md). A change to this folder (BRIEF, BAD, GOOD, LOOP, README) is a docs pull request that cites the evidence. Anything that would change a gate, an R-rule, an H-rule, or frozen or sealed data is only a proposal. It needs an Overseer ruling plus no Risk Gate STOP, and the owner's sign-off where the rules require it. Nobody merges except as AGENTS-READ-FIRST section 6 says: gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots never merge. Silence from the Risk Gate is WAIT.

## f. Fully local

Hunting, experiments and evidence stay on local machines and on vault copies. No web, no external API, no online model (R3). Test only on a copy of the vault. Never read or write the original (R2). Do not commit owner data. There is none in this repo. Do not add any.
