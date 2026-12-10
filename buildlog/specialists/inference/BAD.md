Evidence bar: a challenge to these classes needs strong evidence, meaning a measured result with the exact command, commit sha, dataset hash and output file (H1) that a different bot has re-run and marked REPRODUCED (H2), or a reproduced benchmark on data the proposer did not write or see (H6; agent-written held-out sets never count, DE-10), or a deterministic proof anyone can re-run. Vibes, forecasts (H4), single unreproduced runs, model self-checks and untested hypotheses do not qualify and stay ideas. This file is reference. Gates live in PLAN.md.

# Bad patterns when reasoning over stored facts

Each class matches BRIEF.md. Ledger paths under `/workspace/` are not in this checkout; the figures below are from `buildlog/LEDGER.md`. This tree has no `review-*`, `redteam-*` or `measure-*` file.

### 1. Calling the inference verified

A retrieved sentence, a graph link, or a chat reply is treated as proved. Spot a `verified` label on memory text or a wikilink. L-0003: 7 of 7 wrong answers were verified because they shared a word with a note (`1,250` counted for `250`). L-0009: `is_prime = lambda n: True` with `assert is_prime(2)` returned `verified=True`, confidence 1.0. `scripts/knowledge_graph.py` lines 1879 and 2048 call wikilink targets "verified". Breaks R1 and DE-06. PLAN.md Step 7 requires `memory_verified_set == 0` and a fix for the §6.1 leak, where a stored fact inherits a tool's verified flag.

### 2. A chat model judging a clash

hermes3:3b or another chat model decides that two notes contradict, and that decision drops or adds an alert. Spot `nli_mode` `llm` or `hybrid`. The default argument is `llm` (`scripts/knowledge_graph.py` line 1476). L-0020: hermes3 scored 9/20, and 9 of 11 flagged contradictions were false. Lines 1686–1688 drop an alert when the adjudicator says compatible at confidence 0.8 or more, unless the pair was explicitly contested. In `llm` and `hybrid` that adjudicator is the chat model. In `fast` the same lines let local ONNX remove a flag, past the flag-only retry L-0020 allows. Breaks DE-07.

### 3. The model's own check called verification

The model that wrote the answer also marks it checked, and the pipeline records verification. Spot a self-check that sets verified. The ban is AGENTS-READ-FIRST section 6. The recorded case is L-0009. Breaks that rule and R1.

### 4. Shared words treated as proof

Shared tokens, Jaccard, stems, or a negator count decide a match or a clash. Overlap used only to list candidates is a narrower step. The bad step is treating the score as the proof. L-0003 is verified-by-overlap. L-0014: overlap plus a negator count rejected "The movers arrive Thursday at 8" and accepted perturbed claims. `scripts/knowledge_graph.py` lines 1543–1557 gather pairs by Jaccard; lines 1557–1570 then treat that topic match as enough to fire polarity, antonym and number checks. Breaks DE-03 and DE-09.

### 5. Similarity used to merge or drop

Cosine or a cross-encoder score merges, drops, or treats two facts as the same. Finding candidates is allowed (DE-08). L-0021: contradictions scored more similar than paraphrases (MiniLM 0.946 against 0.787; nomic 0.964 against 0.882). `scripts/knowledge_graph.py` lines 1970–1978 put a pair on `duplicate_candidates` when stem Jaccard is at least 0.52, or when the cross-encoder is at least 0.78 and stem Jaccard is at least 0.40. That list is still candidates. It becomes this class if a later step merges or drops from the score. Breaks DE-08. PLAN.md Step 7 wants identity dedupe (OQ-16).

### 6. A hop that rewords the note or drops a condition

The stored fact is a paraphrase, or a slice that omits a clause such as "unless paid yearly". Spot claim text that is not byte-for-byte the evidence span. L-0015: byte equality held on H-25 (28/28), and the same entry records that a contiguous token span can drop "unless paid yearly". Breaks PP-03.

### 7. A multi-step walk with no span on every hop

A graph walk changes the answer and cites nothing new for that hop. Spot a score boost with one citation at the end. `scripts/recall.py` lines 1284–1289 add `spreading_activation:+…` to the score. `scripts/knowledge_graph.py` lines 1183–1197 overlay up to 3 hops. `tasks/claude-architecture-pass-2.md` line 18 says to leave multi-hop expansion off until an evaluation helps. That line is a proposal. PLAN.md has no such gate (README.md). Breaks PP-03 and R1 when a hop has no copied span.

### 8. A silent drop, or a clash hidden by a bad date

A fact disappears, is superseded, or is merged with no proposal the owner can see. The same class covers a clash flag that vanishes because a date failed to parse. L-0016: one ramble note was fully dropped (parse failure, 0 atoms). PLAN.md Step 7 and L-0021 name the over-merge "Meeting moved to 3pm." OQ-1 caps proposals at 5 a day. OQ-2's default is always ask. OQ-16 is still open: no WORKED entry says identity dedupe fixes the meeting case. A `ValueError` in `scripts/memory_format.py` lines 187–188 makes `temporal_windows_overlap` return false, and `scripts/knowledge_graph.py` lines 1548–1555 then skip the pair. Breaks PLAN.md Step 7 and PP-10.

### 9. An undated note treated as true now

A dateless fact is stated as current, without "as of when you wrote it". OQ-4's default is that phrase. A repo search found it only in `buildlog/open-questions.md`. No product example of the phrase, and no product example of it being left off, yet.

### 10. A web clip written into the owner's note

Clipped page text is merged into a note the owner wrote. OQ-5's default is separate sources only. No repo example yet of a clip written back into the note.

### 11. A word list for known cases, with no family

A fixed keyword or antonym list catches cases already seen, with no generated family and must-not-fire neighbours. L-0001: a blocklist left 14 of 26 rewordings wrong and still verified. `scripts/knowledge_graph.py` line 253 starts `_ANTONYM_PAIRS`. `scripts/phase5_god_features_tests.py` line 919 checks that the string `antonym_conflict` appears. That is one known case. This pass did not find a generated family for that list. Breaks R5, DE-01, DE-04 and PP-04.

### 12. Judging on the agent's own data, or on a tiny sample

A linker or clash check is called ready from pairs the builder wrote, or from a handful of items. L-0020 is 20 pairs, and the entry says that is not policy-grade. L-0022 flipped from 7/8 to 8/8. H5: 0 errors on n items only shows a rate below about 3/n. Breaks DE-10, H5 and H6.

### 13. Note text sent to an online model

Memory or inference sends vault text to a cloud model. The rule is R3, AGENTS.md line 19, and PLAN.md Step 6. No repo example yet of the memory path sending notes off the machine. A local chat model that judges clashes is class 2.

### 14. A forecast or a slogan presented as a measurement

A projection or a release line is offered as a result, with no command, sha, dataset hash and output file. L-0019: a hand-written IR was presented as a recall lift from 132 to 156; there was no parser. `CHANGELOG.md` line 64 says "`0` false positives across the live 78-atom vault". `tasks/todo.md` lines 23–25 say Chroma and FTS5 "are active and verified". Breaks H4, DE-11 and H1. The changelog line also uses the live vault (class 16, R2).

### 15. A failed bar that still exits OK

The log says the bar failed and the process returns success. L-0016: the bar was false for both models and the unittest still exited OK. Breaks DE-14. PLAN.md Step 8 asks for an enforced bar after that entry.

### 16. Testing on the live vault

A run uses the real vault. DE-17 and L-0031: Q-003 was OPEN and would run `evaluate_retrieval.py` with no args, so the vault resolves through `vault-path.txt`. `buildlog/QUEUE.md` now marks Q-003 BLOCKED, and the blocked text still names `python scripts/evaluate_retrieval.py` with no extra arguments. Breaks R2 and DE-17.

## Ideas, not escalated

1. Exit non-zero when a memory or distiller bar is false. L-0016 and DE-14 already ask. This docs pass has no new reproduced command, sha, dataset hash and output file.
2. Attach the copied span to a spreading-activation boost before that boost can change rank. General practice, not yet tested in this repo with a generated family (PP-04).
3. Keep clash policy off until owner-written pairs exist at the size L-0020 names (about 200 and 200). No such sealed set is in this repo (OQ-9, DE-10).
