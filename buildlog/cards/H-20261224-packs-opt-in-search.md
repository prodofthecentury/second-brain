# Hypothesis card: opt-in `buildlog.py search --packs` over committed knowledge-packs chunks

- Card id: H-20261224-packs-opt-in-search
- Author bot: Cursor cloud agent (Claude Opus 4.7), on behalf of the user
- Area: packs
- Prior attempts checked: `python buildlog/tools/buildlog.py search packs search` (no prior entry adds a `--packs` opt-in to `buildlog.py search`). Dead-ends checked: none specific to `buildlog.py search`.

## 1. Hypothesis (one sentence)
If `buildlog.py search` learns an opt-in `--packs` flag that scans committed `knowledge-packs/**/*.{md,json}` chunks and labels every hit as `[PACK REFERENCE — NOT A LEDGER VERDICT]` (preserving `claim_status:` from YAML frontmatter when present), then developers can discover the 42 pack chunks during work without the output ever being mistaken for a `verified`/`supported`/`likely` ledger verdict, and the default `search` output (no `--packs`) stays 100% byte-identical to the behaviour before this card.

## 2. Gates (fixed now)
- Hard: `python buildlog/tools/buildlog.py check` still prints "106 entries, 0 problems".
- Hard: new unit test suite `scripts/buildlog_packs_search_tests.py` passes deterministically against a fake-world env (`BRAIN_VAULT_DIR` → a nonexistent temp subpath, `PYTHONDONTWRITEBYTECODE=1`, no hardcoded `/tmp`). Suites assert (a) default `search WORD` output is unchanged (every printed line references a ledger id and never contains the pack label), (b) `search --packs WORD` adds `[PACK REFERENCE — NOT A LEDGER VERDICT]` lines for every matching committed pack chunk, (c) when a pack chunk has `claim_status:` in its YAML frontmatter, the printed label preserves that value, and (d) no printed pack line uses the verdict tokens `WORKED`, `FAILED`, or `INCONCLUSIVE`.
- Hard: counted lines (additions + deletions in `git diff --numstat` excluding `buildlog/cards/` and ledger paths) strictly ≤ 250.
- Measure: `python3 buildlog/tools/buildlog.py check`, `python3 -m unittest scripts.buildlog_packs_search_tests -v`, `uv run python scripts/test_all.py` (or `python3 scripts/test_all.py` if `uv` is unavailable in this environment).
- Sample-size note: ~42 pack chunks on disk; 0 pack hits mislabelled on a single run only shows the mislabel rate is below about 3/42 ≈ 7% at 95%. The unit tests assert label presence structurally, not statistically.

## 3. Smallest change that tests it
- `buildlog/tools/buildlog.py`: add `PACKS` constant, `_pack_claim_status()` frontmatter reader, `search_packs()` walker, and a tiny CLI branch that splits `--packs` off `argv`. Keep the existing `search()` function byte-identical.
- `scripts/buildlog_packs_search_tests.py`: new file; stdlib-only; subprocesses `buildlog.py` from a fake-world env; parametrised deterministic assertions over ledger-only vs pack-only vs shared terms. No keyword lists, no corpus strings pasted into the engine.

## 4. How it could fool us
- A query word that happens to equal the literal `--packs` would silently be treated as the flag. Accepted tradeoff: the task explicitly introduces `--packs` as a new flag; the chance of a real search query containing exactly `--packs` is negligible.
- A test that relies only on the laptop vault would read the owner's real data. The new tests run with `BRAIN_VAULT_DIR` pointed at a nonexistent temp path (fake world only) and never touch the real vault.
- Over-fitting to the two specific terms used in the tests. Mitigation: assertions are structural (presence of the `[PACK REFERENCE — NOT A LEDGER VERDICT]` label, absence of ledger verdict tokens), not keyword-matched.

## 5. Kill condition
After two fix rounds that still fail a gate, stop, log FAILED, and open a new card with a different design (for example, a standalone `tools/packs_search.py` CLI that doesn't modify `buildlog.py` at all).
