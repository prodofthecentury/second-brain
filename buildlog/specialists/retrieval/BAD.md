A challenge to these classes needs strong evidence: a measured result (exact command, commit sha, dataset hash, output file) that a different bot has REPRODUCED; or a reproduced benchmark on data the proposer did not write or see (agent-written held-out sets never count); or a deterministic proof anyone can re-run. Vibes, forecasts, single unreproduced runs and model self-checks do not qualify. Weak ideas stay notes. See LOOP.md.

## 1. A hit, a score, or "yes" labelled verified

A retrieved note or a high score means the note might help. Verified means a fixed check a second checker re-runs. Memory text stays supported or likely. Spot it when the label says verified because something was retrieved or the model said yes.

Example: L-0003 (FAILED, REPRODUCED, PR #9, sha 02853e3) marked an answer verified on a shared word of three or more letters: 7/7 wrong, including "1,250" as support for "250". `scripts/ollama_refinery.py` `_optional_model_support_check` asks "Does the evidence support the claim? Answer yes or no." when `BRAIN_DISTILL_MODEL_SUPPORT_CHECK` is on. Rule: R1, DE-03, DE-06, L-0009.

## 2. Shared words treated as proof

A shared word does not mean the note answers the question. Spot it when an overlap count or a fuzzy ratio is treated as proof.

Example: L-0014 (FAILED, REPRODUCED, PR #8) used word overlap plus a negator count, rejected "The movers arrive Thursday at 8", and accepted perturbed claims. `evidence_supports_claim` passes on one content word of four or more letters (two when the claim has three or more). `exact_source_span` can take the closest sentence at ratio 0.72. Rule: DE-03, DE-09.

## 3. Cosine used to drop or merge facts

Contradictions can score closer than paraphrases, so a cutoff glues opposite facts. Spot it when "similar enough" overwrites a stored fact.

Example: L-0021 (FAILED, REPRODUCED). MiniLM: contradictions 0.946, paraphrases 0.787. nomic: 0.964 and 0.882. The gap size is a construction artefact; the direction is the problem. `scripts/sota_benchmark.py` `_Mem0StyleFlatMemoryStore` (a comparison store, without the brain's byte anchors) replaces a kept fact at cosine 0.96. Rule: DE-08. PLAN.md Step 7 dedupes by same text, note and position.

## 4. The 3B model as judge

hermes3:3b may rank, title and flag. It does not decide that notes clash, that a passage is enough, or that its own search was right. Spot it when the chat model is the only acceptor.

Example: L-0020 (FAILED, REPRODUCED): hermes3 9/20, and 9 of 11 flagged contradictions were false. n=20 only bounds a zero-error rate by about 3/20 (H5). L-0022 flipped from 7/8 to 8/8. Rule: DE-07.

## 5. Retrieval against the live vault

Search tests run on a copy. Spot it when the command has no vault-copy directory and follows the installed brain pointer.

Example: L-0031 (FAILED, REPRODUCED, PR #16, sha f2019827). Q-003 was OPEN. `scripts/evaluate_retrieval.py` takes only `--output`. The ledger records a no-args run reading live atoms, writing `%LOCALAPPDATA%\SecondBrain\security\embed-cache.sqlite3`, and opening the live `.chroma` read-write. L-0032 (WORKED, sha 9714560b) marked Q-003 BLOCKED. Rule: R2, DE-17.

## 6. An online embedder, re-ranker, or memory call

Embeddings, re-ranking and memory stay on the laptop. Spot it when retrieval calls a public model host.

Example: `scripts/ollama_utils.py` embeds via local Ollama. `scripts/host_adapters.py` defines `openai_online` at `https://api.openai.com/v1` with `enabled=False` (Anthropic and Gemini the same, off). No online embedder was found on the embed path. Switching one on for memory would be the breach. Rule: R3.

## 7. Blocklists, copied test phrases, one-question patches

A banned-word list or a one-question patch fails on the next wording. Spot it when the retriever contains test phrases, or the only check is the question that just failed.

Example: no repo example yet in `scripts/recall.py` or `scripts/evaluate_retrieval.py`. The same cheat is L-0001 (FAILED, REPRODUCED, PR #9, sha 02853e3): blocklist `half|eats|sells|divided|splits`, 14 of 26 rewordings still wrong and verified. L-0006 is four narrow patches, each reopening a neighbour. Those rows are the calculator. The rule still covers search. Rule: R5, DE-01, DE-04.

## 8. An already-seen set used as the gate

Step 6 starts with recall@5 and recall@10 on the owner's "find the note" questions, over a vault copy. Spot it when `tasks/plan.md` Goal 7 is quoted as that baseline.

Example: Goal 7 says `Recall@5 = 1.000` and `0/10` trap false positives. `docs/retrieval-evaluation-results-2026-11-15.json` is `owner_approved`, with 10 answerable queries, candidate recall 1.0, and a holdout split of 8 at 1.0. It has a dataset hash and no command or commit sha. Zero misses on 10 only bounds the miss rate by about 3/10 (H5). OQ-17 is open. `docs/retrieval-evaluation-proposed.json` is agent-drafted (2026-11-22) and `pending_owner_review`. Rule: H6, DE-10, L-0010, L-0029.

## 9. A number with no command, sha, hash and output file

A figure belongs to the commit it was measured on. The author's run stays UNVERIFIED until another bot re-runs it. Spot it when those four things are missing.

Example: L-0016 (INCONCLUSIVE, UNVERIFIED, PR #8, sha 0a1d341) has no dataset hash. Hermes went from 0.763/0.853 to 0.842/0.846 held-out, and 0.565/0.857 on an unseen set. L-0037 names the command, sha `d3fec62b0f76869bec094c0c26e95c848b2643ac`, hash `4088555d8d6c516382a29c5fc651c9d5ab7bcf39d2a97f563d7f2838c09b57e5`, and `buildlog/measurements/laptop-2026-12-02-run1.txt` plus `run2.txt`, and is still UNVERIFIED. While-generating 12-document p95 drifted 785.585 ms vs 469.462 ms (40.24%). Raw arrays were not saved. Rule: H1, H2, H5.

## 10. Re-rank during generation, or the 400 ms gate called met

Re-rank runs before the chat model writes, while idle. The gate is 12 documents, p95 at or under 400 ms, and it is unmet. Spot it when timings were taken during generation, or two idle summaries are called a pass.

Example: DE-16 and L-0028, PR #14 at `d3fec62b0f76869bec094c0c26e95c848b2643ac`, n=30, raw arrays not saved. Idle p95 228.926 ms and 204.841 ms. During generation 785.585 ms and 469.462 ms. The Overseer recomputed the summaries and did not re-run the laptop. The "no re-rank during generation" test is still to come (PLAN.md Step 6). `rerank_recall_results` still scores up to 12 documents with ONNX when that scorer is present. Rule: DE-16.

## 11. A chunk that is not the owner's words

A memory chunk is the owner's words, with the source attached. Spot it when the text is a paraphrase, the range is missing, or the match is fuzzy.

Example: `chunk_raw_document` keeps exact slices with `char_start` and `char_end`. `exact_source_span` can still accept a closest sentence at ratio 0.72. L-0015 (WORKED, REPRODUCED) scored 28/28 on H-25 by byte equality, and a contiguous span can still drop a condition ("...unless paid yearly"). Rule: PP-03, R1.

## 12. A rewrite that adds facts, then checks itself

A rewritten question that adds a name, date or claim is a different question. The model that wrote it cannot mark it correct. Spot it when the new query contains facts absent from the question and the notes.

Example: no repo example yet. No query rewriter was found. Method talk is general practice, not yet tested in this repo. Rule it would break: R1, DE-07.

## 13. A forecast, or a bar that does not fail the run

A projected score is not a result. A printed bar that is ignored lets a failed run look like a pass. Spot it when a future recall is written up as done, or a false pass-flag still exits OK.

Example: L-0019 (FAILED, REPRODUCED): "lifts recall from 132 to 156/160" failed because `ir_proto.py` scores hand-written terms and has no parser. OQ-12 calls 156 a FORECAST. L-0016: `BAR_MET` was false and the unittest still exited OK. Rule: H4, DE-11, DE-14.

## 14. A path check that ignores shortcuts

A symlink or a Windows junction can point at the real notes while the path looks like a copy. Spot it when one side is resolved and the other is only normalised.

Example: L-0034 (FAILED, REPRODUCED, PR #14, sha 1f10220f). Unresolved paths were compared with a resolved `--vault-copy`. A live vault behind a symlinked ancestor was not refused when it carried a marker (DE-18). Current `path_key` in `tools/measure_laptop.py` resolves before the case-fold. That reading is not a new measured pass. Rule: DE-18, R2.

## Ideas, not escalations

Each line does NOT meet the evidence bar. None is a decision.

1. Refuse a retrieval run with no vault-copy directory, or one that resolves onto the live vault or the repo.
2. Accept a span only when the stored characters equal the source between the recorded start and end.
3. Merge facts only on text, note and position. OQ-16 is still open.
4. If a rewriter is added, list the words it introduced and have a different checker reject new facts.
5. Put a recall or latency figure in a gate only with command, sha, dataset hash, output file, and a second bot's re-run, and say what n can prove.
6. Leave the 400 ms idle gate unmet until the three controlled laptop runs in PLAN.md Step 6 exist.
