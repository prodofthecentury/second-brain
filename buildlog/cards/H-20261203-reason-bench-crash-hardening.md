# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-reason-bench-crash-hardening
- Author bot: Cursor Agent
- Area: harness
- Prior attempts checked: `.venv/bin/python buildlog/tools/buildlog.py search reason_bench` on master `2c53cc384b0a953737cb6f4d1da5be989dbaf811` (67 entries, 0 problems). Hits: L-0048, L-0051, L-0054, L-0055, L-0066, L-0067. None cover a post-loop crash. Dead-ends: DE-04 (this card ships a generated family, including must-not-fire neighbours, in both SymPy modes). DE-19 stays closed: any pin move is a descendant of `665229f`, which resolves the base to a sha. L-0066 and L-0067 are not retried: they need a live Ollama. This bet is the crash path, not another pr-tier score.

## 0. What was re-located (no code yet)

Q-022 (pr tier, hermes3:3b, sha `070a1ac`, exit 1 after 77 min, traceback lost) is **supported** only, not reproduced. The same shape is on master `2c53cc38` (these lines match `070a1ac`):

- `scripts/reason_bench.py:4166` calls `client.assert_digest_unchanged()`. The `except` at `:4167` catches only `ModelClientError`. `scripts/reason_bench_models.py:228` `warm()` has no handler. `:253-259` calls `warm()` and raises `ModelClientError` only when the digest string changes. `httpx.ConnectError`, `ReadTimeout`, `HTTPStatusError`, and `RuntimeError` (httpx 0.28.1: `Cannot send a request, as the client has been closed.`) leave `main`. `main` (`:3866-3873`) maps `BenchError` to exit 2. It does not catch `ModelClientError` itself.
- The 180 s watchdog (`:4095-4097`) calls `client.close()`. A later item, and the final `warm()`, then hit that `RuntimeError`.
- `items.jsonl` is written at `:4174`, after the digest check. A crash there drops the item rows. `run_dir=` is printed only after that write (`:4210`).

## 1. Hypothesis (one sentence)
If the post-loop digest check turns any non-`ModelClientError` into a `BenchError` carrying the token `DIGEST_CHECK_FAILED` (exit 2, no traceback), a hang reopens the httpx client before the next item, and `items.jsonl` plus `run.json` are written before that check, then a fake `warm()` that raises `httpx.ConnectError` or `RuntimeError` at the check exits 2 with the token and the item file still on disk, the item after a watchdog hang still gets a live client, and a clean run plus a `ModelClientError` digest mismatch keep their current exit and message.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates: the family below fails when its fix is reverted; neighbours stay on the old contract. Both SymPy modes, the same pair the reason-engine CI job uses (`uv run --frozen` with sympy 1.14.0, then `uv pip uninstall --python .venv/bin/python sympy` and `uv run --no-sync`). No network, no Ollama, `BRAIN_VAULT_DIR` is a temp dir. No scorer, gate, frozen-id, pinned-env, sealed-data, allowlist, or `QUEUE.md` edit.
- Measure: `uv run --frozen --no-dev python -m unittest scripts.reason_bench_tests.LiveCrashHardeningTests -v`, then the same class with SymPy uninstalled. Mutation: revert each fix, re-run the class, confirm the matching test fails, restore.
- Sample-size note: these are generated fakes, not the 160-item suite. They prove this control flow. They do not prove why Q-022 died. That cause stays supported, not reproduced. n here does not bound an error rate on the bench.
- Comparability: reason_bench results from before this change and after it are not comparable without a re-baseline. The harness bytes change. Do not treat an old run and a new run as the same ruler.

## 3. Smallest change that tests it
`scripts/reason_bench.py` (write the run files, then the digest check; reopen after a hang), `scripts/reason_bench_models.py` (`reopen`, and bind the in-flight stream to the client object it started with), and a new class in the existing `scripts/reason_bench_tests.py` (already registered in `scripts/test_all.py`). Aim under 300 changed lines. No keyword lists and no item-specific rules.

Pin: L-0029 records the pin as the Actions variable `PINNED_HARNESS_SHA` and a tag. The fallback file is `.github/harness-pin` on the base ref. It is not a line in `ci.yml` (do not edit workflows). This PR writes `.github/harness-pin` with the sha whose protected blobs match the new harness. The variable itself is not in the repo. The fingerprint job passes on the new bytes only when that variable points at this sha. DE-19: the sha contains the `665229f` base-resolve fix.

## 4. How it could fool us
A test that raises the error in the test body and never calls `main`. A hang test that never calls `close`/`reopen`. A mismatch neighbour that only checks exit 2 and would still pass if the message became the new token. Tuning a string copied from a bench item.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.

## 6. Fix round 1 (Red-team GO-WITH-CHANGES on f3a74ff)

The first mutation note was too narrow. Replacing `reopen()` with `close()` failed the hang test, and that was all the reopen check did. A no-op `reopen()`, a `join()` with the timeout dropped, and a `reopen()` that skips `previous.close()` still passed. Fix round 1 adds assertions that fail for each of those three.

A digest failure still keeps `items.jsonl`, and it writes `run.json` with `not_verified`, `incomplete`, and `digest_check: failed`. It does not write the finished run (no `comparability`, no `accuracy`) before or instead of that marker. A non-empty `--out` exits 2 before any of those files are written. `baseline --write` exits 2 on a run marked not verified, and still writes an unmarked run. `DIGEST_CHECK_FAILED` prints the exception class and a message with URLs and host:port removed. A `ModelClientError` digest mismatch keeps its old message.

Hung workers are not stopped in round 1. Round 2 joins each hung worker for 8 seconds after `reopen()` sets the abandon event and closes the old client. That wait is bounded. It is not an unbounded pile of threads.

## 7. Fix round 2 (last round; Red-team and Overseer on cd1e4827)

`--out` is refused before any model client is built. The cases are a non-empty directory, a hidden file only, a plain file, a symlink (dangling or live), and an unwritable directory. The error is a `BenchError` (exit 2). `FileExistsError` is not left uncaught.

`baseline --write` is an allowlist. It copies a run only when `verified` is true and `digest_check` is `passed`. The harness writes those two fields only after the digest check returns. `{}`, a missing `verified` field, `verified: false`, stripped markers, `failed`, `skipped`, a list, bad JSON, and a missing file each exit 2 with a clean error.

`redact_endpoints` is the one redactor. It is applied to the warm-up line, the digest error, `items.jsonl`, `run.json`, and `summary.md`. It covers `HTTP://`, underscore hosts, bare host or IP with a port, `unix://`, and `%3A`.

Mutation command: `.venv/bin/python buildlog/tools/crash_hardening_mutants.py` on the harness commit. Result on this box: 31 killed, 0 real survivors, 1 equivalent (`close_then_replace_equivalent`), 0 errors, 32 total, exit 0. [UNVERIFIED] The equivalent closes the old client and then installs the new one. The observable state matches install-then-close. The strict reading "zero survivors, including equivalents" is not met. Tests: 23/23 in both SymPy modes. [UNVERIFIED]

608751c is not the pin. The pin is the round-2 harness commit. reason_bench results before and after this harness change are not comparable without a re-baseline. The Actions variable is not set. No tag is pushed. L-0068 stays L-0068.
