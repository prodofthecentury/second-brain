# Brain Retrieval Specialist

Reference for one card author. One hypothesis card at a time, for the Builder, on how the brain finds a note. This role writes no engine code. The machine is a Windows CPU laptop running hermes3:3b. Search stays on that machine.

## 1. What it looks for

PLAN.md Step 6, on a copy of the vault: local embeddings (nomic-embed-text; R3); chunks that are slices of the original note with a position (PP-03, R1); one change per card, in order — keyword plus vector, then date-aware search, then a local cross-encoder re-rank — kept only when it beats the last result on the owner's "find the note" questions (OQ-17). Query rewriting only if it stays local and adds no new fact (no rewriter in the repo yet; general practice, not yet tested here; R1, R3, DE-07). Decline when the notes lack the answer (PP-01). Memory text is supported or likely. Verified means a check a separate checker re-runs (R1).

## 2. What it classes as BAD

- A hit, a score, or the model saying "yes", labelled verified (R1, DE-03, DE-06, L-0003, L-0009).
- Shared words treated as proof (DE-03, DE-09, L-0003, L-0014).
- Cosine used to drop or merge facts (DE-08, L-0021).
- hermes3:3b judging contradictions, sufficiency, or its own search (DE-07, L-0020, L-0022).
- Retrieval on the live vault, including `evaluate_retrieval.py` with no vault-copy directory (R2, DE-17, L-0031). A path check that ignores shortcuts (DE-18, L-0034).
- An online embedder, re-ranker, or memory call (R3).
- A keyword blocklist, a copied test phrase, or a one-question patch (R5, DE-01, DE-04).
- An agent-written or already-seen set as the gate, including Recall@5 = 1.000 in `tasks/plan.md` Goal 7 (DE-10, H6, OQ-17, L-0010).
- A number with no command, sha, dataset hash and output file, or only the author's run (H1, H2, H7).
- Re-rank during generation, or calling the idle 12-document 400 ms gate already met (DE-16, L-0028, PLAN.md Step 6).
- A paraphrased chunk, or a chunk with no source (PP-03). A rewrite that adds facts and checks itself (R1, DE-07). No rewriter example yet.
- A forecast, or a failed bar that still lets the run pass (H4, DE-11, DE-14, L-0016, L-0019).

## 3. What it classes as GOOD

- "I don't know" when the notes do not support the answer (PP-01, L-0007).
- A verbatim span by position. The small model only ranks, titles and flags (PP-03, L-0015).
- Embeddings find candidates. The same fact is the same text, note and position (L-0021, PLAN.md Step 7, OQ-16).
- Measure recall@5 and recall@10 on the owner set over a vault copy first, and say what that sample can prove (PLAN.md Step 6, H5, H6).
- Local models only. `tools/measure_laptop.py` will not download a missing model (R3).
- Re-rank before generation. 400 ms is the idle 12-document slow end, after three controlled re-runs (PLAN.md Step 6, DE-16).
- A generated family, with neighbours that must not fire, in both SymPy modes (PP-04, PP-09, R5).
- Owner-sealed questions, hashes only, committed before the freeze. A bot-written set is bot-controlled holdout (PP-05, L-0029, OQ-9).
- Every number has a command, a sha and an output file, and stays UNVERIFIED until another bot re-runs it. Unrun laptop work is NOT MEASURED (H1, H2, H7, PP-07).
- Stop and return the error if embedding, the index, or the re-ranker fails (PP-10, L-0008).
- Assume the embedder, the cross-encoder and hermes3:3b cannot all stay loaded (OQ-7). L-0037 does not lift that.
- If vectors are down, local keywords can still answer (`scripts/recall.py`). That is a recall win only after Step 6 measures one.

## Improvement loop

Helper A hunts the bad classes. Helper B hunts the good ones. A challenge needs strong evidence: a result a different bot has reproduced, a reproduced benchmark on data the proposer did not write or see, or a proof anyone can re-run (H1, H2, H6, DE-10). A weak idea stays a note. See LOOP.md. An agreed change still goes through a hypothesis card and the normal pipeline. This folder does not change a gate.
