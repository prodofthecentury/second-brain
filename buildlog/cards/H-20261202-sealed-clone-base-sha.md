# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261202-sealed-clone-base-sha
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search sealed clone` (no hits), `search base_ref` (no hits), `search fingerprint` (only L-0011, a different claim: the harness PR at 2157660 was not green). Dead-ends checked: DE-04 (this card ships a family test with a must-not-fire neighbour), DE-05 (not reopened; this is not an isolation scheme). `buildlog.py check` before the card: 25 entries, 0 problems. PLAN.md step in force: Step 4 harness isolation. This card does not change its exit gates.

## 1. Hypothesis (one sentence)
If `gate_main` resolves `base_ref` with `git rev-parse --verify <base_ref>^{commit}` in the workspace before `_sealed_clone`, and every later sealed-clone read uses that sha, then a detached-HEAD checkout whose base exists only as `refs/remotes/origin/<base>` and which has no engine-surface change gets past `engine_blob_sha` instead of fatal 128, a changed-engine diff still goes to `_absolute_zero`, and an unresolvable base raises `BenchError`.

## 2. Gates (fixed now, copied from PLAN.md or the Overseer; cannot be changed after code starts)
- Hard gates (any failure = FAILED): the new detached-HEAD test fails on the test-only commit and passes after the fix; the changed-engine neighbour still calls `_absolute_zero`; an unresolvable base raises `BenchError`; existing `reason_bench_tests` and `reason_engine_tests` pass with SymPy installed and with SymPy uninstalled (the CI toggle: `uv pip uninstall sympy`, same as the reason-hard-gate job). No change to gates, thresholds, the scorer, frozen ids, `ci.yml`, `PINNED_HARNESS_SHA`, the pinned env, or sealed data.
- Expected, and not a failed gate of this card: the hard-failure-fingerprint job fails with `rewrote` under the current pin `ea4f26282c9dd0e40b65655d0962f7f38fba9648` (ea4f2628), because this PR edits `scripts/reason_bench.py` and the pin compares that file byte for byte. That failure is the pin doing its job.
- Measure: `python -m unittest scripts.reason_bench_tests.SealedCloneBaseRefTests scripts.reason_bench_tests scripts.reason_engine_tests` in both SymPy states. Commit this card BEFORE the code.
- Sample-size note: one constructed git fixture (n=1) plus the existing unit suites. It does not estimate a rate.

## 3. Smallest change that tests it
Files: this card, `scripts/reason_bench.py`, `scripts/reason_bench_tests.py`, and one ledger entry. Aim under 300 changed lines. Fix (b) only: resolve the base to a full sha before the sealed clone. No keyword lists and no corpus strings.
Family test: detached HEAD, base only as a remote-tracking ref, no engine-surface change, gate path through `_sealed_clone`. Must-not-fire neighbour: a changed `scripts/reason_engine.py` still calls `_absolute_zero`. Fail-closed neighbour: a ref that does not resolve raises `BenchError`.

## 4. How it could fool us
A test that never clones, or that leaves a local branch so `git clone` copies `refs/heads/*`, would miss the bug. A fix that treats every diff as an engine change would skip the broken read and still look green unless the neighbour asserts `_absolute_zero`. Updating the harness pin would hide the expected `rewrote` failure.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
