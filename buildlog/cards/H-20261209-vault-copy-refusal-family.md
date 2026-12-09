# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-vault-copy-refusal-family
- Author bot: Cursor cloud agent (parallel helper; tests only)
- Area: laptop
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search smoke` / `vault-copy` / `guard` / `family test` / `must-not-fire` / `refusal`. Hits: L-0034/L-0039/L-0040/L-0045 (live-vault resolve + measure_laptop guards), L-0053/L-0057/L-0062 (smoke on vault copy), closed PR #66 (FAILED after 2 fix rounds; do not revive that guard here), open PR #48 (Q-018 distiller temp vault; different surface). Dead-ends: DE-04 (this card is the family test), DE-17, DE-18. No open PR already covers a generated vault-copy refusal family on master.

## 1. Hypothesis (one sentence)
If we add a generated family of temp-fixture vault-copy path cases that covers every structural refuse relation (equal / inside / contains / unmarked / in-repo / ancestor) plus must-not-fire neighbours (marked sibling, marked prefix-neighbour that shares a path-name prefix but is not containment, marked unrelated temp), and run that family in both SymPy-available and SymPy-blocked modes, then every must-fire case exits via `refuse_vault_relations` / `resolve_vault_copy` and every must-not-fire neighbour is allowed, with zero item-specific keyword lists and no live vault.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  - Family is generated from path-relation geometry and random name tokens, not from refusal-message keyword lists or corpus strings.
  - Must-fire classes all raise `SystemExit` under `refuse_vault_relations` or `resolve_vault_copy`.
  - Must-not-fire neighbours all succeed under `resolve_vault_copy` (marked sibling, marked prefix-neighbour, marked unrelated temp).
  - Same family outcomes in SymPy-available and SymPy-blocked modes (string-equal summary).
  - Temp fixtures only; no live vault, no QUEUE / allowlist / gates / harness / `tools/measure_laptop.py` edits.
- Measure: `python3 -m pytest scripts/measure_laptop_guard_tests.py -k VaultCopyRefusalFamily -q` (dataset hash: NONE; constructed temp paths only).
- Sample-size note: constructed family size N proves those N cases only; it is not a rate estimate of vault incidents (H5).

## 3. Smallest change that tests it
One card, generated family tests appended to `scripts/measure_laptop_guard_tests.py` (stdlib unittest, pytest-collectable), one measurement note, one ledger entry + LEDGER.md. Aim under ~200 changed lines. No production rule change (existing refuse relations already on master).

## 4. How it could fool us
- Hand-picking only the already-passing cases and calling that a family (prevented by generating several name variants per relation class).
- Asserting on refusal-message substrings as a keyword list (assert on exit only; relation class is a test label, not matched into engine code).
- Skipping SymPy-blocked mode.
- Touching the live vault or editing allowlist hashes.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
