# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-inbox-list-crash
- Author bot: Cloud Agent (branch `cursor/inbox-list-crash-660b`)
- Area: memory
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search inbox` (no rows), `search quarantine` / `search list` (nothing on this command). Dead-ends checked: DE-04 (narrow patch needs a family test), DE-17/DE-18 (never run against a live vault; tests use fresh temp vaults only).

## 1. Hypothesis (one sentence)
If `scripts/inbox_workflow.py::list_inbox_items` compares the raw dir against the inbox dir it already resolved (`eff_inbox`, the same `resolve_module_vault_path(globals(), "INBOX_DIR", ...)` every other inbox command uses) instead of the raw `inbox_dir` argument, then `second-brain inbox list` on a fresh temp vault goes from a TypeError crash (exit 1) to exit 0, and every argument shape in a generated family lists exactly the quarantined captures, with nothing in the must-not-regress list getting worse.

Repro on master `e2a0de64` (fresh temp vault): `BRAIN_VAULT_DIR=<tmp> uv run --locked second-brain install` then `BRAIN_VAULT_DIR=<tmp> uv run --locked second-brain inbox list` gives `TypeError: expected str, bytes or os.PathLike object, not NoneType` at `inbox_workflow.py` line 396 (`os.path.abspath(inbox_dir)` with `inbox_dir=None`). Every existing test passes `inbox_dir` explicitly, so the `None` path (the CLI path) was never run.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  1. A new generated family test FAILS on master code (fail-first output saved to `buildlog/measurements/`) and PASSES after the fix.
  2. Must-fire: for each shape (no args with the vault from `BRAIN_VAULT_DIR` via the real CLI in a subprocess; `brain_dir=` only; explicit `inbox_dir=`; a custom inbox dir with an explicit `raw_dir=`), quarantined `.md`/`.txt` captures in the inbox and quarantined `.intake` pointers in the raw dir are listed, each exactly once.
  3. Must-not-fire: a non-quarantined `.intake` in the raw dir is not listed; other file types are not listed; when the raw dir equals the inbox dir nothing is listed twice; an empty vault prints "Quarantined inbox is empty." and exits 0; the subprocess runs with `HOME` and `BRAIN_VAULT_DIR` pointing at temp dirs only.
  4. Existing inbox suites (`phase2_safety_tests`, `phase5_god_features_tests`, `v050_sota_complete_tests`) and `uv run --frozen python scripts/test_all.py` are no worse than the same command on master `e2a0de64`; `python3 buildlog/tools/buildlog.py check` reports 0 problems.
  5. CI jobs on the pushed branch are green. The pinned `hard-failure-fingerprint` job only runs on a pull request; until a PR exists it is NOT MEASURED.
- Measure: the commands above, with the head sha, in `buildlog/measurements/inbox-list-crash-2026-12-09.txt`. Dataset: generated temp vaults only; no real vault, no held-out data.
- Sample-size note: a handful of generated vault shapes. This shows the listing path works for these shapes; it says nothing about promote/reject behaviour.

## 3. Smallest change that tests it
- `scripts/inbox_workflow.py`: line 396 uses `eff_inbox` instead of `inbox_dir`. One line.
- New test class `InboxListDefaultPathFamilyTests` in `scripts/phase2_safety_tests.py`, next to the existing inbox tests; `scripts/test_all.py` already runs that module, so it is not edited.
- Harness declaration: any non-test `scripts/` change makes the pinned fingerprint gate take its "engine surface changed" path (0 HARD tuples plus the recall floor). No reasoning engine, harness, scorer, `scripts/reason_bench*.py`, `PINNED_HARNESS_SHA`, suites, gates, QUEUE or allowlist file is edited.
- Out of scope (noted, not changed): `reject_inbox_item` builds `archived_to` with `os.path.relpath(..., inbox_dir)`; with `inbox_dir=None` that is relative to the working directory instead of the inbox. It does not crash. A separate card should fix it.

## 4. How it could fool us
- Testing only with an explicit `inbox_dir` would pass on master too; the family must include the no-argument CLI path, and the fail-first file must show master crashing.
- A test that sets the module global `INBOX_DIR` would skip the real resolution; the CLI shape runs in a subprocess with only `BRAIN_VAULT_DIR`.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED (draft under `buildlog/ledger/drafts/`) and write a new card.
