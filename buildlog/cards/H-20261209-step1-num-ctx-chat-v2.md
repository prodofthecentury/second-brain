# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-step1-num-ctx-chat-v2
- Supersedes: H-20261209-step1-num-ctx-chat (PR #94, closed unmerged; Overseer FAILED round 2 of 2 at 2b5e403a01504528fc778ffde85fcb4c107003e3). The old card is not edited.
- Author bot: Cursor cloud helper (parallel, owner-requested)
- Area: laptop
- Base: current origin/master e2a0de6 (not #94's base).
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> 74 entries, 0 problems. `search num_ctx` / `ollama probe` -> no ledger entry for this change (#94's FAILED entry is handled in a separate ledger PR, not here). Dead-ends checked: DE-04 (must-not-fire neighbour: explicit temperature/num_predict/num_ctx still win), DE-05/DE-19 (no harness or pin change), DE-11 (unit tests, not a projection), DE-14 (a skipped test is reported as skipped, not as a pass).

## 1. Hypothesis (one sentence)
If `default_stream_fn` / `default_json_fn` in `scripts/streaming_chat.py` merge `recommended_ollama_runtime_options(hw, model_name=model)` into their Ollama options (caller overrides win, 4096 fallback kept), and a failed hardware probe logs a WARNING naming the exception type, then every default chat/json call carries hardware- and model-scaled `num_ctx`/`num_thread`, and a probe failure is no longer silent.

## 2. Gates (fixed now; the Overseer's #94 red gates; cannot be changed after code starts)
Hard gates (any failure = FAILED):
- G1 Probe failure logged: when `detect_hardware_profile` raises, `_default_ollama_options` emits one WARNING on logger `scripts.streaming_chat` that contains the exception type name, contains no exception message text, path or secret, and still returns `num_ctx == 4096`. A test asserts this with `assertLogs`, and that test FAILS when the log call is removed (shown by a saved mutant run in `buildlog/measurements/`).
- G2 Carried-forward #94 behaviour (code and tests taken from 2b5e403 only): `model_name` reaches `recommended_ollama_runtime_options` on both paths; compact I-quant tags get 8192 on a 16 GiB / 2 GiB-free CPU profile while other tags stay at 4096; overrides still win; keep_alive still equals `ollama_keep_alive()`; ollama-needing tests `skipUnless` ollama, and the suite has 0 errors / 0 failures / >=1 skip with `ollama` blocked.
- G3 Failing-first: the new tests are committed before the code and fail (or error) on that test-only commit; output saved in `buildlog/measurements/`.
- G4 Playbook leads with the current head sha and current evidence, status UNVERIFIED/PENDING. No 576fbbd line at the top; any history sits at the bottom, marked superseded.
- G5 Ledger: exactly one entry appended via `buildlog.py add` at the next free id on current origin/master (L-0075 now), verdict INCONCLUSIVE, claim_status UNVERIFIED; `buildlog.py check` clean. Renumbering because an open ledger PR lands first is expected and is not a gate failure.
- G6 No diff to gates, frozen ids, harness, scorer, PINNED_HARNESS_SHA, QUEUE.md, loop-allowlist.txt, sealed data or `.github/workflows/ci.yml`.
- G7 CI green on the head sha (all required jobs).
- G8 Laptop latency and memory with the larger num_ctx (8192 vs 4096 for hermes3:3b on the owner's laptop): NOT MEASURED (H7). It needs the owner's Windows laptop; the Measurer bot or a laptop runner (Antigravity/Codex via a reviewed queue item) can measure it. This PR makes no latency or memory claim, so the verdict cannot exceed INCONCLUSIVE until it is measured.

Measure (exact commands, at the head sha):
- `uv run --frozen python -m unittest scripts.speed_restore_tests -v`
- same suite with `ollama` blocked (skips): `uv run --frozen python -c "import sys,unittest; sys.modules['ollama']=None; unittest.main(module='scripts.speed_restore_tests', argv=['x','-v'])"`
- `uv run --frozen python scripts/test_all.py --only speed_restore_tests` (plus `phase4_product_tests`, which drives `streaming_chat`)
- `python3 buildlog/tools/buildlog.py check`
- Sample-size note: deterministic unit tests on fixed fake profiles, not a rate claim. They show the wiring, not laptop behaviour.

## 3. Smallest change that tests it
`scripts/streaming_chat.py` (one helper + logger, two call sites), `scripts/speed_restore_tests.py` (carried tests + one log test), playbook, measurement file, one ledger entry. Well under 300 changed code lines. No keyword lists, no corpus strings, no item-specific rules.

## 4. How it could fool us
- The log test passes for a reason other than the log call (e.g. another logger) -> mutant run with only the log line removed must fail.
- Tests skip in CI and look green -> CI has ollama installed (uv lock), so the non-skip path runs; the blocked-ollama run is shown separately.
- Claiming D3/D8/D9 all done: only num_ctx is in scope; counters (D9) stay out.
- Claiming the larger num_ctx is safe on the laptop: G8 is NOT MEASURED.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.

## Addendum (merge of master eee6037)
PR #92 took L-0075 on master. This bet's ledger entry was re-appended verbatim (except id/prev_hash/hash) with `buildlog.py add` and is now L-0076. Per G5, renumbering is not a gate failure.
