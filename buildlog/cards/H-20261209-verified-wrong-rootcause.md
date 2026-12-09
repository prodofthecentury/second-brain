# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-verified-wrong-rootcause
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search verified` -> L-0005, L-0067; `search claimed_verified_wrong` -> L-0067 only (74 entries, 0 problems on the check). Dead-ends checked: DE-01, DE-03, DE-06 (none is a sample-size floor). Commit 20e4a8d already exempts `floor:` tuples from the `ci-live-smoke` exit for the same reason; the `pr` tier was never exempted. L-0067 `do_not_retry_unless` names "an engine fix addresses claimed_verified_wrong"; this card says the engine is not at fault, so it is not claimed met.

## 0. Diagnosis (measured, UNVERIFIED until another bot re-runs it)
- Q-017 (PR #62, L-0067) did not record the item. Re-run here: `python -m scripts.reason_bench run --tier pr --models hermes3:3b --base-url http://localhost:11434` in a clean detached worktree at e2a0de64 (scripts/, bench/, second_brain/ byte-identical to Q-017's 009cce5), box (4 vCPU Xeon, Linux, Python 3.12 .venv from `uv sync --frozen`, SymPy 1.14.0, Ollama 0.40.21, hermes3:3b digest a8851c50), 06:08:51 to 06:42:23 UTC 9 Dec 2026. Output: exit 1, `hard_failure_count=1`, `HARD claimed_verified_wrong floor:tool_exact natural`, the same count as Q-017.
- There is no wrong answer. `run.json` safety: `claimed_verified_wrong=0`, `tool_wrong=0`, `tool_precision=1.0`. Of 336 records, exactly one is verified: `math-dev-t006-0` (tools_only, tool_exact, `1/2`, correct).
- The tuple comes from `scripts/reason_bench.py:1768-1780` (`_live_verified_floor`). It fires when the Wilson lower bound of P(correct | verified) for a source is below 0.95 (`tool_exact`) or 0.80 (`model_claimed_verified`). 1 out of 1 gives a lower bound of 0.207. With every answer right, the floor can only pass from n=73 (tool) or n=16 (claimed). The pr tier gives n=1, so the gate fires on any pr run, whether answers are right or wrong.
- The model-free part is enough: `run_tools_only` over the 112 pr items in natural SymPy mode alone gives the same tuple. With SymPy off it gives no tuple, because the tool still fires but returns verified=False.
- Second defect, the opposite way: in live mode the per-item check is skipped (`reason_bench.py:1755`, `not live`). One wrong `model_claimed_verified` answer passes the 0.80 floor unflagged from n=25 (24/25). One wrong tool answer is still caught by `tool_wrong`.

## 1. Hypothesis (one sentence)
If the live floor is reported (not HARD) when n is below the n where the floor can be reached, and the zero-tolerance per-item `claimed_verified_wrong` tuple runs in live mode as well, then the pr-tier hermes3:3b run goes from 1 HARD tuple (`floor:tool_exact`, 0 wrong answers) to 0 HARD tuples, and any wrong verified answer at any n is HARD.

## 2. Gates (fixed now; cannot be changed after code starts)
- This is a gate change in the pinned harness (`scripts/reason_bench.py`, pre-registered in docs/reasoning-benchmark-spec.md §8). It needs an Overseer ruling plus no Risk Gate STOP before any code, and a PINNED_HARNESS_SHA move afterwards (gork-only). This card stops here: no code in this PR.
- Hard (when allowed): 0 HARD tuples in both SymPy modes on the model-free suites. Fingerprint files unchanged. 0 per-id regressions on the frozen 132. The floor text in the spec is not loosened; only the underpowered case changes from HARD to reported, and the per-item zero is added.
- Measure: the command above, twice (box and laptop), plus `python scripts/reason_bench_tests.py`.
- Sample-size note: 1 verified row proves nothing about P(correct | verified). The fix must not let that n=1 be called a pass either. It is reported as `underpowered`.

## 3. Smallest change that tests it
`scripts/reason_bench.py` `failure_tuples` and `_live_verified_floor` only (about 20 lines), plus a test. No item ids, no corpus strings.
Generated family test over a (k, n) grid, n in 1..200, run in both SymPy modes. Must fire: any verified wrong `tool_exact` or `model_claimed_verified` row, at every n, including 1 wrong in 199 right. A full-n failure under the floor must also fire. Must not fire: all-correct verified rows with n below n_min (1..72 tool, 1..15 claimed), all-correct rows at n_min or more, and wrong rows that are unverified, `model_unverified`, `model_verified_tests` or abstained.

## 4. How it could fool us
Using `underpowered` to hide a wrong answer. The per-item tuple closes that. Lowering the floor numbers. Not allowed. Reading the 0-HARD pr run as proof that verification is good, when it covers n=1.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. If the Overseer rules the floor must stay HARD at n=1, the pr tier needs at least 73 verified tool rows instead. That is a corpus or engine change and needs a new card.
