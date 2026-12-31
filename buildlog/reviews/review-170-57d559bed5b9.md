VERDICT: FAILED
Card committed before the code: no.
The first commit, `0ff48e9a08fe` (17 Dec 2026, 8:47 am NZDT), adds the card `buildlog/cards/H-20261217-skill-self-improvement.md` together with program files, including `scripts/skill_self_improvement.py`. The later card `buildlog/cards/H-20261217-empty-recall-stays-trial.md` is commit `3db47ee0acd1` (17 Dec 2026, 8:58 am NZDT), and that commit also changes program files, including `scripts/agent_runtime.py`. Neither card was committed before its code.
Head reviewed: `57d559bed5b9005d9f313a32a0cbc743cbb7eaea` (PR #170).
The cards were not committed before the code. That gate fails even though the suite passed.
`python3 -m unittest scripts/skill_self_improvement_tests.py` exited 0, Ran 30, OK.
Not measured: nothing that would repair the card order. A later card is required.
