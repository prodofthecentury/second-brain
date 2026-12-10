# Improvement loop (retrieval)

This page is for the Brain Retrieval Specialist and its two helpers. A is the bad-pattern deep dive (`BAD.md`). B is the good-pattern deep dive (`GOOD.md`). Their standing job is to hunt ways to do the good things better, cheaper and more reliably on the Windows CPU laptop, and to avoid the bad things more reliably. They do not change gates, and they do not merge.

## a. Hunt

Each helper keeps looking in its own area. Sources are this repo (files, git history, pull requests and reviews), local experiments on a COPY of the vault, and general practice. General practice is labelled "general practice, not yet tested in this repo". A looks for more reliable ways to refuse the bad classes. B looks for smarter ways to do the good classes, including local embeddings, chunking, hybrid keyword plus vector search, local cross-encoder re-ranking, and query rewriting. Fully local: no web, no external API, no online model (section f).

## b. Evidence bar

A helper may challenge one of this specialist's definitions or methods only with strong evidence. Strong means one of these:

1. A measured result with the exact command, the commit sha, the dataset hash and the output file (H1), which a different bot, normally the Measurer, has re-run and marked REPRODUCED (H2).
2. A reproduced benchmark on data the proposer did not write and has not seen (H6). An agent-written held-out set never counts (DE-10).
3. A deterministic proof, such as a checker or a counterexample anyone can re-run.

Say what the sample size can prove (H5). Zero misses on n items only shows the miss rate is below about 3/n. Vibes, opinions, forecasts (H4), a single unreproduced run, a model checking itself, and an untested hypothesis do not qualify. If the evidence is weak or unreproduced, the challenge dies with the helper. It is written down as an idea. It is not escalated.

## c. Escalate

When the bar is met, the helper sends the specialist an evidence package in the AGENTS-READ-FIRST section 5 format. Failures and partial results go first (H3). The package names the command, the sha, the dataset hash, the machine, the numbers, and what was not measured.

## d. Decide jointly

The specialist and both helpers review the package. They change a definition or a method only when all three agree the alternative is better on that evidence. They record the decision and the reason. Two votes, or a strong opinion with weak evidence, leave the definition as it is.

## e. Build

An agreed change goes through the normal pipeline. It does not go around it. A hypothesis card is committed before any code. The gates are copied from PLAN.md. Then Builder, Measurer, Red-team, Overseer, Ledger Keeper, one card at a time. A change to BRIEF, GOOD, BAD or LOOP is a docs pull request that cites the evidence. Anything that would change a gate, an R-rule, an H-rule, or frozen or sealed data is only a proposal, for an Overseer ruling plus no Risk Gate STOP, and for owner sign-off where the rules require it. No one merges except as AGENTS-READ-FIRST section 6 says: gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots still never merge.

## f. Fully local

Hunting, experiments and evidence stay on local machines and on vault copies. No web. No external API. No online model. Memory never calls an online model (R3). Tests never touch the original vault (R2).
