# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-reason-bench-crash-hardening
- Author bot: Cursor cloud agent (parallel helper)
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on master `38ec5c1e` (69 entries, 0 problems). Search: `reason_bench`, `Q-022`, `traceback`, `crash`, `harden`, `DIGEST_CHECK`, `post-loop`. Hits: L-0066 (Q-009 warm refuse), L-0067 (Q-017), L-0068 (Q-022 unhandled traceback before `run_dir=`; also the closed #75 entry that collided on that id). Dead-ends: DE-04 (family + must-not-fire neighbours, both SymPy modes), DE-19 (no pin move in this PR). Open PRs: none for crash hardening. Closed #75 / branch `cursor/reason-bench-crash-hardening-b6f2` flipped `.github/harness-pin` and was rejected; this bet ships the fail-closed path only, with no pin/tag/QUEUE/allowlist/scorer/frozen-id/sealed-data edit.

## 0. What was re-located (no code yet)

Q-022 / PR #71 (L-0068 after re-chain; worker report first used L-0066): pr-tier hermes3:3b ran ~4616s then exited 1 with a traceback before `run_dir=`. Final exception line was not kept. Cause is **supported**, not reproduced. On master `38ec5c1e` the same shape remains:

- `_run_live` post-loop `client.assert_digest_unchanged()` catches only `ModelClientError`. `warm()` inside it has no transport handler. `httpx.ConnectError` / `ReadTimeout` / `HTTPStatusError` / `RuntimeError` ("client has been closed") leave `main`. `main` maps `BenchError` to exit 2 and does not catch bare `Exception`.
- Hang watchdog calls `client.close()`. A later item or the final digest `warm()` can then hit that `RuntimeError`.
- `items.jsonl` is written after the digest check, so a crash there drops the rows and never prints `run_dir=`.

## 1. Hypothesis (one sentence)
If the post-loop digest check turns any non-`ModelClientError` into a `BenchError` carrying `DIGEST_CHECK_FAILED` (exit 2, no traceback), a hang reopens the httpx client before the next item, and `items.jsonl` plus an incomplete `run.json` are written before that check, then a fake `warm()` that raises `httpx.ConnectError` or `RuntimeError` at the check exits 2 with the token and the item file still on disk, the item after a watchdog hang still gets a live client, and a clean run plus a `ModelClientError` digest mismatch keep their current exit and message.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates: the family below fails when its fix is reverted; neighbours stay on the old contract. Both SymPy modes (`uv run --frozen` with sympy, then uninstall sympy and `uv run --no-sync`). No network, no Ollama, `BRAIN_VAULT_DIR` is a temp dir. No scorer, gate, frozen-id, pinned-env, sealed-data, allowlist, QUEUE, harness-pin, or pin-tag edit.
- Measure: `uv run --frozen --no-dev python -m unittest scripts.reason_bench_tests.LiveCrashHardeningTests -v`, then the same class with SymPy uninstalled.
- Sample-size note: generated fakes, not the 160-item suite. They prove this control flow. They do not prove why Q-022 died. n does not bound a bench error rate.
- Comparability: reason_bench results before and after this harness change are not comparable without a re-baseline. Fingerprint CI is expected to fail closed until a separate, Risk-Gate-cleared pin move (out of scope here).

## 3. Smallest change that tests it
`scripts/reason_bench.py` (write run files, then digest check; reopen after hang), `scripts/reason_bench_models.py` (`reopen`), and a new class in `scripts/reason_bench_tests.py`. Aim under ~300 changed lines. No keyword lists and no item-specific rules. No `.github/harness-pin` write.

## 4. How it could fool us
A test that raises in the test body and never calls `main`. A hang test that never exercises `close`/`reopen`. A mismatch neighbour that only checks exit 2 and would still pass if the message became the new token.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
