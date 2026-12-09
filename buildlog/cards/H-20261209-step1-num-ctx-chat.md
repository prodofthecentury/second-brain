# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-step1-num-ctx-chat
- Author bot: Cursor cloud helper (parallel, owner-requested)
- Area: laptop
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> 69 entries, 0 problems. `search keep_alive` / `num_ctx` / `recommended_ollama` / `default_stream_fn` / `streaming_chat` -> no prior ledger entry on this gap. Dead-ends checked: DE-04 (ships a must-not-fire neighbour: caller-supplied options still win), DE-05/DE-19 (no harness or pin change), DE-11 (measured unit test, not a projection). PLAN.md Step 1 leftover: keep_alive, num_ctx and counters (D3/D8/D9). keep_alive already wired via `ollama_keep_alive()` in `default_stream_fn` / `default_json_fn`. Redesign review text for D3/D8/D9 is not in this repo; this card takes the PLAN-named `num_ctx` item only. Counters (D9) stay out of scope.

## 1. Hypothesis (one sentence)
If `scripts/streaming_chat.py` `default_stream_fn` and `default_json_fn` merge `recommended_ollama_runtime_options(...)` into the Ollama `options` dict (with existing temperature/num_predict overrides winning), then every default chat/json Ollama call includes a hardware-scaled `num_ctx` (and `num_thread`), matching the path already used by `chat_with_fallback`, and keep_alive stays on `ollama_keep_alive()`.

## 2. Gates (fixed now, copied from PLAN.md or the Overseer; cannot be changed after code starts)
- Hard gates (any failure = FAILED): unit test proves `num_ctx` and `num_thread` are present on both default stream and json Client.chat payloads; caller overrides for temperature/num_predict still appear; keep_alive still equals `ollama_keep_alive()`; no change to gates, frozen ids, harness, scorer, PINNED_HARNESS_SHA, QUEUE, or loop-allowlist.
- Measure: `uv run --frozen python -u -m unittest scripts.speed_restore_tests.StreamingChatRuntimeOptionsTests -v` (plus the existing phase4 stream/json smoke that still passes).
- Sample-size note: this is a deterministic unit test (n=payload assertions), not a rate claim.

## 3. Smallest change that tests it
- `scripts/streaming_chat.py`: one helper that builds options from `recommended_ollama_runtime_options`, then updates with the current temperature/num_predict; use it in `default_stream_fn` and `default_json_fn` only.
- `scripts/speed_restore_tests.py`: new test class with a must-fire case (num_ctx present) and a must-not-fire neighbour (explicit override values for temperature/num_predict still win; keep_alive still from helper).
- Expected size: well under 300 changed lines. No keyword lists, no corpus strings, no item-specific rules.

## 4. How it could fool us
- Claiming D3/D8/D9 are all done when only num_ctx is wired and the redesign text is still missing.
- Applying num_ctx only in tests via a mock profile while production still omits it (avoid by asserting on the real Client.chat kwargs after a patched Client).
- Changing reason_bench RawChatClient (deliberately does not merge hardware options for comparability) under the same card.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.

## Post-card note (process)
Ledger append deferred to `buildlog/ledger/drafts/step1-num-ctx-chat.json` because open PR #89 claims L-0070–L-0074 on the same master base. Ledger Keeper: `python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/step1-num-ctx-chat.json` after #89 merges. Do not invent gate changes.
