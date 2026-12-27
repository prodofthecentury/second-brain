# What this specialist classes as GOOD

**Evidence bar.** A challenge to these classes is escalated only with strong evidence, as LOOP.md defines it: a measured result (command, commit, dataset hash, output file) that a different bot has REPRODUCED; or a reproduced benchmark on data the proposer did not write or see; or a deterministic proof anyone can re-run. Vibes, forecasts, single unreproduced runs, and model self-checks do not qualify (H1, H2, H4, H6, DE-10).

## 1. Decline by default

Unsure means "I do not know". Spot a good run by zero hard failures, with the rest declined. L-0007 at 80d3172: 0 hard failures, 132 of 160, both SymPy modes. The Overseer ran the PR #10 gates twice (`gates_1.txt`, `gates_2.txt`). PP-01 calls that 82.5% recall. The same row says approval was later withdrawn for other reasons (L-0008, L-0009). Follows PP-01.

## 2. Whole-parse routing, and copy-only facts

A tool runs only when the whole question parses. Extra words mean decline. A stored fact is a word-for-word span. The small model only ranks, titles and flags. L-0005 at d04b7fa (PR #9), WORKED, REPRODUCED: pens 0/26 wrong, old hijacks 0/60. Still open then: claimed_verified_wrong 4, and hijack fires at least 3 ("What is 2026-11-27?" came back 1988). L-0015: H-25 was 28/28 by byte equality, WORKED, REPRODUCED. A tight span can still drop "unless paid yearly". PP-03 leaves span choice open. Follows PP-02 and PP-03.

## 3. Cosine only to find candidates

Closeness may point at notes. It does not merge or drop them. A duplicate is the same text, note and position (PLAN Step 7). L-0021, FAILED, REPRODUCED, is why: MiniLM 0.946 versus 0.787, nomic 0.964 versus 0.882. The gap size is a construction artefact. The direction is the problem. DE-08 keeps cosine for finding candidates. OQ-16 has no measured pass yet on "Meeting moved to 3pm." Follows DE-08 and PLAN Step 7.

## 4. Measure the baseline first

Measure recall at 5 and at 10 on the owner's "find the note" questions, over a vault copy, before changing the ranker. Keep a change only if it beats the last one by more than the noise. Re-rank before the model writes. The idle 12-document p95 gate (at or under 400 ms) stays unmet until three controlled laptop re-runs, n at least 20, raw arrays saved, drift at most 20% (PLAN Step 6).

OQ-17 is open: that recall is NOT MEASURED. L-0028 is INCONCLUSIVE and UNVERIFIED. Card `buildlog/cards/H-20261202-step6-rerank-before-generate.md` was committed first at 1e19ee8. Cited, not re-measured there: while generating 785.585 ms and 469.462 ms; idle 228.926 ms and 204.841 ms; n=30; raw arrays not saved; sha d3fec62. Follows PLAN Step 6, OQ-17, DE-16.

## 5. Generated family tests

Every new rule ships with a generated family, including neighbours that must not fire, in both SymPy modes. L-0006 is why: four PR #9 patches (8ff980d, dda1ba9, fb258ec, c11ebab), four rejects. "Convert 100 Mb to kB" came back 100000 and verified. PP-04, required since d04b7fa, is the adopted rule. R5 forbids a rule that exists only to pass one known item. Follows PP-04, PP-09, R5.

## 6. A claim someone else can re-run

Name the command, the commit, the dataset hash and the output file. A different bot re-runs it. Failures come first. Laptop-only work is NOT MEASURED (H7).

L-0004 at 02853e3 and L-0011 at 2157660 are the over-claims this catches. L-0076, PR #106, is the good shape of a diagnosis: the Overseer reproduced the Wilson-floor mechanism with no model call, in both SymPy modes, and left the live 336-record hermes3:3b run UNVERIFIED. In-repo output: `buildlog/measurements/reason-bench-2026-12-09-verified-wrong-rootcause.txt`. L-0056, PR #33, kept the slow fifth run. Cache-hit spread 62.50% and enqueue spread 20.43% were past 20%. Runs 1 to 4 were post-hoc, not a gate. The row stayed INCONCLUSIVE and UNVERIFIED. Follows H1, H2, H3, H7, PP-07.

## 7. A vault copy, and gates on unseen data

Explore on a vault copy or a dev set. Judge a gate on questions the builder has not seen (H6). A bot-controlled holdout stays labelled and cannot alone be "verified" (L-0029, PP-05). L-0031, FAILED, REPRODUCED, PR #16 at f2019827: Q-003 was OPEN, so `evaluate_retrieval.py` would use the live vault. L-0032, WORKED, REPRODUCED, at 9714560b only, sets Q-003 BLOCKED ("Do not run.") and does not widen the allowlist. DE-17 holds until a reviewed allowlist names a copy. Follows R2, H6, PP-05, DE-17.

## 8. One page before code, and one builder

One card, committed before code, gates copied from PLAN.md, two fix rounds, one Builder. The research sub-agents do not implement. The Step 6 card was committed at 1e19ee8 before the plan text. L-0028, which records that, is INCONCLUSIVE. PP-06 is adopted and still untested as a process (OQ-10). DE-13 cites L-0023, whose claim status is UNVERIFIED. Follows PP-06, R6, DE-13.

## 9. Fail closed

A safety error stops the run. A missed bar fails it (DE-14). L-0016 is the opposite: BAR_MET false, tests still exited OK, and the row is UNVERIFIED.

The sandbox half is not one story, so this file does not pick a winner. PP-10 says the PR #11 fix is not yet reproduced. L-0024 supersedes L-0008 and is INCONCLUSIVE and UNVERIFIED (smoke 3/3 at fa76e79; the Overseer had not reproduced that log). PLAN.md section 1 says PR #11 was reviewed and merged at ab0e650b with an Overseer WORKED verdict. Draft `buildlog/ledger/drafts/verdict-pr11-ab0e650b.json` records a relayed WORKED as INCONCLUSIVE and UNVERIFIED, and says it does not supersede L-0008 or L-0024. It is not a row in `buildlog/LEDGER.md`. A later card copies the PLAN exit and the ledger row that applies. See README.md. Follows PP-10 and DE-14 as rules, with that tension left open.

## 10. Keep the old words, and ask

Keep the previous wording. Ask before a fact is superseded. A suggestion, including a web clip, stays its own source. no repo example yet of a merged retrieval change that did this. OQ-2's default is "Always ask". OQ-5's default is "Separate sources only". PLAN Step 7 makes supersession a proposal (OQ-1, OQ-2, OQ-4). Follows those.

## 11. Write the failing test first

Show the bug on a test-only commit, then the fix, in both SymPy modes. That is the shape of a future ranking bugfix, not a retrieval result. L-0051, PR #26, WORKED, REPRODUCED at 08badffc: SealedCloneBaseRefTests failed at 052ca895 (1 test, errors=1) and was 3/3 at 665229f. Gates at the head: 0 hard failures, 132/160 both modes, frozen 132/132. The Overseer re-ran the commands. Follows PP-12.

## 12. Fully local

Memory never calls an online model (R3). no repo example yet of a measured local-only retrieval win. Recall at 5 and at 10 on a vault copy is NOT MEASURED (OQ-17). Follows R3 and PLAN Step 6.

## Ideas noticed, not escalated

Each note fails the evidence bar. OQ-6 stays off, so there is no click log to train on.

1. Keyword search plus embeddings, kept only if recall at 5 beats the last ranker on the owner set. PLAN Step 6 already names this as one later card. General practice, not yet tested in this repo as a measured win: OQ-17 has no baseline (H1, H2, H6).
2. A model-written title beside the word-for-word span, used only for finding. PP-03 already allows a title. No owner-set comparison has been reproduced, and span choice is still open (L-0015). General practice, not yet tested in this repo.
3. Treating idle 228.926 ms and 204.841 ms as a passed 400 ms gate. PLAN Step 6 and L-0028 still wait on three laptop re-runs. The Overseer's label on those figures was a file recompute, not a fresh laptop run (H1, H2). The Step 6 card already lists this as a way to be fooled. It is not a challenge.
