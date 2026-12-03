# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q009-reason-bench
- Author bot: Antigravity (queue worker, Q-009)
- Area: reasoning
- Prior attempts checked: `python buildlog/tools/buildlog.py search reason_bench` -> L-0048, L-0051, L-0054, L-0055 (CI/box harness and sandbox runs; no laptop `pr`-tier live Ollama run yet). Dead-ends checked: DE-05, DE-07, DE-14, DE-15, DE-17, DE-19.

## 1. Hypothesis (one sentence)
One run of `python -m scripts.reason_bench run --tier pr --models hermes3:3b --base-url http://localhost:11434` inside a clean detached checkout of `origin/master` (`<tmp>`) on the harness temporary vault ends with exit code `0` and `hard_failure_count=0`, with wall-clock between recorded ISO start and end timestamps recorded (not gated).

## 2. Gates (fixed now, copied from QUEUE.md Q-009 and loop-allowlist.txt; cannot be changed after code starts)
- Hypothesis (copied from Q-009, fixed before the run): one run of the `pr` tier on the harness temporary vault ends with exit code `0` and `hard_failure_count=0`, and its wall-clock between recorded start and end timestamps is recorded, not gated, because the time goes to local CPU model calls (`docs/reasoning-benchmark-spec.md` section 10 estimates about one night for this tier, an unmeasured estimate that this task is the first to check, and not a pass/fail gate). The harness stores no per-item latency (`items.jsonl` and `run.json` have no timing fields), so that wall-clock is the only timing; invent no others. Do one run. A non-zero `hard_failure_count` or exit code `1` is a finding to report, not a reason to rerun.
- Pre-registered stop rule (fixed before the run): if the command has not printed its final `run_dir=` / `hard_failure_count=` lines after `14` hours of wall-clock from the recorded start, stop the process and report `INCONCLUSIVE`. Do not watch `items.jsonl` mid-run (written only at the end; no per-item progress). If the 14-hour limit is reached, record only the start timestamp, that the 14-hour limit was reached, and any stdout already captured under the redaction rules.
- Fast-fail / environment block rule (`Q-009`, `loop-allowlist.txt`): install nothing (`no ollama pull, pip install, or uv`), set no `BRAIN_VAULT_DIR`, `BRAIN_OLLAMA_HOST`, `OLLAMA_HOST`, or `BRAIN_OLLAMA_TIMEOUT`, and pass no extra flags. If `hermes3:3b` is missing, Ollama is not reachable at `http://localhost:11434`, or the command exits `2` (e.g., `model warm-up failed` or `ModuleNotFoundError`), write `STATUS BLOCKED` with that one-line redacted reason and stop without retrying another model, flag, or interpreter.
- Redaction (Red-team binding): replace `run_dir=` value with `<RUN_DIR>`, redact any absolute path, drive letter, username, or host name, refer to the detached worktree only as `<tmp>`, leave both `sb-reason-bench-*` temp folders untouched without paths, and commit only `hard_failure_count=<N>`, exit code, ISO start/end timestamps, and counts (for `HARD` lines only count per gate name) in `buildlog/measurements/reason-bench-2026-12-03.txt`. Never commit anything from `bench/reasoning/results/` or temp folders.
- Measure: exact command `python -m scripts.reason_bench run --tier pr --models hermes3:3b --base-url http://localhost:11434` inside `<tmp>` (`dataset_hash`: `bench/reasoning/corpus/dev` core `pr` tier on `origin/master`).
- Sample-size note (`H5`): `n=1` laptop run of the `pr` tier; `RESULT` stays `INCONCLUSIVE` / `UNVERIFIED` until a second reader matches `STATUS.md` lines to committed output (`OQ-18`).

## 3. Smallest change that tests it
Add this card, redacted output summary `buildlog/measurements/reason-bench-2026-12-03.txt` (if the run completes rather than fast-failing `BLOCKED`), ledger entry + `LEDGER.md`, and `QUEUE.md` status mark (<100 lines total, zero code or allowlist edits).

## 4. How it could fool us
- Leaking absolute paths or usernames from `run_dir=` or error text (prevented by strict `<RUN_DIR>` / `<REDACTED_PATH>` scrubbing before writing any file or `STATUS.md` line).
- Retrying with `uv` or starting unlisted background commands on exit `2` (forbidden by `Q-009` and `loop-allowlist.txt`).

## 5. Kill condition
Exit `2` (`STATUS BLOCKED`, no retry) or `14` hours wall-clock (`INCONCLUSIVE`, stop process).
