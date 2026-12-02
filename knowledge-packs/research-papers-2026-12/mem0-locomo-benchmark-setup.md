---
name: LOCOMO benchmark as used by Mem0
description: Mem0 evaluates on LOCOMO: 10 long conversations, about 200 questions each, with an adversarial category excluded.
claim_status: supported
pack: research-papers-2026-12
---

# LOCOMO benchmark as used by Mem0

## What it says
- LOCOMO has 10 conversations of roughly 600 dialogue turns and 26,000 tokens each, with about 200 questions per conversation (Mem0 §3.1, p.6).
- Categories used: single-hop, multi-hop, temporal, open-domain. An adversarial category existed in the original data and was not used here (§3.1, p.6-7).
- Metrics: token F1, BLEU-1, and an LLM-as-a-Judge score J produced by a model (§3.2, p.7).
- Baselines include LangMem, Zep, A-Mem, OpenAI's ChatGPT memory feature, and RAG and full-context controls (§3.3, p.7-8).

## Caveats
- Only 10 conversations: small sample, and the questions come from one dataset.
- The judge is an LLM; the paper reports a spread (the plus-minus values in Tables 1-2) but J still inherits judge bias.
- The OpenAI baseline was run through the ChatGPT memory feature rather than an API (p.8), so it is not a controlled comparison.

Status: supported.
