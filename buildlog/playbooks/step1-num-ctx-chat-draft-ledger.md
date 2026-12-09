# Playbook draft: Step 1 num_ctx chat wiring + deferred ledger append

Status: UNVERIFIED / PENDING. Not proven until the Overseer reviews it and a different bot reproduces the measure command.

## Problem

PLAN.md Step 1 leftover names keep_alive, num_ctx and counters (D3/D8/D9). PR #11 is merged. Redesign review text for those defect ids is not in this repo. `default_stream_fn` / `default_json_fn` already sent keep_alive but omitted hardware-scaled `num_ctx`, while `chat_with_fallback` already merges `recommended_ollama_runtime_options`.

Parallel open PR #89 already appends L-0070–L-0074 on the same master base (69 entries). Appending another L-0070 on this branch would fork the hash chain.

## Dead ends checked

- DE-04: family-style unit test with must-not-fire neighbour (explicit overrides still win).
- DE-05 / DE-19: no harness isolation or PINNED_HARNESS_SHA change.
- Changing `reason_bench_models.RawChatClient` keep_alive/num_ctx: rejected; that client deliberately does not merge hardware options (comparability).
- Inventing D9 "counters" without the redesign review: rejected.

## Solution

1. Card first (`H-20261209-step1-num-ctx-chat`), then smallest code change in `streaming_chat.py`.
2. Measure with the card's exact unittest command; save raw output under `buildlog/measurements/`.
3. Do **not** append to `entries.jsonl` while PR #89 holds L-0070–L-0074. Leave an add-ready draft at `buildlog/ledger/drafts/step1-num-ctx-chat.json`.
4. After #89 merges: `python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/step1-num-ctx-chat.json` (Ledger Keeper).

## Outcome

PENDING. Code sha measured: `576fbbdb0283c65df158f6ff3ec6f258240fb4e9` (4/4 tests OK including neighbour keep_alive tests). Claim status UNVERIFIED. Branch: `cursor/step1-num-ctx-chat-660b`.

Correction (red-team round 1, fix round 2 of 2): the 576fbbd measurement above is superseded. 576fbbd failed CI (its test expected the None-profile 4096 while CI's detected profile gives 8192). Current measured code sha: `75555b7a3fd48ca73cd839ffa7c58a506d25bc01`, which also passes `model_name` through to `recommended_ollama_runtime_options` and skips the ollama-dependent tests when `ollama` is absent. Evidence: `buildlog/measurements/step1-num-ctx-chat-75555b7.txt`. Claim status UNVERIFIED.
