VERDICT: WORKED
Card committed before the code: yes.
The card `buildlog/cards/H-20261226-distiller-distinct-fact-dedupe-v3.md` is commit `aa2e9d11dfe2` (27 Dec 2026, 12:34 pm NZDT). That commit contains only the card. The first program commit is `9de24989637e` (27 Dec 2026, 12:35 pm NZDT). Its parent is the card commit, and it edits `scripts/ollama_refinery.py` and `scripts/fifth_pass_tests.py`.
Head reviewed: `bdb9b50f9ce4cc2759cc3d5dc712d966e84264b6` (PR #202).
Reproduction on this head, cloud Linux box, UNVERIFIED until a different bot re-runs it.
`uv run --frozen python scripts/fifth_pass_tests.py` exited 0, Ran 46, OK. `python3 buildlog/tools/buildlog.py check` printed `108 entries, 0 problems`. Counted lines excluding the card, ledger jsonl, and LEDGER.md are 200, at most 300. GitHub check runs on this head: 12 success.
Not measured: a live vault distill. Tests used a fake temp vault.
