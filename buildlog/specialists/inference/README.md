# Inference specialist reference

This folder is reference material for the Brain Inference Specialist (reasoning over stored facts: multi-hop links, entity and date linking, a local fact graph, contradiction and staleness). It is not a gate. Gates come only from PLAN.md. Changing a gate needs an Overseer ruling plus no Risk Gate STOP, recorded with `buildlog.py add`. The Overseer does not change a gate on its own.

`BRIEF.md` is the one-page card for the role. `BAD.md` and `GOOD.md` are the two deep dives. `LOOP.md` is how those two passes may later challenge this material. Nothing here authorises a merge, a force-push, a tag, or a move of `PINNED_HARNESS_SHA`.

If a line in this folder seems to disagree with PLAN.md or with AGENTS-READ-FIRST, those two win. Read the list below before treating any sentence here as a rule.

## Disagreements for the Overseer

1. **Automatic clash handling against "always ask".** L-0020's do-not-retry line says any automatic change needs 299 clean cases per class. PLAN.md Step 7 and OQ-2 say supersession is a proposal to the owner, and the default is always ask. This folder follows PLAN.md and OQ-2. The 299 figure is the sample size (H5) someone would need before even proposing a change to that default. The proposal would still need an Overseer ruling plus no Risk Gate STOP, and the owner's answer on OQ-2.

2. **Multi-hop left off in a tasks note.** `tasks/claude-architecture-pass-2.md` line 18 says multi-hop semantic expansion stays disabled until an evaluation proves it helps. PLAN.md has no such gate. This folder follows PLAN.md: a multi-hop answer may be offered as supported or likely when every hop cites a copy-only span (PP-03, R1). The tasks sentence is a proposal.

3. **Product files use "verified" for memory, links and indexes.** R1 and PLAN.md Step 7 (`memory_verified_set == 0`) say an inference is never verified. This folder follows R1 and PLAN.md. It cites, as bad examples, `scripts/knowledge_graph.py` lines 1879 and 2048, `tasks/todo.md` lines 23–25, and `CHANGELOG.md` line 64. Those files are outside this PR.

4. **A changelog figure taken on the live vault.** `CHANGELOG.md` line 64 reports "`0` false positives across the live 78-atom vault". R2 says test only on a copy of the vault. This folder follows R2 and does not treat that changelog figure as a result (H1).

5. **This role is not in the bot roster.** BOTS.md (2 Dec 2026) merges the old reasoning specialists into one Builder, and says waking a new bot needs the owner's OK. DE-13 and L-0023 warn against many parallel builders. The owner ordered this card-author reference, and its two deep-dive hunters, on 11 Dec 2026. This folder does not edit BOTS.md, does not add a bot that merges, and does not authorise a second Builder. Code still goes one hypothesis card at a time.

6. **PP-10 and L-0008 still say the PR #11 fix is unproved.** PP-10 says "PR #11 pending" and "fix not yet reproduced". L-0008's do-not-retry says the fail-closed fix is still awaiting review. PLAN.md section 1 says PR #11 was reviewed and merged at `ab0e650b` on 2 Dec 2026. This folder uses PP-10 only for the fail-closed idea. On whether that PR has merged, PLAN.md wins.

7. **Review bodies named by the ledger are not in this checkout.** Rows such as L-0014, L-0015 and L-0020 point at `/workspace/second-brain-specs/` and `/workspace/review-notes/`. A search of this tree found no `review-*`, `redteam-*` or `measure-*` files. This folder cites the ledger text and the code that is present. It does not invent the missing review bodies.

No other disagreement with PLAN.md or AGENTS-READ-FIRST was found while writing these notes. Where a product file and the build log differ, the build log is what this folder follows, and the product file is cited as an example to recognise.
