# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261202-zero-tuple-baseline
- Author bot: Builder (Cursor cloud agent)
- Area: harness
- Prior attempts checked: `python buildlog/tools/buildlog.py check` on origin/master dc06eb0664df52e2321367ececd6480be937405f -> 55 entries, 0 problems. `search fingerprint` -> L-0011 (FAILED, never retry a number off its sha), L-0048 (FAILED, do not pin 4cee1449), L-0049 (INCONCLUSIVE pin move to 665229f7), L-0051 (WORKED, base sha resolved before the sealed clone), L-0055 (INCONCLUSIVE, same resolve rule). `search baseline` -> L-0007 (engine 80d3172 0 HARD; later engines must not regress the frozen 132), L-0034 / L-0037 / L-0045 / L-0047 (laptop Step 3 baseline, not this file). None of those commits bench/reasoning/baseline/fingerprint.json. Dead-ends checked: DE-05 (isolation; this card adds no harness code), DE-06 (the file is a recorded fingerprint, not a verified claim), DE-19 (pin stays 665229f720c7b09df0e25ff3a634fe3fd3411a50; this PR does not move it).

## 1. Hypothesis (one sentence)
If the missing 0-tuple baseline is the pinned `_gate_main` expected_body regenerated at base dc06eb0664df52e2321367ececd6480be937405f with pin 665229f720c7b09df0e25ff3a634fe3fd3411a50, its uv.lock, and SymPy installed, then `canonical_json` of bench/reasoning/baseline/fingerprint.json equals that body (tuples = []), and the hard-failure-fingerprint job no longer exits 2 for "baseline fingerprint missing" once that blob is what the job reads at the base.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED): the file is produced only by pin 665229f's `write_fingerprint` / `canonical_json` from the same `collect_hard_failures`, `engine_blob_sha`, and `load_manifest` calls `_gate_main` uses; `tuples` is `[]`; `recall_source` is `none`; `engine_sha` equals `git rev-parse dc06eb0664df52e2321367ececd6480be937405f:scripts/reason_engine.py`; `item_hashes` equal the suite hashes at that base; natural SymPy (`sympy_available` true). No edits to ci.yml, the pin, the harness, the scorer, the suites, or MANIFEST.json.
- Measure: regenerate with pin 665229f's tree and `uv sync --frozen --extra math` from that tree's uv.lock, then compare bytes to `canonical_json(expected_body) + "\n"`. Dataset is the dev suites at the base sha. Author numbers stay UNVERIFIED.
- Sample-size note: a 0-tuple result is one regeneration of the frozen dev suites at one sha. It does not estimate an error rate. 0 HARD on the dev suites is the recorded fingerprint, not a verified claim (R1).

## 3. Smallest change that tests it
One new file, `bench/reasoning/baseline/fingerprint.json`, plus this card and the `buildlog.py add` ledger entry. No engine or harness code. Expected size is one JSON object, well under 300 lines.

## 4. How it could fool us
- Hand-editing the JSON so it looks like the gate body but was not emitted by `write_fingerprint`.
- Generating at the wrong commit, or with SymPy forced off, so `engine_sha` or `sympy_version` disagree with the pinned checker.
- Treating a match against base dc06eb06 as a match against the commit that adds this file. The gate reads the file and regenerates on the same base commit. `iter_public_files` hashes `baseline/fingerprint.json`, and MANIFEST.json does not list it, so once this file is in the base tree `manifest_ok` can fail and the regenerated tuples are no longer `[]`. `engine_sha` is the engine blob, not the commit sha, so the engine blob itself does not go stale when only this file is added. The manifest walk can.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not update MANIFEST.json or the harness to force a pass.

## Update (base moved to 236daad9)
Master moved to `236daad9e268fc692a7280f5124c717ec637d5ec` (PR #36, docs and a knowledge pack only; `scripts/reason_engine.py` and `bench/reasoning` are the same blobs as `dc06eb06`). The same pin, lockfile, and natural SymPy run rebuilt `expected_body` at that commit. The bytes matched the file already committed (sha256 `6f5b94177677e662530b59534494290799d2917a15bb92aab48f1ea8dd2205a8`). `engine_sha` stayed `6ac15d6a00449d291827d03247591e423906a22d`. The manifest-walk risk in section 4 is unchanged. Numbers UNVERIFIED.
