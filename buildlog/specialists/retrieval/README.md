# Retrieval specialist reference

This folder is REFERENCE material for the Brain Retrieval Specialist (card author only). It is not a set of gates.

Gates come only from `buildlog/PLAN.md`. Changing a gate needs an Overseer ruling plus no Risk Gate STOP, recorded with `buildlog.py add`. The Overseer still never changes a gate on its own. Nothing in this folder authorises a merge. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP. Other bots still never merge (AGENTS-READ-FIRST section 6).

Files: `BRIEF.md` (what to look for, and the bad and good classes), `BAD.md` and `GOOD.md` (those classes in more detail), `LOOP.md` (how the two helpers may challenge a class). A challenge that lacks the evidence bar in LOOP.md stays a note.

Where this material seems to disagree with `PLAN.md` or `buildlog/AGENTS-READ-FIRST.md`, those files win.

## Disagreements for the Overseer

1. `buildlog/BOTS.md` (2 Dec 2026) merged the old reasoning specialists into one Builder, and says waking a new bot needs the owner's OK. This role is an owner order of 11 Dec 2026. It is a card author, not a second Builder, and it is not yet listed in BOTS.md. This pull request does not edit BOTS.md. For code, one Builder at a time still stands (R6, DE-13, L-0023, PLAN.md section 2).

2. R6 and DE-13 say not to spin up extra agents, with the owner's exception limited to the two laptop runners. The same owner order defines two helpers (A for the bad classes, B for the good ones) whose job is to hunt and to write notes. They are not Builders and they do not open parallel code pull requests. If that reading clashes with R6, R6 and PLAN.md win for any code change.

3. `tasks/plan.md` Goal 7 says retrieval modes are complete, with Recall@5 = 1.000. PLAN.md Step 6 and OQ-17 say the baseline on the owner's "find the note" questions, over a vault copy, is still unmeasured, and each search change is still a separate hypothesis. PLAN.md and OQ-17 win. The 1.000 figure, including `docs/retrieval-evaluation-results-2026-11-15.json`, is not that baseline. The JSON's own `owner_approved` label is left as written. It does not close OQ-17.

4. `scripts/streaming_chat.py` abstains with the words "verified memory". The abstain matches PP-01. R1 wins on the word: memory text is supported or likely, not verified. This folder does not change that sentence.

5. `scripts/cross_encoder.py` `rerank_recall_results` catches an ONNX exception and continues with the local interaction scorer. PP-10 says a safety step that errors stops and returns the error. PP-10 wins for any future card. This folder does not change the code.

6. OQ-7 says to assume the embedder, the cross-encoder and hermes3:3b cannot all stay loaded together. L-0037 reports that hermes3:3b and nomic-embed-text stayed loaded together, and is INCONCLUSIVE and UNVERIFIED. The cross-encoder was not in that loaded pair, and the 12-document re-rank during generation was over 400 ms (DE-16). OQ-7's default wins until a reproduced measurement covers all three.

7. PLAN.md Step 6 says "laptop read p95 ≤ 400 ms", and the cross-encoder paragraph in the same step says that, for the re-rank hypothesis, 400 ms means the idle 12-document p95, with re-rank not running during generation. This folder follows that paragraph. Both sentences were read. They are recorded here so a later card does not treat the concurrent timings as inside the gate.

8. L-0028 is INCONCLUSIVE. It records the Step 6 ruling. It is not a laptop re-run. DE-16 and PLAN.md Step 6 are the ruling. The timings stay as the review recorded them, and H2 still applies to any claim that the laptop was re-measured.

No other clash was found. AGENTS-READ-FIRST requires a hypothesis card before code. This pull request is documents only, so that rule is not in play here.
