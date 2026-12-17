A challenge to these classes needs strong evidence: a measured result (exact command, commit sha, dataset hash, output file) that a different bot has REPRODUCED; or a reproduced benchmark on data the proposer did not write or see (agent-written held-out sets never count); or a deterministic proof anyone can re-run. Vibes, forecasts, single unreproduced runs and model self-checks do not qualify. Weak ideas stay notes. See LOOP.md.

## 1. Decline when the notes do not support an answer

If the notes that come back do not contain the fact, the brain says it does not know. Spot a miss when a reply adds a date, a size, a name or a yes that is not written in those notes.

Example: the engine at `80d3172` was kept because it declined by default. On the PR #10 harness at `fb57089`, run twice by the Overseer, hard failures were 0 and recall was 132/160 in both SymPy modes (L-0007, REPRODUCED). In `scripts/streaming_chat.py` an empty grounding set yields reason `insufficient_verified_evidence` and the sentence "Nothing in your verified memory or notes supports a grounded answer to this question yet." The abstain is the pattern (PP-01). The word "verified" in that sentence is not an R1 verdict: memory text stays supported or likely (R1). A separate sufficiency check flipped 7/8 to 8/8 on eight items (L-0022) and is too small to be a gate. Rule: PP-01, DE-07, L-0020.

## 2. Copy-only citations

A fact that is stored or shown is a stretch of the original note, picked by position. The small model may rank, title and flag. The citable words are copied. Spot it by comparing the shown sentence with the note, character for character, at the recorded start and end.

Example: L-0015 (WORKED, REPRODUCED) scored 28/28 on the H-25 set by byte equality (26 reject, 2 pass). Span choice is still open: a contiguous span can drop a condition. `scripts/evidence.py` `find_evidence_anchor` returns UTF-8 byte offsets when the quote occurs in one place, and the later check compares `evidence_start` and `evidence_end` to those bytes. Rule: PP-03. L-0014 shows word-overlap checks fail both ways.

## 3. Embeddings only find candidates

Cosine fetches notes that might match. Two facts are the same only when the text, the note and the position are the same. Spot a breach when one changed word is stored as the same fact. "Meeting moved to 3pm" is a different fact (OQ-16).

Example: L-0021 (REPRODUCED) re-ran cosine: contradictions scored higher than paraphrases (MiniLM 0.946 vs 0.787, nomic 0.964 vs 0.882). `scripts/recall.py` `search_semantic_memory` uses the embedding to query candidates, and refuses an index whose distance is not cosine. A passed identity-dedupe family for the meeting sentence is no repo example yet (OQ-16). Rule: DE-08, PLAN.md Step 7.

## 4. Measure recall@5 and recall@10 before any search change

Recall@5 means the right note is in the first five. Recall@10 means the first ten. Measure both on the owner's questions, on a vault copy, before changing search. Then one change per pull request: keyword plus embedding, then date-aware search, then cross-encoder re-ranking. Keep a method only when it beats the previous one by more than the wobble of that sample.

Example of a kept improvement on the owner set: no repo example yet (OQ-17). PLAN.md Step 6 is the order. `scripts/evaluate_retrieval.py` scores k = 5 only, on `docs/retrieval-evaluation-proposed.json` (`second-brain-retrieval-curated-90`, `pending_owner_review`, drafted by an agent on 2026-11-22). That file is not the sealed owner set. A no-args run of the script is why Q-003 is BLOCKED (L-0031 FAILED at `f2019827`, L-0032 WORKED at `9714560b`, DE-17). Rule: PLAN.md Step 6, H5, H6.

## 5. Fully local models, and no download from the laptop tool

Search uses `nomic-embed-text`, a local ONNX cross-encoder when one is installed, and hermes3:3b for chat. If a model is missing, the measurement tool stops. Spot a breach on a call to a public model host, or on `ollama pull` / `/api/pull`.

Example: `tools/measure_laptop.py` sets those two model names, talks to `127.0.0.1:11434`, and `require_installed_models` exits with "This script does not call /api/pull or ollama pull." `scripts/cross_encoder.py` describes both backends as local-only with zero network calls. `scripts/config.py` defaults the embedder to `nomic-embed-text`. Rule: R3. PLAN.md Step 6: memory never calls online models.

## 6. Re-rank before generation, and the 400 ms gate stays open

The cross-encoder re-ranks the shortlist first. Generation starts after that. The 400 ms gate is the idle 12-document p95, from three controlled laptop re-runs, at least 20 trials per metric, raw timings saved, drift at most 20%. Until those runs exist, the gate is unmet. If a later idle p95 is still over 400 ms, fewer documents or a smaller local model, chosen by a laptop measurement (PLAN.md Step 6, point 4).

Example: at sha `d3fec62b0f76869bec094c0c26e95c848b2643ac`, dataset hash `4088555d8d6c516382a29c5fc651c9d5ab7bcf39d2a97f563d7f2838c09b57e5`, ONNX 12-document p95 was 228.926 ms idle and 785.585 ms while generating (run 1, n=30), and 204.841 ms idle and 469.462 ms while generating (run 2). Both generating figures are over 400 ms. Summaries were saved, not the raw arrays (L-0037, UNVERIFIED; DE-16; L-0028). The Overseer recomputed the files and did not re-run the laptop. An enforcement test that refuses a re-rank during generation is no repo example yet (PLAN.md Step 6, point 3). Rule: PLAN.md Step 6, DE-16.

## 7. A generated family for every new retrieval rule

Every new retrieval rule ships with a generated family, including neighbours that must not fire. The tests are not phrases copied from the questions you hope to pass. Spot a weak rule when the only tests are the one or two questions that failed last time.

Example of a generated family for a retrieval rule: no repo example yet. The standing rule is PP-04 and R5, from L-0006 (PR #9, four narrow patches, each reopening a neighbour; REPRODUCED). Families run in both SymPy modes (PP-04, PP-09). Rule: DE-04.

## 8. Owner-sealed "find the note" questions

The questions that judge search are written by the owner, sealed, and only their hashes are committed, before the code is frozen. If bots wrote the set, the result is labelled bot-controlled holdout and cannot by itself be verified. Spot a weak gate when the questions sit in the repo as plain text, were drafted by an agent, or were committed after the code they judge.

Example of hashes-only questions committed before a retrieval freeze: no repo example yet (OQ-9, OQ-17). L-0010 (REPRODUCED): a public held-out set, written by the agents who tuned the engine, let the known bugs pass. L-0018 (REPRODUCED): a blind-2 commitment four minutes after the freeze meant a pass would not have counted. Rule: PP-05, L-0029.

## 9. Every claim has a command, a sha and an output file

A number is tied to the exact command, the commit, and the output file. The author's run stays UNVERIFIED until a different bot re-runs it. If it needs the laptop and was not run, the label is NOT MEASURED. Spot a floating number when the sha moved after the run, or the output file is missing.

Example: L-0037 records the laptop command, sha `d3fec62b0f76869bec094c0c26e95c848b2643ac`, the dataset hash in section 6, and the two measurement files, and marks the claim UNVERIFIED. L-0045 (PR #24, sha `3bee0411`, REPRODUCED) records that there was no laptop run and no pin: `measure_laptop_sha256` stays NOT PINNED YET. L-0011: the author called sha `2157660` green; the Overseer re-ran and the gates exited 1. Rule: H1, H2, H7.

## 10. If embedding, the index or the re-ranker errors, stop

When the embedder, the vector index or the re-ranker fails, the search stops and returns the error. Spot it when a missing index or a bad embedding becomes a normal empty answer.

Example: `embed_text` raises `EmbeddingUnavailableError` and does not substitute a fake vector (`scripts/ollama_utils.py`). `search_semantic_memory` raises `MemoryRecallUnavailable` for a missing store, a stale index, the wrong model, or a non-cosine metric (`scripts/recall.py`; test `test_semantic_recall_refuses_legacy_or_non_cosine_manifests`). `scripts/evaluate_retrieval.py` prints "Evaluation unavailable" and returns 2. In `rerank_recall_results`, an ONNX exception is caught and the local interaction scorer continues. That path does not stop. PP-10, from the fail-open sandbox in L-0008, says a safety step that errors stops. The caught ONNX error is a gap against that rule (see README). Rule: PP-10.

## 11. Do not assume all three can stay loaded

Until a reproduced laptop measurement says otherwise, assume the embedder, the ONNX cross-encoder and hermes3:3b cannot all stay loaded together (OQ-7). Spot a lifted assumption only when a different bot has re-run the laptop with all three loaded, raw numbers saved, and drift inside the cap.

Example: OQ-7's default is "Assume they can't." L-0037 records `co_residency_max_loaded_2` true for hermes3:3b and nomic-embed-text only, on a 15.91 GiB machine. The cross-encoder is not in the loaded model names. The entry is UNVERIFIED, drift exceeded 20% on several lines, and the raw arrays were not saved. Rule: OQ-7. L-0037 does not change the default.

## 12. Hybrid search falls back to local keywords

Keyword-plus-embedding search can keep answering from the local keyword index when the vector side is down. The fallback does not call out to the network. Spot it when a dead embedder still returns notes from the SQLite keyword index, with a visible warning.

Example: `search_hybrid_rrf_memory` catches `MemoryRecallUnavailable`, calls `emit_degradation_warning`, and returns the lexical results tagged `degraded:lexical_fallback`. The banner text is "dynamically degraded to FTS5 lexical retrieval." (`scripts/recall.py`). `test_rrf_hybrid_fusion_and_graceful_fts5_degradation_banner` expects that tag. This fallback is local. It is not the Step 6 recall win. No such win is recorded (section 4). Rule: PLAN.md Step 6, R3.

## 13. Chunks keep the original text and a position

A chunk is a slice of the original note, with a position, so a later citation can be checked by comparing bytes. Spot it when the stored chunk equals the note between the recorded start and end.

Example: `chunk_raw_document` stores `text` as the slice `text[chunk_start:chunk_end]` with `char_start` and `char_end` (`scripts/ollama_refinery.py`). `scripts/goal2_completion_tests.py` asserts the chunk text equals that slice. `find_evidence_anchor` stores UTF-8 offsets and the anchor check requires those integers to match the quote. A fuzzy sentence match in `exact_source_span` is a different helper. The strict check is the byte-offset one. Rule: PP-03, PLAN.md Step 7.

## Ideas, not escalations

Each idea does NOT meet the evidence bar. None is a decision.

1. Record recall@5 and recall@10 for plain keyword search on the owner set, over a vault copy, before any other change. OQ-17 is open.
2. The saved nomic idle p95 was 5490.308 ms (run 1, n=100, UNVERIFIED, L-0037). Whether to leave embeddings off until keywords are measured is untested.
3. The built-in interaction scorer's idle p95 on 50 documents was 0.466 ms and 0.804 ms (UNVERIFIED summaries, L-0037). Trying it before ONNX is an idea, not a gate.
4. Deduplicate by the exact quote, the note name and the byte start, with a generated family that includes "Meeting moved to 3pm." OQ-16 is unanswered.
5. Load one of embed, re-rank and generate at a time until a reproduced run says the 15.91 GiB machine can hold all three. OQ-7 still says assume they cannot.
6. Query rewriting (turn a short question into words the notes use, then abstain if the fact is still missing) is general practice, not yet tested in this repo.
