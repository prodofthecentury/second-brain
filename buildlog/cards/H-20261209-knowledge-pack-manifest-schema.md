# Hypothesis card (one page max; written BEFORE any code)

- Card id: H-20261209-knowledge-pack-manifest-schema
- Author bot: Cursor cloud agent (knowledge-packs pilot helper; parallel to open draft PRs #58/#59)
- Area: packs (PLAN Step 9; additive preflight only — does not replace or rewrite #58/#59)
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search pack|knowledge|importer|schema|sources.json|quarantine` → pack hits are L-0012/L-0034/L-0039 (unrelated); no knowledge-pack schema entry on master. Dead-ends checked: DE-01 (no keyword blocklists), DE-03, DE-04 (needs family tests), DE-14. Open PRs inspected: #58 (manifest, CI green, draft), #59 (importer; CI red on `expected_suites` missing `knowledge_pack_importer_tests`; ledger id L-0054 collides with master's sandbox L-0054; merge-tree dirty vs master). This card does **not** edit those branches.

## 1. Hypothesis (one sentence)
If we add a stdlib, fail-closed offline validator for `knowledge-packs/sources.json` schema (`scripts/knowledge_pack_manifest.py`) with generated family tests (valid + must-not-pass neighbours) and register the suite in **both** `test_all.SUITES` and `system_safety_tests.expected_suites`, then invalid manifests are refused before any download, and the dual-registration contract that currently fails CI on #59 is held on master for this new suite.

## 2. Gates (fixed now; ingestion G1–G6 and PLAN Step 9 exit gates stay with #58/#59)
- G-A: `validate_manifest` returns no errors for a minimal valid fixture and for every generated valid neighbour; returns ≥1 error for every generated invalid neighbour (missing required fields, bad sha256, non-positive size, bad pack name, wrong `review_status`/`trust`, unknown format, missing licence path).
- G-B: 0 network calls (stdlib only; no urllib/HF in the validator or tests).
- G-C: if `knowledge-packs/sources.json` is absent (master today), live-file check is skipped; if present, it must validate with 0 errors (compatible with #58 shape).
- G-D: `test_all` suite id `knowledge_pack_manifest_tests` is listed in `system_safety_tests` `expected_suites` (the dual-update #59 missed).
- Measure: `python3 -m unittest scripts.knowledge_pack_manifest_tests` and `python3 scripts/test_all.py --only knowledge_pack_manifest_tests,system_safety_tests` (or the orchestrator contract test alone if full system_safety is too heavy locally).
- NOT MEASURED: #58/#59 merge, dry-run import counts, retrieval recall, laptop latency. Those stay on the pilot PRs / Step 9.

## 3. Smallest change that tests it
`scripts/knowledge_pack_manifest.py` (validate only), `scripts/knowledge_pack_manifest_tests.py` (family tests), one `test_all.py` suite row, one `expected_suites` string, hypothesis card, ledger entry. No dataset text, no keyword topic lists, no edits to `packs/pilot-*`.

## 4. How it could fool us
Schema green while a future importer ignores the pins; validating only fixtures while a bad real `sources.json` never lands in CI (G-C covers presence); declaring WORKED without a second bot re-run (H2 → UNVERIFIED).

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
