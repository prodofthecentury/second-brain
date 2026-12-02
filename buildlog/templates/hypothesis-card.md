# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-YYYYMMDD-short-name
- Author bot:
- Area: reasoning | memory | distiller | harness | sandbox | packs | laptop
- Prior attempts checked: (output of `python tools/buildlog.py search <words>`, and dead-ends checked: DE-..)

## 1. Hypothesis (one sentence)
If we <change>, then <metric> on <dataset> goes from <baseline> to <at least X>, and nothing in <must-not-regress list> gets worse.

## 2. Gates (fixed now, copied from PLAN.md or the Overseer; cannot be changed after code starts)
- Hard gates (any failure = FAILED): e.g. 0 HARD in both SymPy modes; 0 per-id regressions on the frozen 132.
- Measure: exact command + dataset hash. Commit this card BEFORE the code (its git timestamp is the proof).
- Sample-size note: 0 errors on n items only shows the error rate is below ~3/n (95%). Say what n proves.

## 3. Smallest change that tests it
Files touched, expected size (aim < 300 changed lines). No keyword lists, no corpus strings, no item-specific rules.
Each new rule comes with a GENERATED family test, including must-not-fire neighbours.

## 4. How it could fool us
What would make the number look good without the idea working? (leakage, tuning on the test, same-user tampering, cached results)

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
