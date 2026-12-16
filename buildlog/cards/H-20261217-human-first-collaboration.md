# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261217-human-first-collaboration
- Author bot: cursor cloud agent
- Area: memory
- Prior attempts checked: `python buildlog/tools/buildlog.py search "human first"` and `search "learning hold"` on this checkout returned no ledger row. The unmerged branch `cursor/direct-answers-and-agent-runtime-95aa` (PR #4) stops practice, unaided recall, and argument-building on a fixed phrase list. Dead-ends checked: DE-04 (a one-case patch), DE-07 (do not ask the 3B to judge the hold).

## 1. Hypothesis (one sentence)
If a learning request (practice, unaided recall, or building an argument) is held until the human has written an answer and asked one pointed question, then a generated family of those requests returns a critique only at that point and never returns vault-note text or skill steps, while a routine memo and a matched vault skill still run and generic advice stays refused.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates: every generated learning sentence is held; every must-not-fire neighbour is not held; critique appears only when an answer and exactly one pointed question are both present; practice-from-memory does not contain the skill steps; search of a learning request does not call the note fetch and does not return note text; a memo and a matched non-learning skill still release their work; generic advice is refused and its concrete neighbours are not.
- Measure: `python -m unittest scripts.human_first_collaboration_tests` from the repo root. Dataset is the generated family in that file, not a sealed owner set. Commit this card BEFORE the code.
- Sample-size note: the family is a deterministic generator, not a population sample. Zero failures show the generator's sentences obey the rules. They do not estimate a rate on unseen human wording (H5). SymPy is not on this path.

## 3. Smallest change that tests it
New `scripts/human_first_collaboration.py` and its tests. Call the same helper from chat, note search, memory search, and plan assembly so a learning request stops before notes or steps are read. No edit to recall ranking, inference scoring, the dashboard, the vault guard, memory-desk capture, or the measurement harness. The rule is structural (learning frame, answer label, one pointed question, memo, concrete anchor). The test sentences are generated from slots.

## 4. How it could fool us
A phrase list copied from the test sentences would pass the family and miss the next wording (DE-04). A hold that runs after search would still leak note text into logs. A critique that quotes the skill steps would look helpful and fail the hold.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
