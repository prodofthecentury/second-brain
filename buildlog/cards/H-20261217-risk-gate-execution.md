# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261217-risk-gate-execution
- Author bot: Cursor cloud agent (risk-gate specialist)
- Area: process
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search risk` and `search owner-only` on master `6ab91f7e` (93 entries, 0 problems). Hits: L-0027 (FAILED), L-0029 (INCONCLUSIVE), L-0035 (INCONCLUSIVE), L-0042 (WORKED, the Risk Gate prose), L-0050 (INCONCLUSIVE, the merge sentence). Dead-ends checked, not edited: DE-10, DE-15, PP-05, OQ-9. This card does not retry the L-0035 wording edit. `buildlog/HALT` is absent. No module decides execution.

## 1. Hypothesis (one sentence)
If a pure function returns EXECUTE for a formerly owner-only item only when the actor is gork, the Overseer verdict is WORKED for that exact sha, and the Risk Gate answer is a non-STOP clearance, while silence returns WAIT, then HALT, secrets, and a laptop push to master still block, and the laptop actor still never gets EXECUTE.

## 2. Gates (fixed now; cannot be changed after this card)
- Hard gates (any failure = FAILED):
  - EXECUTE only when actor is exactly `gork`, `formerly_owner_only` is true, `secret` is false, `laptop_push_to_master` is false, `halt` is false, the Overseer verdict is exactly `WORKED`, the verdict sha equals the action sha, both shas are non-blank, and the Risk Gate line is exactly `GO` or `GO-WITH-CHANGES` or that token plus a space and a tail.
  - A blank Overseer verdict, a blank sha, or a verdict sha that is not the action sha is silence for this item: WAIT, never EXECUTE. A blank Risk Gate line is silence: WAIT, never EXECUTE.
  - Risk line exactly `STOP` or `STOP` plus a space and a reason: REFUSE, including when the Overseer is silent.
  - A non-blank verdict other than `WORKED` on the exact sha: REFUSE. `FAILED` and `INCONCLUSIVE` are in this class.
  - `halt` true: HALT, and HALT wins over an otherwise perfect EXECUTE case, over a secret, and over a laptop actor.
  - `secret` true: REFUSE, including for gork with WORKED and GO. `laptop_push_to_master` true: REFUSE, including for gork with WORKED and GO.
  - Actor `laptop` and every actor other than exactly `gork`: REFUSE on a formerly owner-only item, including with WORKED, the exact sha, and GO.
  - `formerly_owner_only` false, and not a secret and not a laptop push and not HALT: OUT_OF_SCOPE, never EXECUTE.
  - Neighbours must not EXECUTE: case or space changes of `gork`, `WORKED`, `GO`, and `STOP`; a sha that is a proper prefix or one character longer; `STOPPING`; `GO-WITH-CHANGE`.
  - The same outcome list in SymPy-available and SymPy-blocked modes. The decider imports no SymPy.
  - No item-name list (no held-out, pin, merge, or path strings) inside the decider. The caller passes flags and the sha.
  - Untouched: AGENTS.md, QUEUE.md, loop-allowlist.txt, HALT, ledger entries, harness, scorer, scripts/, sealed data.
- Measure: `python3 buildlog/tools/risk_gate_execution_tests.py` (dataset hash NONE; generated tokens only).
- Sample-size note: the generated family proves those cases only. It is not a rate. Author claim stays UNVERIFIED. This PR adds no ledger row.

## 3. Smallest change that tests it
This card first. Then `buildlog/tools/risk_gate_execution.py`, `buildlog/tools/risk_gate_execution_tests.py`, and one measurement note. No runner, no git writes, no network.

## 4. How it could fool us
- Treating silence as "no STOP" and returning EXECUTE.
- Matching a shorter sha, or stripping or lowercasing `WORKED` or `gork`.
- Letting GO-WITH-CHANGES's tail text select an item by keyword.
- Counting HALT as a mere REFUSE so a caller retries the action.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
