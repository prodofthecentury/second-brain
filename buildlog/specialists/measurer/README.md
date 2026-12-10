# Measurer reference (not gates)

The files in this folder are reference material for the Brain Measurer. They are not gates. Gates come only from `buildlog/PLAN.md`. Changing a gate needs an Overseer ruling plus no Risk Gate STOP, recorded with `buildlog.py add`. The Overseer still does not change a gate on its own.

If this folder seems to disagree with `PLAN.md` or `buildlog/AGENTS-READ-FIRST.md`, those two win. The disagreements to look at are listed below. This folder does not edit the ledger, the gates, or any other path.

| File | What it is |
|---|---|
| `BRIEF.md` | One page: what the Measurer looks for, and what it classes as bad or good. |
| `BAD.md` | Bad patterns, with a repo example where one exists. From the bad-practice deep dive. |
| `GOOD.md` | Good patterns, with a repo example where one exists. From the good-practice deep dive. |
| `LOOP.md` | How those two passes hunt, the evidence bar, and how an agreed change is built. |

The two deep dives did not read each other's drafts. Ideas that do not meet the evidence bar sit at the end of `BAD.md` and `GOOD.md`. They are not escalated.

## Disagreements for the Overseer

1. **Who may say INCONCLUSIVE.** `BOTS.md` §4 tells the Measurer to mark or say INCONCLUSIVE when the two runs differ. `BOTS.md` §1 says only the Overseer issues verdicts. PLAN §2 says the Overseer rules. AGENTS-READ-FIRST §4 says the verdict is chosen when the ledger entry is written. This folder follows PLAN and AGENTS-READ-FIRST. The Measurer writes, in the numbers file, that the two outputs differ. It does not add a ledger verdict.

2. **Any difference, or the drift budget already in PLAN.** `BOTS.md` §4 has no tolerance: if the outputs differ, say INCONCLUSIVE. PLAN Step 6 and DE-16 allow run-to-run drift at or under 20% for the laptop cross-encoder gate, and they ask for three runs, n at least 20, and the raw trials saved. Exact counts have no such budget. PP-09 compares the two SymPy modes as text. L-0022 stayed INCONCLUSIVE when the score flipped from 7/8 to 8/8. This folder follows PLAN. Timings use the drift rule the card or PLAN already states. A changed count is a mismatch.

3. **H3 is not the re-run rule.** L-0011's do-not-retry line says "Re-run after every edit (H3)." In AGENTS-READ-FIRST, H3 is "report failures first". The re-run rule is section 2, and it has no H-number. This folder cites section 2 for the re-run. The ledger row is not edited here.

4. **Who a gate change is proposed to.** `BOTS.md` §1 still says a gate change is a proposal to the owner. AGENTS-READ-FIRST and PLAN say a gate change needs an Overseer ruling plus no Risk Gate STOP. The same clash is already written up in `buildlog/playbooks/analysis/gork-executes-owner-items.md`. This folder does not change a gate, an R-rule, an H-rule, or sealed data. An idea that would do so stays a proposal.

5. **Two different rules are both called R4.** AGENTS-READ-FIRST R4 is "knowledge packs: defensive security only". Cards such as `buildlog/cards/H-20261203-q005-smoke-vault-copy.md` say "R4" for a clean detached checkout of `origin/master`. That script rule lives in the work-queue section of `AGENTS.md` (the R4 script rule for benchmark-local and test-vault-copy). This folder cites that script rule by the longer name. If the two R4s are read as one rule, AGENTS-READ-FIRST wins.

6. **The measurement filename.** `BOTS.md` §4 asks for `measure-<pr>-<sha>.txt`. This checkout has no file of that name. Saved runs use other names under `buildlog/measurements/`. PLAN does not require that filename. Listed so the role text and the tree are not mistaken for the same thing. What this folder treats as required is the command, the sha, the dataset hash, the machine, and the timestamps.

7. **OQ-7 is still open.** OQ-7 says to assume the embedder, the cross-encoder, and the 3B model cannot stay loaded together. L-0037 reported co-residency on a 15.91 GiB laptop and is INCONCLUSIVE and UNVERIFIED. This folder does not treat L-0037 as the answer to OQ-7.

8. **Rounding in the laptop script.** `BOTS.md` §4 says the Measurer does not round. `tools/measure_laptop.py` rounds summary stats to three decimal places and can store `raw_ms` beside them. The PR #14 files do not contain the trial arrays (L-0037). This folder does not change the script. A rounded summary counts only when the raw trials are in the same file. The Measurer does not round further than the command printed.

PLAN Step 6 and DE-16 already say the Overseer's REPRODUCED label on the PR #14 cross-encoder figures was a recompute from the committed files, not a laptop re-run. This folder follows that. It is not a further disagreement.

The two deep-dive passes exist because the owner asked for them on 11 Dec 2026, for this reference only. Engine work still follows one worker at a time (R6, PLAN §2). That is written in `LOOP.md`.
