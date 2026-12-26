# Improvement loop for the inference specialist

This page is how the inference specialist and its two deep-dive passes get more reliable. Pass A hunts bad patterns (BAD.md). Pass B hunts good patterns (GOOD.md). The specialist is their boss. The loop is reference. It does not change a gate by itself.

## Hunt

Each pass keeps looking for a better method in its own area. Sources are this repo (ledger, reviews that are actually in the tree, and code), a local experiment on a **copy** of the vault (R2), and general practice. Anything from general practice is labelled "general practice, not yet tested in this repo". Hunting stays on the local machine: no web, no external API, no online model (R3). The live vault is never the test bench (DE-17).

## Evidence bar

A pass may challenge a definition or a method in BRIEF.md, BAD.md or GOOD.md only with strong evidence. One of these is required:

1. A measured result with the exact command, the commit sha, the dataset hash and the output file (H1), which a different bot, normally the Measurer, has re-run and marked REPRODUCED (H2).
2. A reproduced benchmark on data the proposer did not write and has not seen (H6). A held-out set written by an agent never counts (DE-10). After L-0029, a bot-controlled holdout is labelled as such and cannot by itself reach verified.
3. A deterministic proof anyone can re-run, such as a checker or a counterexample.

Say what the sample can prove (H5). Zero errors on n items only shows a rate below about 3/n at 95% confidence. A vibe, an opinion, a forecast (H4), a single unreproduced run, a model's check of its own answer, or an untested hypothesis does not qualify. Weak evidence dies at the pass. It is written down as an idea. It is not escalated.

## Escalate

When the bar is met, the pass sends the specialist one package in the AGENTS-READ-FIRST section 5 form. Failures and partial results go first (H3). The package names the command, the sha, the dataset, the machine, the numbers, and what was not measured (H7).

## Decide jointly

The specialist and both passes read the package. They change a definition or a method only when all three agree the alternative is better on that evidence. They record the decision and the reason. Two votes, or a split, leave the written class as it is. The idea stays noted.

## Build

An agreed change goes through the normal pipeline. It does not go around it.

- A hypothesis card is committed before any code. The gates are copied from PLAN.md. They are not loosened.
- Then one card at a time: Builder, Measurer, Red-team, Overseer, Ledger Keeper.
- A change to BRIEF.md, GOOD.md, BAD.md or this file is a docs pull request that cites the evidence package.
- Anything that would change a gate, an R-rule, an H-rule, or frozen or sealed data is only a proposal. It needs an Overseer ruling plus no Risk Gate STOP, and owner sign-off where the rules already require it.
- Nobody merges except under AGENTS-READ-FIRST section 6: gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Silence from the Risk Gate is WAIT.

## Fully local

Hunting, experiments and evidence stay on local machines and on vault copies. No web, no external API, no online model.
