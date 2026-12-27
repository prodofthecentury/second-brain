# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261217-empty-recall-stays-trial
- Author bot: cursor skill-self-improvement worker
- Area: memory
- Prior attempts checked: H-20261217-skill-self-improvement counts a success with zero recalled items as empty. The product path still promotes when a later step only checks that the empty recall record exists, when the query is blank while a note exists, or when later runs treat the agent's own attempt log as a hit and then raise "Agent memory already exists" after the success counter moves. Dead-ends checked: DE-13. This card does not change retrieval ranking, chat, the dashboard, or path guards.

## 1. Hypothesis (one sentence)
If a success counts only when a non-blank query recalled vault material that is not the agent's own attempt log, and an existence check of an empty recall record does not count, then those runs stay `agent_trial`, and a second identical run does not raise after moving the success counter.

## 2. Gates (fixed now, copied from PLAN.md or the Overseer; cannot be changed after code starts)
- Hard gates (any failure = FAILED): `python3 -m unittest scripts/skill_self_improvement_tests.py` exits 0. The three product-path empty recalls stay `agent_trial`. A second identical `run_agent` on an empty vault returns done. A non-blank query that finds a note can still reach `agent_active` after three runs.
- Measure: that command, on the commit that contains the tests and the fix. No sealed dataset.
- Sample-size note: goals and blank-query notes are a small generated family plus the reported crimson-spool case. They are a deterministic proof, not a forecast about the owner's vault.

## 3. Smallest change that tests it
The product skill counter in `scripts/agent_runtime.py` and the standing rule in `scripts/skill_self_improvement.py`, with the new cases in `scripts/skill_self_improvement_tests.py`. No retrieval ranking, chat inference, dashboard pages, or vault path guards.

## 4. How it could fool us
Special-casing the filename `recall.json` or the words "crimson ribbon". Counting the attempt-log memory as a hit. Incrementing `successes` before the memory write is known to succeed. A test that only runs the one spool sentence.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
