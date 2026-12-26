# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261226-safe-recall-at-5-harness
- Author bot: Specialist 10 (Safe Recall@5 Harness Engineer), Cursor cloud agent
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` at master 4fcd3612: 108 entries, 0 problems. Search `safe recall`, `recall@5`, `evaluate_retrieval`, `live vault`, `vault copy`. Hits: L-0031/L-0032 (Q-003 OPEN would run `evaluate_retrieval.py` on the default live vault), L-0034/L-0040 (live-vault compare must realpath both sides), L-0072/L-0073 (DE-20: pick one gate before code), L-0075 (generated vault-copy family). Dead-ends: DE-04, DE-14, DE-17, DE-18, DE-20, DE-21, DE-22, DE-23. No open PR on master already adds this harness. The named card path was absent on master 4fcd36122bd21ea0945cb3d940243adec37293dd; this file is that card, committed before code. PLAN.md Step 6 owner-set recall@5 is not this card's gate and is not loosened.

## 1. Hypothesis (one sentence)
If we add an isolated stdlib Recall@5 harness that evaluates only synthetic or copied vaults under the process temp root, refuses any live-vault path after realpath on both sides, never runs `scripts/evaluate_retrieval.py` (DE-17), and scores a fixed-seed fixture, then two runs with the same seed print identical Recall@5 JSON, fail-closed guard tests refuse live-vault access on fake temp vaults, and a sibling temp copy is allowed.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  - DE-18 chosen up front: both the eval vault and each live candidate are resolved with `os.path.realpath` (symlinks and junctions) before compare. Zero filesystem touch of a live vault is **not** a gate (DE-20).
  - No-argument run, `--vault` equal to / inside / containing a live candidate, and a vault reached through a symlinked ancestor of a fake live vault, all exit non-zero and write nothing into that fake live vault.
  - `--vault` outside the process temp root is refused. A sibling temp copy that is not live is allowed.
  - The harness source has no import, runpy, or subprocess of `evaluate_retrieval`. Tests never execute that script.
  - Same `--seed` (default 20261226) yields byte-identical JSON on two synthetic runs, including `recall_at_5` and `dataset_sha256`.
  - Tests use fake temp vaults and a fake HOME / LOCALAPPDATA / XDG_STATE_HOME / BRAIN_VAULT_DIR only. Direct `python3 scripts/safe_recall_at_5_tests.py` prints a non-zero `Ran N tests` and exits 0. Symlink creation must succeed on Linux; skip only where the OS refuses it.
  - Counted lines `git diff --numstat origin/master...HEAD` excluding `buildlog/cards/` stay <= 300. No gates, frozen ids, reasoning harness, scorer, pinned env, sealed data, QUEUE, or allowlist edits.
- Measure: `python3 scripts/safe_recall_at_5_tests.py` then `python3 scripts/safe_recall_at_5.py --synthetic --seed 20261226` twice and compare. Dataset hash: sha256 of the generated fixture listing, printed by the harness. Also `python3 buildlog/tools/buildlog.py check`.
- Sample-size note: constructed family cases prove those cases only. Synthetic n is the fixture query count, not an owner held-out rate (H5). Owner-set recall@5 stays NOT MEASURED (needs a vault copy on the laptop).

## 3. Smallest change that tests it
New `scripts/safe_recall_at_5.py` and `scripts/safe_recall_at_5_tests.py`; one `scripts/test_all.py` suite row so CI runs the tests (DE-23); one ledger entry via `buildlog.py add`. Generated path-relation family with must-not-fire sibling. No keyword lists. Aim under 300 counted lines.

## 4. How it could fool us
- Resolving only the eval path (DE-18 hole). Tests store the fake live path unresolved and also via a symlink.
- A no-arg path that falls through to `resolve_active_brain_dir()`.
- Importing or shelling out to `evaluate_retrieval.py`.
- Non-determinism from unsorted directory walks or an unfixed seed.
- Touching the owner's real vault; tests must never use it.
- Counting a synthetic Recall@5 of 1.0 as owner-set retrieval quality.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
