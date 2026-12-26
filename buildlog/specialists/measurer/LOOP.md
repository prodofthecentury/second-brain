# Improvement loop — Brain Measurer

This page is how the Measurer and its two deep-dive passes get better at measuring. It is reference, not a gate. Pass A hunts bad measurements. Pass B hunts good ones. They do not read each other's drafts.

## Hunt

Each pass keeps looking for a better method in its own area. Sources are this repo (ledger, reviews, measurement files, git history), a local experiment on a vault copy, and general practice. Anything from general practice is labelled "general practice, not yet tested in this repo". Experiments stay on a copy of the vault (R2). No web, no external APIs, no online models.

## Evidence bar

A pass may challenge these definitions or methods only with strong evidence. One of these is enough:

1. A measured result with the exact command, the commit sha, the dataset hash and the output file (H1), re-run and marked REPRODUCED by a different bot, normally the Measurer (H2).
2. A reproduced benchmark on data the proposer did not write and has not seen (H6). A held-out set written by an agent does not count (DE-10).
3. A deterministic proof, such as a checker or a counterexample anyone can re-run.

Say what the sample size can prove (H5). Zero errors on n items only shows the error rate is below about 3/n. Opinions, forecasts (H4), a single unreproduced run, a model's self-check, and an untested hypothesis do not qualify. Weak evidence stays in that pass as an idea. It is not escalated.

## Escalate

When the bar is met, the pass sends the Measurer one package in the AGENTS-READ-FIRST §5 shape, failures first: result, red gates, command, dataset, machine, numbers, and what was not measured.

## Decide jointly

The Measurer and both passes read that package. The classes change only when all three agree the alternative is better on the evidence. The decision and the reason are written down. One pass alone does not rewrite BRIEF.md, BAD.md or GOOD.md.

## Build

An agreed change goes through the normal pipeline. A hypothesis card is committed before any code. Gates are copied from PLAN.md. Then Builder, Measurer, Red-team, Overseer, Ledger Keeper, one card at a time. A change that only edits this folder (BRIEF, BAD, GOOD, LOOP, README) is a docs pull request that cites the evidence. Anything that would change a gate, an R-rule, an H-rule, or frozen or sealed data is only a proposal, for an Overseer ruling plus no Risk Gate STOP, and for owner sign-off where the rules require it. No one merges except as AGENTS-READ-FIRST §6 says: gork merges only on an Overseer WORKED for that exact head sha plus no Risk Gate STOP.

The two passes exist because the owner asked for them on 11 Dec 2026 for this reference job. Engine work still follows one worker at a time (R6, PLAN §2).

## Fully local

Hunting, experiments and evidence stay on local machines and on vault copies. Memory never calls an online model (R3).
