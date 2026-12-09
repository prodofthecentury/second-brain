# Playbook: Step 1 num_ctx on default chat paths, with a logged probe failure (v2)

Status: UNVERIFIED / PENDING. Not proven until the Overseer reviews it and a different bot re-runs the commands below.

## Current evidence (lead)

- Branch: `cursor/step1-num-ctx-chat-v2-660b`, branched from origin/master `e2a0de6`, with master `eee6037` merged in at `4c85766`.
- Code sha and measured sha: `fdf266cf652604c52c682f68f174f5292e7fa06b` (round 1, for the Risk Gate's GO-WITH-CHANGES on `ef2bd7e`/`4c85766`; later commits are docs and measurement output only).
- Evidence: `buildlog/measurements/step1-num-ctx-chat-v2-fdf266c.txt` (cloud Linux box, not the laptop):
  - `uv run --frozen python -m unittest scripts.speed_restore_tests -v`: 19 tests OK.
  - The same suite with `ollama` blocked: 19 tests OK, 3 skipped.
  - `uv run --frozen python scripts/test_all.py --only speed_restore_tests`: 1/1 PASS. The 10 other suites that import `scripts.streaming_chat`: 10/10 PASS (run on the same tree just before it was committed; the file says why).
  - `uv run --frozen python buildlog/measurements/step1-num-ctx-chat-v2-mutants.py`: 9/9 mutants caught (script unchanged). Removing the log call still fails the test with "no logs of level WARNING or higher triggered on scripts.streaming_chat".
  - `uv run --frozen python buildlog/measurements/step1-num-ctx-chat-v2-probe-cache-mutants.py`: 7/7 mutants caught, and the unmutated code passes before and after the file is restored. With `use_cache=False` the probe runs 5 times in 5 calls instead of once. With the failure caching removed, a failing probe is tried 5 times in 5 calls instead of once.
- Fail-first: `buildlog/measurements/step1-num-ctx-chat-v2-failfirst.txt` (tests-only commit `4b3a316`, 2 failures and 5 errors) for the original tests. The round-1 tests are shown to bite by the mutants above, as the Risk Gate asked: the cache test pins behaviour that already existed, so it could not fail first.
- NOT MEASURED: laptop latency and memory for the larger num_ctx (8192 instead of 4096 when the laptop has at least 12 GiB RAM with 5 GiB free, or when the model is a compact I-quant; 16384 at 28 GiB RAM or more). This needs the owner's Windows laptop. The Measurer bot, or a laptop runner working from a reviewed queue item, can measure it.
- Claim status: UNVERIFIED (author only). Ledger: L-0077 (INCONCLUSIVE; renumbered from L-0076 after #112 took L-0076 on master `9177951`, and before that from L-0075 after #92 took L-0075). The id may be renumbered again if another ledger PR lands first.

## Problem

PLAN.md Step 1 leftover: the default `default_stream_fn` / `default_json_fn` Ollama calls sent `keep_alive` but no hardware-scaled `num_ctx`/`num_thread`, while `chat_with_fallback` already merged `recommended_ollama_runtime_options`. The first attempt (PR #94) was ruled FAILED because a failed hardware probe fell back to 4096 silently, its playbook led with stale evidence, and it was not based on current master.

## Dead ends

- A silent `except Exception: hw = None` fallback: the owner can't tell why the context is small.
- Logging `str(exc)` or a traceback: a probe error can carry host paths. Only the exception type is logged.
- Retrying a failing probe on every chat call (found by the Risk Gate at `4c85766`): each call paid for the probe again and logged again.
- Changing `reason_bench_models.RawChatClient`: rejected, because that client deliberately leaves out hardware options so runs stay comparable.

## Solution

1. Card first (`buildlog/cards/H-20261209-step1-num-ctx-chat-v2.md`), then failing tests, then code.
2. `_default_ollama_options(model, **overrides)` in `scripts/streaming_chat.py` merges `recommended_ollama_runtime_options(hw, model_name=model)`, and caller overrides win. On a probe exception it logs one WARNING on logger `scripts.streaming_chat` naming the exception type only, then falls back to the None-profile options (num_ctx 4096).
3. Tests that need ollama use `skipUnless`. A subprocess test checks the suite skips cleanly when ollama is blocked.
4. Round 1: a failed probe is remembered, keyed on the probe callable, for `HARDWARE_PROFILE_CACHE_TTL_SECONDS` (30 s), the same window a successful probe is cached for. Inside that window the 4096 fallback is reused with no new probe and no new warning; after it the probe is tried again. `HardwareProbeCacheTests` counts probe calls.

## History (superseded; kept for the record only)

- Pre-round-1 evidence (superseded by `fdf266c`): code `1b93853`, measured `852763b`, in `buildlog/measurements/step1-num-ctx-chat-v2-852763b.txt`: 16 tests OK; 16 OK and 3 skipped with ollama blocked; 10/10 suites; 9/9 probe-log mutants caught.
- PR #94 (`cursor/step1-num-ctx-chat-660b`, closed unmerged at 2b5e403): its 576fbbd measurement was superseded inside #94 itself (CI failed on the 4096 expectation). Its 75555b7 code (model_name pass-through, ollama skip) is carried forward here unchanged apart from the probe log.
