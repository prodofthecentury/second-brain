# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261226-ci-timeout-and-docs-fastpath-v8
- Author bot: Specialist 2 (CI Fast-Path Engineer)
- Area: harness
- Base: master 4fcd36122bd21ea0945cb3d940243adec37293dd. Branch cursor/ci-timeout-docs-fastpath-9582. This card is committed alone, before any code.
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` → 108 entries, 0 problems. Search `ci timeout`: no CI-timeout attempt. Search `docs only`: L-0044, L-0078 (docs-only PRs still ran full CI). Search `workflow`: ledger/process hits only. Dead ends: DE-04, DE-21, DE-22, DE-23, DE-24. Patterns: PP-04, PP-06, PP-10. v1–v7 of this card are not on master. PLAN.md Step 0 asks for CI; no gate is invented or loosened.

## 1. Hypothesis (one sentence)
If `.github/workflows/ci.yml` gets explicit job and step `timeout-minutes`, and a fail-closed classifier skips the multi-hour matrix only when every changed path (including both sides of a rename or copy) is a docs/buildlog `.md`/`.txt`/`.jsonl` file other than `buildlog/loop-allowlist.txt`, then docs/ledger-only pull requests skip that matrix, any code/workflow/config/test change still runs the full matrix, classifier or git errors run the full matrix, and a hung job dies at its timeout instead of the 6-hour default.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  1. Every job in `ci.yml` has `timeout-minutes`. Every `run:` step has `timeout-minutes`. `build-and-test` job timeout is 360 (Windows matrix observed ~3.4–4.1 h on 26 Dec 2026; GitHub max 360).
  2. Workflow-level `on.pull_request.paths` / `paths-ignore` is absent (required check names stay present). Existing job ids stay.
  3. Fast path only on `pull_request` when the classifier returns fast. Push and `workflow_dispatch` always full. Empty diff, git failure, parse failure, `..`, absolute, `\`, `:`, unknown suffix, `.py`, `.yml`, `.github/`, `scripts/`, tests, config, and `buildlog/loop-allowlist.txt` → full matrix.
  4. Rename/copy: both old and new paths must be fast-path eligible, else full.
  5. Docs/ledger-only still runs `python3 buildlog/tools/buildlog.py check`. Heavy steps are skipped only when classify succeeded and `full_matrix == 'false'`. Classify failure → full matrix (`!= 'false'`).
  6. Unit tests cover fail-closed edges, renamed files, generated family + must-not-fire neighbours, and mutation checks (always-fast, ignore-rename-old, treat-`.py`-as-docs, drop-allowlist-exception). 0 mutants survive. Tests use fake temp dirs only, `Path.resolve()`, no `:` in filenames.
  7. New suite wired into `scripts/test_all.py` and the `system_safety_tests` suite pin. `python3 -m unittest scripts.ci_change_class_tests` and `python3 buildlog/tools/buildlog.py check` exit 0.
  8. Counted lines `git diff --numstat origin/master...HEAD` excluding `buildlog/cards/` ≤ 300. No gates, frozen ids, harness, scorer, pin, sealed data, QUEUE, or allowlist edits.
- Measure: exact commands on the final sha. Sample-size: unit n is the listed cases, not a CI wall-clock proof. Docs-only CI duration after merge is NOT MEASURED until a later docs PR.
- Forecast (not a gate): docs-only PR CI wall-clock drops from multi-hour Windows matrix to classify + ledger check.

## 3. Smallest change that tests it
Files: this card; `scripts/ci_change_class.py`; `scripts/ci_change_class_tests.py`; `.github/workflows/ci.yml`; `scripts/test_all.py`; `scripts/system_safety_tests.py` pin +1. Classifier is stdlib. No keyword lists. Generated family: random docs paths fire fast; neighbour `.py`/`.yml`/`scripts/` paths fire full.

## 4. How it could fool us
Workflow `paths:` skip would hide required checks. Trusting only the new name of a rename would skip CI after `scripts/x.py` → `docs/x.md`. Treating `loop-allowlist.txt` as docs would skip CI on an allowlist widen. An always-fast mutant would skip every PR. Same-PR `ci.yml` edits can disable the classifier (L5-style limit; this PR itself changes `ci.yml`, so this PR runs the full matrix).

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
