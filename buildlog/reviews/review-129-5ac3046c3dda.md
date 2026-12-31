VERDICT: WORKED
Card committed before the code: yes.
The card `buildlog/cards/H-20261209-unified-mmap-memory.md` is commit `e7a6c56b4cb2` (10 Dec 2026, 1:16 am NZDT). That commit contains only the card. The first program commit is `c48a2df4aafc` (10 Dec 2026, 1:19 am NZDT). Its parent is the card commit, and it adds `scripts/unified_memory.py` and `scripts/unified_memory_tests.py`.
Head reviewed: `5ac3046c3dda9c4561904a558be1155aa8180b5e` (PR #129).
Reproduction on this head, cloud Linux box, UNVERIFIED until a different bot re-runs it.
`python3 scripts/unified_memory_tests.py` exited 0 and printed `UNIFIED_MEMORY_OK family=16 dataset_sha256=5e15aec452cff31ab33aa3a1f50e1dbc3d8a70d3973d9ade64c9cc5b6d9b104b`. GitHub check runs on this head: 12 success.
Not measured: a laptop memory run.
