---
name: Mem0g: graph memory variant
description: Mem0g stores entities and relation triplets in a graph, resolves conflicts with an LLM, and marks stale relations invalid instead of deleting them.
claim_status: supported
pack: research-papers-2026-12
---

# Mem0g: graph memory variant

## What it says
- Memory is a directed labelled graph G=(V,E,L); nodes carry a type, an embedding and a creation timestamp; edges are triplets (source, relation, destination) (Mem0 §2.2, p.5).
- Two LLM stages: an entity extractor, then a relationship generator that labels links such as lives_in or prefers (§2.2, p.5-6).
- New triplets are matched to existing nodes by embedding similarity above a threshold t (p.6).
- An LLM-based resolver flags conflicting relations as obsolete.

> "marking them as invalid rather than physically removing them to enable temporal reasoning" (Mem0 §2.2, p.6)

- Retrieval has two routes: entity-centred subgraph expansion, and whole-query embedding matched against triplet text (p.6).
- Implementation uses Neo4j and GPT-4o-mini function calling (p.6).

## Caveats
- Needs a graph database plus two extra LLM passes per message; the paper does not report running it on a CPU-only laptop.

Status: supported.
