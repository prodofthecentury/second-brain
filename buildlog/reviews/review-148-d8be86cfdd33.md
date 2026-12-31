VERDICT: WORKED
Card committed before the code: yes.
The card `buildlog/cards/H-20261211-host-stack-plan.md` is commit `828965b0ff5d` (11 Dec 2026, 12:36 pm NZDT). That commit contains only the card. The first program commit is `d8be86cfdd33` (11 Dec 2026, 12:43 pm NZDT). Its parent is the card commit, and it adds `scripts/host_stack_plan.py` and `scripts/host_stack_plan_tests.py`.
Head reviewed: `d8be86cfdd33dbd1fca94b162f377a1160e6552d` (PR #148).
Reproduction on this head, cloud Linux box, UNVERIFIED until a different bot re-runs it.
`python3 -m unittest scripts.host_stack_plan_tests` exited 0, Ran 22, OK. GitHub check runs on this head: 12 success. The card says this suite is not registered in `test_all.py` and does not claim CI runs the file.
Not measured: live laptop RAM, CPU, GPU, tok/s, load time, and cross-encoder p95. Live macOS and Windows probes were not run on this box.
