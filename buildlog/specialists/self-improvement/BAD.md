# What this specialist classes as BAD

**Evidence bar.** A challenge to these classes is escalated only with strong evidence, as LOOP.md defines it: a measured result (command, commit, dataset hash, output file) that a different bot has REPRODUCED; or a reproduced benchmark on data the proposer did not write or see; or a deterministic proof anyone can re-run. Vibes, forecasts, single unreproduced runs, and model self-checks do not qualify (H1, H2, H4, H6, DE-10).

Early REPRODUCED rows were re-run by the Overseer. Those reviews record no dataset hash.

## 1. Calling a note or an answer verified

"Verified" is a deterministic parse plus a certificate a separate checker re-checks (R1). A retrieved note, shared words, a keyword list, or a cue word plus a digit do not show that an answer helped. Spot a wrong result labelled verified.

PR #9, FAILED, REPRODUCED. L-0001 at 02853e3 (DE-01): the list half, eats, sells, divided, splits fixed one pens sentence, and 14 of 26 rewordings stayed wrong and verified. L-0002 (DE-02): a cue word plus digits fired the calculator on 29 of 30 ordinary questions ("What is the 80/20 rule?" to 4, "What's a 2x4 used for?" to 8, "What is 1,500 + 20?" to 520). L-0003 (DE-03): "1,250" counted as support for "250", and 7 of 7 wrong answers were verified. L-0009 at 80d3172 (DE-06): `is_prime = lambda n: True` with `assert is_prime(2)` came back verified, confidence 1.0. Breaks R1, DE-01, DE-02, DE-03, DE-06.

## 2. Asking the 3B model to judge

hermes3 may rank, title or flag. It does not decide that an answer helped, or that two notes contradict (DE-07). A self-check is not a check. Spot a contradiction flag used to drop a fact, with no word-for-word span.

L-0020, FAILED, REPRODUCED, 20 pairs. DeBERTa-xsmall scored 15/20. hermes3 scored 9/20, and 9 of 11 contradiction flags were false. The row says any automatic change needs 299 clean cases per class. Breaks DE-07.

## 3. Dropping facts by cosine, or checking a paraphrase by word overlap

Cosine may find candidates. It must not merge or drop a fact (DE-08). Shared words, including a negator, cannot tell a paraphrase from a meaning change (DE-09). Spot a high score used as a reason to delete.

L-0021, FAILED, REPRODUCED. MiniLM: contradictions 0.946, paraphrases 0.787. nomic: 0.964 and 0.882. Opposites looked closer than rewordings. The ledger says the gap size is a construction artefact and the direction is the problem. L-0014, FAILED, REPRODUCED, PR #8: word overlap plus a negator count rejected "The movers arrive Thursday at 8" and accepted perturbed claims. Breaks DE-08 and DE-09. PLAN Step 7 matches duplicates only on the same text, note and position.

## 4. Judging a ranking change on the wrong data

A gate uses data the proposer did not write and has not seen (H6, DE-10). From 2 Dec 2026 a bot-held result is a bot-controlled holdout and cannot alone be verified (L-0029). OQ-6 is off: no shown or cited log, and no 5% shuffle. Spot a test the same bot wrote.

L-0010, FAILED, REPRODUCED: a word template, a rounded fraction called exact, a calculator hijack and a fake verified all passed the spec as written. The held-out set was plain text written by the agents who tune the engine. L-0022, INCONCLUSIVE (the re-run is REPRODUCED; the claim is not a pass): "enough to answer?" scored 7/8 then 8/8, thresholds tuned on agent-written dev data. A ranking change that used a shown or cited log: no repo example yet. Breaks H6, DE-10, OQ-6.

## 5. A forecast, a stale number, or a claim bigger than the sample

A number needs a command, a commit and an output file (H1). The author's run stays UNVERIFIED until another bot re-runs it (H2). A forecast and a hand-written example are not results (H4, DE-11). Zero errors on n items only bounds the rate at about 3/n (H5). Spot "should reach", or a green claim after the file changed.

L-0004, FAILED, REPRODUCED, PR #9 at 02853e3: both builder claims were false, and only two tool items had run on llama or hermes. L-0011, FAILED, REPRODUCED, PR #10 at 2157660: reported 0 hard failures; both Overseer re-runs exited 1 after README.md changed past the manifest lock. L-0019, FAILED, REPRODUCED: "132 to 156/160" scored hand-written forms. There was no parser. OQ-12 still marks 156 as a forecast. Breaks H1, H2, H4, H5, DE-11.

## 6. A missed bar that still passes, or one gain beside a collapse

If the bar is missed, the run fails (DE-14). A rise on one set does not cancel a fall on another. The name `claimed_verified_wrong` is not, by itself, a wrong answer marked verified.

L-0016 is INCONCLUSIVE and UNVERIFIED. PR #8 at 0a1d341, on the laptop. BAR_MET was false, and the tests still exited OK. Hermes held-out recall/precision went from 0.763/0.853 to 0.842/0.846. On an unseen set it was 0.565/0.857, and one note dropped to 0 atoms. Llama held-out went from 0.711/0.771 to 0.789/0.756.

L-0076 is WORKED. The mechanism is REPRODUCED. The live hermes run is UNVERIFIED. PR #106 at 5b55b6f2, no model call: Wilson 1/1 = 0.2065 against a 0.95 floor, so one correct tool_exact row fails, and an all-correct set passes from n=73. The live record, not re-run, was 1 of 336 verified, exit 1. L-0085 is INCONCLUSIVE and UNVERIFIED. It corrects only "any pr run fails it": no verified rows means no floor tuple. L-0076's verdict stands. Breaks DE-14 when the bar is not enforced. Reading a floor failure as a wrong verified answer also breaks R1.

## 7. Rerank during generation, the live vault, or an online model

The cross-encoder finishes before hermes3:3b writes (DE-16, PLAN Step 6). Search uses a vault copy (R2, DE-17). Memory never calls an online model (R3).

Ledger figures only. Commit d3fec62, n=30, raw arrays not saved. Idle 12-document p95: 228.926 ms and 204.841 ms. While generating: 785.585 ms and 469.462 ms, both over 400 ms. L-0028 is INCONCLUSIVE and UNVERIFIED. The laptop was not re-run. The Overseer recomputed what the files allowed; these p95 figures come from stats_summary. The idle gate waits on three runs, n at least 20, raw arrays saved, drift at most 20%.

L-0031, FAILED, REPRODUCED, PR #16 at f2019827: OPEN Q-003 would run `evaluate_retrieval.py` with no arguments, so the laptop uses the live vault via vault-path.txt. L-0032, WORKED, REPRODUCED, at 9714560b only: Q-003 blocked, allowlist not widened. An online ranker: no repo example yet. Breaks DE-16, DE-17, R2, R3.

## 8. One case, and no generated family

Every new rule needs a generated family, including neighbours that must not fire, in both SymPy modes (R5, PP-04). A fix tested only on the reported case opens the next class (DE-04). A ranking patch of that shape: no repo example yet. Nearest lesson, the calculator, not note ranking: L-0006, FAILED, REPRODUCED, PR #9, commits 8ff980d, dda1ba9, fb258ec, c11ebab. Four rounds, four rejects. "Convert 100 Mb to kB" returned 100000 and was verified. A hyphen rule reopened a closed hijack class. A case-fold fallback opened 13 verified unit hijacks. Breaks R5, DE-04, PP-04.

## 9. A silent rewrite, or a change with no way back

A stored fact is a copied span (PP-03). PLAN Step 7 never drops a fact in silence. OQ-2 defaults to always ask. OQ-5 defaults to separate sources only. On the owner's 11 Dec instruction, a ranking change stays a separate suggestion until this specialist and both sub-agents agree, and the old text stays. Spot a sentence replaced and the original gone. A silent note edit inside a ranking change: no repo example yet. L-0021 is the nearest lesson, and it is not that event. OQ-16 is still open on "Meeting moved to 3pm." Breaks OQ-2, OQ-5 and PLAN Step 7 if a note is overwritten or dropped.

## 10. Two ranking builds at once

One builder at a time, unless the owner says otherwise (R6, DE-13). The two deep-dive sub-agents research only. They do not both ship code. L-0023, FAILED, claim status UNVERIFIED, counts 7 Overseer reviews on PR #9, 9 on PR #10, and 6 on the distiller spec. DE-13 records 22 review rounds and 0 merges. The dollar figures in that row are the parent agent's report. Do not treat them as reproduced. Breaks DE-13 and R6 when two builders change the ranker together.

## Ideas noticed, not escalated

Notes, not decisions. None has a reproduced command, commit, dataset hash and output file for a ranking use.

1. Count a note as support only on a word-for-word span. L-0015 did this for distilled claims (H-25, 28/28 by byte equality, WORKED, REPRODUCED). PP-03 says span choice is still open. No recall@5 run, so it is untested as a ranking rule.
2. Ask before replacing a fact, and match duplicates only on text, note and position (PLAN Step 7). OQ-16 has no reproduced pass. An open question is not a measurement.
3. Fail the run when recall@5 or recall@10 misses its bar on the owner's "find the note" questions (PLAN Step 6). OQ-17 says the baseline is unknown, so this is a forecast (H4).
