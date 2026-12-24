# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261217-skill-self-improvement
- Author bot: cursor skill-self-improvement worker
- Area: memory
- Prior attempts checked: no `agent_trial` promotion code on master. P6 in the upgrade program is a full agent runtime, not this slice. Dead-ends checked: DE-13 (one builder). This card does not change retrieval, chat, the dashboard, or path guards.

## 1. Hypothesis (one sentence)
If skill reuse is counted only from productive recalls, then three of those mark a skill reusable, an empty recall stays `agent_trial`, a generic how-to never auto-runs, an agent note without an operational rule or two concrete details is refused, and an owner-signed atom is left byte-for-byte unchanged.

## 2. Gates (fixed now, copied from PLAN.md or the Overseer; cannot be changed after code starts)
- Hard gates (any failure = FAILED): `python -m unittest scripts/skill_self_improvement_tests.py` exits 0. Owner actors `stage4-owner` and `phase3-owner` still pass. `agent_runtime:planner` is refused by both human-actor checks.
- Measure: that command, on the commit that contains the tests and the module. No sealed dataset.
- Sample-size note: the families are generated (hosts × codes × scripts, and how-to frames × topics × advice). They are a deterministic proof, not a forecast about the owner's vault.

## 3. Smallest change that tests it
`scripts/skill_self_improvement.py`, `scripts/skill_self_improvement_tests.py`, the human-actor check in `scripts/executable_skills.py` and `scripts/skill_playbooks.py`, and the suite register in `scripts/test_all.py` plus its expected id in `scripts/system_safety_tests.py`. No retrieval ranking, chat inference, dashboard pages, or vault path guards.

## 4. How it could fool us
A success flag with an empty recall counted as productive. A how-to that names an address treated as auto-run without an operational rule. A test that only checks the one kiln sentence. An agent rewrite that changes an owner atom and then asserts the new text.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
