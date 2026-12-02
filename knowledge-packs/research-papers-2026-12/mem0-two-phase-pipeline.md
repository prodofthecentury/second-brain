---
name: Mem0: extract then update pipeline
description: Mem0 (Chhikara et al. 2025) turns each new message pair into candidate facts with an LLM, then decides per fact how to change the store.
claim_status: supported
pack: research-papers-2026-12
---

# Mem0: extract then update pipeline

## What it says
- Two phases: extraction, then update (Mem0 §2.1, p.3).
- Extraction input is a conversation summary S, the last m messages, and the newest message pair; an LLM function turns that prompt into a set of candidate facts (§2.1, p.3-4).
- The summary is refreshed by an asynchronous job so extraction does not wait for it (§2.1, p.4).
- Reported setup: m = 10 recent messages, s = 10 similar memories, GPT-4o-mini for every LLM call (§2.1, p.5).

## Caveat for small local models
Every LLM step above ran on GPT-4o-mini (p.5). No result in the paper uses a 3B model, so nothing here is evidence about hermes3:3b.

Status: supported (single vendor paper).
