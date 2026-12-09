# Playbook: Step 1 num_ctx on default chat paths, with a logged probe failure (v2)

Status: UNVERIFIED / PENDING. Not proven until the Overseer reviews it and a different bot re-runs the commands below.

## Current evidence (lead)

- Branch: `cursor/step1-num-ctx-chat-v2-660b`, based on origin/master `e2a0de6`.
- Code sha: `1b9385371858933dfd032dad25cc18784f70fac4`. Measured sha: `852763b6a7d49d5b9f62fcc563fd7a4919f643e5` (code plus the mutant script; later commits are docs, measurement output and ledger only).
- Evidence: `buildlog/measurements/step1-num-ctx-chat-v2-852763b.txt` (cloud Linux box, not the laptop):
  - `uv run --frozen python -m unittest scripts.speed_restore_tests -v`: 16 tests OK.
  - The same suite with `ollama` blocked: 16 tests OK, 3 skipped.
  - `uv run --frozen python scripts/test_all.py --only speed_restore_tests`: 1/1 PASS. The 10 other suites that import `scripts.streaming_chat`: 10/10 PASS.
  - `uv run --frozen python buildlog/measurements/step1-num-ctx-chat-v2-mutants.py`: 9/9 mutants caught. Removing the log call fails the test with "no logs of level WARNING or higher triggered on scripts.streaming_chat".
- Fail-first: `buildlog/measurements/step1-num-ctx-chat-v2-failfirst.txt` (tests-only commit `4b3a316`, 2 failures and 5 errors).
- NOT MEASURED: laptop latency and memory for the larger num_ctx (8192 instead of 4096 when the laptop has at least 12 GiB RAM with 5 GiB free, or when the model is a compact I-quant; 16384 at 28 GiB RAM or more). This needs the owner's Windows laptop. The Measurer bot, or a laptop runner working from a reviewed queue item, can measure it.
- Claim status: UNVERIFIED (author only). Ledger: L-0076 (INCONCLUSIVE; renumbered from L-0075 after #92 took L-0075 on master). The id may be renumbered again if another ledger PR lands first.

## Problem

PLAN.md Step 1 leftover: the default `default_stream_fn` / `default_json_fn` Ollama calls sent `keep_alive` but no hardware-scaled `num_ctx`/`num_thread`, while `chat_with_fallback` already merged `recommended_ollama_runtime_options`. The first attempt (PR #94) was ruled FAILED because a failed hardware probe fell back to 4096 silently, its playbook led with stale evidence, and it was not based on current master.

## Dead ends

- A silent `except Exception: hw = None` fallback: the owner can't tell why the context is small.
- Logging `str(exc)` or a traceback: a probe error can carry host paths. Only the exception type is logged.
- Changing `reason_bench_models.RawChatClient`: rejected, because that client deliberately leaves out hardware options so runs stay comparable.

## Solution

1. Card first (`buildlog/cards/H-20261209-step1-num-ctx-chat-v2.md`), then failing tests, then code.
2. `_default_ollama_options(model, **overrides)` in `scripts/streaming_chat.py` merges `recommended_ollama_runtime_options(hw, model_name=model)`, and caller overrides win. On a probe exception it logs one WARNING on logger `scripts.streaming_chat` naming the exception type only, then falls back to the None-profile options (num_ctx 4096).
3. Tests that need ollama use `skipUnless`. A subprocess test checks the suite skips cleanly when ollama is blocked.

## History (superseded; kept for the record only)

- PR #94 (`cursor/step1-num-ctx-chat-660b`, closed unmerged at 2b5e403): its 576fbbd measurement was superseded inside #94 itself (CI failed on the 4096 expectation). Its 75555b7 code (model_name pass-through, ollama skip) is carried forward here unchanged apart from the probe log.
