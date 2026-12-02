# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261202-fingerprint-base-object
- Author bot: Builder
- Area: harness
- Prior attempts checked: `python buildlog/tools/buildlog.py search fingerprint` and `search engine_blob` (L-0048, L-0049, L-0051, L-0055). Dead-ends checked: DE-19. DE-19 stays closed: the pin already contains 665229f, which resolves the base name to a sha. This bug is the next step. The sha is not an ancestor of a stale pull-request merge, so the sealed clone never receives the object. Not a retry of reading the base through `origin/<base>`.

## 0. Root cause (measured before any code)

`engine_blob_sha` runs `git rev-parse <base>:scripts/reason_engine.py` with cwd = the sealed clone (`_GATE_CLONE`), not the Actions checkout. `open_gate_seal` builds that clone with `git clone --no-local --no-hardlinks`. That clone copies `refs/heads` and tags, not `refs/remotes`. CI's checkout is detached at `refs/remotes/pull/N/merge` (fetch-depth 0). After #39, `origin/master` is `942325c91164d90f0f5602d1f9ebdfa48af027d8`, which is not a parent of those merge commits (they still merge into `dc06eb06` or `236daad9`). No tag contains `942325c9`. The object is in the checkout and absent from the clone. The clone's work tree still has `scripts/reason_engine.py`, so git prints `exists on disk, but not in` instead of `invalid object name`.

CI logs, all four jobs, same line, pin `665229f720c7b09df0e25ff3a634fe3fd3411a50`:

- #37 job 143610286269, #33 job 143609351451, #38 job 143610855874, #40 job 143610462401
- `fatal: path 'scripts/reason_engine.py' exists on disk, but not in '942325c91164d90f0f5602d1f9ebdfa48af027d8'`
- `BenchError: cannot hash scripts/reason_engine.py at 942325c9` from `engine_blob_sha` (`scripts/reason_bench.py:3988`) called from `_gate_main` (`:3607`)

Local repro (git 2.43.0), checkout of this repo, detached at `dc06eb06`, local `master` deleted, `origin/master` left at `942325c9`:

- In the checkout: `git rev-parse 942325c9:scripts/reason_engine.py` -> `6ac15d6a00449d291827d03247591e423906a22d`
- `git clone --no-local --no-hardlinks` of that checkout: `git cat-file -t 942325c9` -> `could not get object info`
- In the clone, with the file on disk: `fatal: path 'scripts/reason_engine.py' exists on disk, but not in '942325c91164d90f0f5602d1f9ebdfa48af027d8'`
- `open_gate_seal` + `engine_blob_sha` raises `BenchError: cannot hash scripts/reason_engine.py at 942325c9`
- After `git update-ref refs/heads/ci-fingerprint-base 942325c9` and a new seal: `engine_blob_sha` returns `6ac15d6a00449d291827d03247591e423906a22d`

#39 did not hit this. Pull-request run 46914680359 job 143600321177 got past the hash and printed `baseline fingerprint missing at 236daad9:...fingerprint.json` (exit 2). `236daad9` was an ancestor of that merge, so the clone had the object. The push run on master (job 143607624467) exited first with `fingerprint check requires a pull request base ref` because `github.base_ref` is empty. That push path is out of scope for this PR.

## 1. Hypothesis (one sentence)
If the fingerprint job publishes the resolved base as `refs/heads/ci-fingerprint-base` before the pinned checker clones the workspace, then `engine_blob_sha` in that sealed clone returns the base blob `6ac15d6a00449d291827d03247591e423906a22d`, a missing baseline still exits 2, a tampered fingerprint still fails, and a base commit that really has no `scripts/reason_engine.py` still raises `BenchError`.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED): the new family test fails before the `ci.yml` ref line and passes after; missing baseline exits 2; tampered fingerprint exits 1; missing engine path still raises `BenchError`; an ancestor base still hashes with no extra ref. `scripts/reason_bench.py` blob stays `281b6f5bddba5df60fddb2489722bba590b5c762`. `fingerprint.json` sha256 stays `6f5b94177677e662530b59534494290799d2917a15bb92aab48f1ea8dd2205a8`. No change to gate logic, exit codes, thresholds, required checks, MANIFEST, uv.lock, or the baseline file.
- Measure: `uv run --frozen python -m unittest scripts.reason_bench_tests.FingerprintCheckoutTests -v`, then the same class with SymPy uninstalled (`uv pip uninstall --python .venv/bin/python sympy` and `uv run --no-sync`), then `uv run --frozen python scripts/test_all.py --fail-fast --exclude desktop_ui_tests vscode_extension_tests wheel_packaging_tests`. Re-run the sealed-clone repro on the final sha.
- Sample-size note: these are generated git fixtures, not the 160-item suite. They prove this ref layout, not an error rate on the bench.

## 3. Smallest change that tests it
`.github/workflows/ci.yml` only, in the fingerprint job: one `git update-ref` after `base=origin/<base>`. `scripts/reason_bench.py` stays untouched. Tests go in `scripts/reason_bench_tests.py` (`FingerprintCheckoutTests`), a generated family with the neighbours above. Under 300 changed lines. `ci.yml` and `reason_bench_tests.py` are in the pin closure, so `PINNED_HARNESS_SHA` must move to this PR's head. No tag is pushed. The checker code stays the 665229f blob, so the fingerprint body should not change.

## 4. How it could fool us
A test that only greps `ci.yml` without cloning. A local branch that is not copied by `git clone --no-local`. Publishing a ref that points at HEAD instead of the base, which would hash the wrong blob and change `engine_sha`.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. No ledger entry in this PR.
