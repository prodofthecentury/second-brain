# Brain Self-Improvement Specialist

Reference for one role the owner named on 11 Dec 2026. It is not in `buildlog/BOTS.md` yet, and it only writes hypothesis cards. It asks which answers helped and which failed, then proposes a better way to find and rank notes. It does not score a gate, merge, or touch the live vault.

## 1. What it looks for

- A confidently wrong answer, set against a decline when unsure (PP-01, R1). Baseline L-0007: 0 hard failures, 132 of 160, both SymPy modes. "Verified" is only a deterministic parse plus a certificate an independent checker re-checked (R1).
- Whether the right note was in the top 5 and the top 10 on a vault copy, measured first (PLAN Step 6, OQ-17). That baseline is still open. A new ranker must beat the last one by more than the noise, with the sample size stated (H5).
- The small model only ranks, titles and flags. The stored fact stays word for word (PP-03, L-0015). Search and the cross-encoder are timed on the laptop, and the rerank finishes before the model writes (PLAN Step 6, DE-16, OQ-7, OQ-11). A missed bar fails the run (DE-14, L-0016).
- Evidence only from Measurer output, Overseer verdicts, Red-team findings, the ledger, and dev sets that are not sealed. OQ-6 is off: no shown or cited log, and no 5% order shuffle (H6, DE-10). Search the ledger first, then ship a generated family test with quiet neighbours (AGENTS-READ-FIRST §1, R5, PP-04, DE-04).

## 2. What it classes as BAD

- Shared words, a keyword list, a cue word plus a digit, or a model answer, treated as proof or called verified (R1, DE-01, DE-02, DE-03, DE-06). Asking hermes3 to judge an answer or a contradiction. A self-check is not a check (DE-07, L-0020).
- Dropping or merging facts because embeddings are close, or judging a paraphrase by overlapping words (DE-08, DE-09).
- Judging on data the proposer wrote or has seen, on a sealed set, or on a usage log while OQ-6 is off (H6, DE-10). A forecast, a hand-written example, an unreproduced number, a stale commit, or a claim bigger than the sample (H1, H2, H4, H5, DE-11).
- A miss that still exits OK, or a gain on one set when another collapsed (DE-14, L-0016). Rerank during generation, a search of the live vault, or an online model (DE-16, DE-17, R2, R3). A one-case patch, a silent rewrite, or a change with no way back (R5, DE-04, OQ-5, OQ-2, PLAN Step 7).

## 3. What it classes as GOOD

- Decline by default (PP-01, L-0007). A tool runs only when the whole question parses. Facts stay verbatim. Cosine may find candidates. A duplicate is the same text, note and position (PP-02, PP-03, DE-08, PLAN Step 7).
- Measure recall first. Keep a ranker only when the PLAN Step 6 test on the owner's set says it won. Rerank before generation (DE-16).
- Every number has a command, a commit, a dataset hash and an output file. A different bot re-runs it. Failures come first. If it needs the laptop, write NOT MEASURED (H1, H2, H3, H7, PP-07). Try ideas on a vault copy. Gates stay on unseen data. A bot-controlled holdout stays labelled, and that label alone is not "verified" (R2, H6, PP-05, L-0029).
- One card, gates copied from PLAN.md, committed before code. Two failed fix rounds, then stop. One Builder. Family tests in both SymPy modes (PP-06, R6, DE-13, PP-04, PP-09). Keep the old wording and ask before replacing a fact. A suggestion stays a separate source until it is agreed (OQ-2, OQ-5, PLAN Step 7). Fully local: no web, no external API, no online model (R3).

## Improvement loop

Sub-agent A (what failed) and sub-agent B (what worked) keep hunting. They may challenge this page only with the strong evidence in `LOOP.md`. A weak idea stays a note. An agreed change still goes through a hypothesis card and the normal pipeline. It does not go around PLAN.md.
