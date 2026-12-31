VERDICT: INCONCLUSIVE
Card committed before the code: no code in this pull request.
The card `buildlog/cards/H-20261209-box-retrieval-baseline.md` is commit `e407958962a8` (9 Dec 2026, 7:01 pm NZDT). That commit contains only the card. The next commit, `735a214a3a37` (9 Dec 2026, 7:02 pm NZDT), adds measurement logs and a ledger draft. Those are records, not a program. A notes file, `buildlog/cards/H-20261209-box-retrieval-baseline-section6-note.md`, was added later in `7e9223e4f23d` (9 Dec 2026, 8:09 pm NZDT).
Head reviewed: `107a76ebcd03a9109fbadd5dd30e62f6924f95f1` (PR #101).
The card says the result is at most INCONCLUSIVE. The box capture was not re-run. The live vault was not opened. `docs/retrieval-evaluation-proposed.json` was not rewritten.
Not measured: the three `evaluate_retrieval.py` runs and the three `speed_benchmark.py` runs on a fresh empty vault. Those runs were not repeated in this pass.
