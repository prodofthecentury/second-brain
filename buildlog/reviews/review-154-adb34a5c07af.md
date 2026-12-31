VERDICT: FAILED
Card committed before the code: no.
The only commit is `adb34a5c07af` (17 Dec 2026, 8:41 am NZDT). It adds the card `buildlog/cards/H-20261209-knowledge-pack-manifest-schema.md` together with `scripts/knowledge_pack_manifest.py`, `scripts/knowledge_pack_manifest_tests.py`, and edits to `scripts/system_safety_tests.py` and `scripts/test_all.py`. The card was not committed before the code.
Head reviewed: `adb34a5c07af1d1790a57b1ca4d1dac40f0844cb` (PR #154).
The card was not committed before the code. That gate fails even though the suite passed.
`python3 -m unittest scripts.knowledge_pack_manifest_tests` exited 0, Ran 16, OK, skipped 1.
Not measured: nothing that would repair the card order. A later card is required.
