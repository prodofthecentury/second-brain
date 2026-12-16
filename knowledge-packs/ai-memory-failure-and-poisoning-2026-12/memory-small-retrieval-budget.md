---
name: Small retrieval budget, hybrid search, and evidence placement
description: Related-but-wrong passages and long raw histories sharply cut small-model accuracy; a small top-k, hybrid lexical plus dense retrieval, and placing key evidence near the question help.
claim_status: supported
pack: ai-memory-failure-and-poisoning-2026-12
---

# Small retrieval budget, hybrid search, and evidence placement

## What the papers report
- The Power of Noise (Cuconasu et al. 2024): adding related passages that do not contain the answer cut accuracy of 4-bit 2.7B to 7B models by up to about 68% (for example Llama2-7B 0.5642 to 0.1795, Phi-2 2.7B 0.4438 to 0.2360). BM25 beat dense Contriever recall at k = 4 (0.5237 vs 0.4784). Placing the relevant passage in the middle of the prompt gave the worst result (0.1795 middle vs 0.3781 near the question on Llama2-7B) (pp. 5-9).
- LongMemEval (Wu et al. 2025): Llama-3.2-3B-Instruct fell from 0.636 with only the evidence sessions to 0.010 when given about 115k tokens of full history, and reached 0.508 with round-level retrieval (p. 26). Llama-3.1-8B accuracy peaked near 3k retrieved tokens (p. 9). Even with the right memory retrieved, Llama-3.1-8B still answered wrong 24.6% of the time (p. 28).
- MemoryGraft (Srivastava and He 2025): a hybrid union of lexical and dense retrieval gave unverified records two routes into results when they shared the pool (pp. 8-9).

## Defensive implication
- Retrieve a few (about 3 to 5) intact notes and keep retrieved context small.
- Combine lexical search (BM25 or FTS5) with dense search, but keep unreviewed material out of both.
- Put the most trusted evidence closest to the question.
- Present notes in structured fields with date, source and review status, oldest to newest.
- Answer "I don't know" when retrieved notes are only topically related and contain no supporting span.

Status: supported (paper paraphrase; not independently re-checked).
