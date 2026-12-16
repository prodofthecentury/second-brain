---
name: Keep notes verbatim and add search keys instead of replacing them
description: LongMemEval reports large accuracy losses when stored memory is compressed into summaries or overwritten, and gains when extracted facts are attached as search keys to the verbatim record.
claim_status: supported
pack: ai-memory-failure-and-poisoning-2026-12
---

# Keep notes verbatim and add search keys instead of replacing them

## What the paper reports
- LongMemEval (Wu et al. 2025): indexing summaries instead of the original text cut end-to-end QA accuracy (top-10) from 0.676 to 0.252 for GPT-4o and from 0.464 to 0.216 for Llama-3.1-8B, with session-level values (Table, p. 9).
- Commercial chat memory systems lost accuracy versus direct reading: ChatGPT and Coze, both on GPT-4o, dropped 37% and 64% compared with answering from the full context (p. 6).
- Attaching extracted facts as keys to the verbatim value (key expansion) improved recall by 9.4% and QA accuracy by 5.4%, while merging ranks of separate entries hurt (pp. 8-9, 26).

## Defensive implication
- Store the original note word for word. Summaries may be added as extra search keys that point back to the original, but must not replace it.
- Treat model-written summaries as non-citable drafts.

## Caveat
Figures are for the paper's models. No 3B model result is given for these compression settings.

Status: supported (paper paraphrase; not independently re-checked).
