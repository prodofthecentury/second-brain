# Known dead ends (distilled from the ledger; read before starting)

Each entry is a closed door. Reopen it only if the "unless" condition is met, and say so in your hypothesis card.

| id | Dead end | Evidence | Unless |
|---|---|---|---|
| DE-01 | **Keyword blocklists / word templates** to stop wrong tool answers ("half", "eats", "boxes of N") | L-0001: 14/26 rewordings still wrong and verified | Never |
| DE-02 | **Substring / intent-word routing** to tools (an intent word plus a digit fires the calculator) | L-0002: 29/30 ordinary prose questions hijacked | Never; use whole-parse routing (PP-02) |
| DE-03 | **Word overlap as evidence** (shared words, any number token) for memory "verified" or for the scorer | L-0003: 7/7 wrong answers verified | Never as verification |
| DE-04 | **Narrow edge-case patches without family tests** | L-0006: 4 rounds on PR #9, each one reopened a neighbouring hijack class | Only with a generated family test + must-not-fire neighbours |
| DE-05 | **Same-OS-user isolation** (chmod, hash-after-the-fact) for the harness | L-0012: 5 exit-0 bypasses incl. git replace, .pth, /tmp cache | Only with a separate user/container and a pre-made pinned clone |
| DE-06 | **Test-passing code = verified** | L-0009: wrong is_prime with a weak assert came back verified, confidence 1.0 | Never (R1) |
| DE-07 | **The 3B model as a judge** (contradiction/NLI, self-critique without an outside signal) | L-0020: hermes3 9/20, 9/11 false contradictions | Never as judge; it can propose, rank and format |
| DE-08 | **Cosine similarity to dedupe or drop facts** | L-0021: contradictions score MORE similar than paraphrases | Never for dedupe; fine for finding candidates |
| DE-09 | **Lexical checks on paraphrased claims** | L-0014: unsafe and brittle at the same time | Only with a checker that rejects every perturbation class |
| DE-10 | **Agent-written, agent-visible held-out sets** | L-0010; L-0022 (sufficiency tuned on dev) | Never for gates; owner-sealed only |
| DE-11 | **Projections as progress** (hand-written IR, "should reach 156") | L-0019 | Never; count real parse runs |
| DE-12 | **Growing one giant spec per round** | L-0017: distiller spec 48 KB -> 246 KB, 6 rejects | Only as one-page cards and split PRs |
| DE-13 | **Many parallel builders** | L-0023: 22 review rounds, 0 merges, credits burned | After 3 gated merges with the one-worker loop, and with the owner's OK |
| DE-14 | **Bars that are reported but not enforced** | L-0016: BAR_MET false but the tests exit OK | Never; a failed bar must fail the run |
| DE-15 | **A public, unprotected git queue that a laptop agent pulls and executes** (no owner-approved items, allowlist or HALT file) | L-0026; L-0027: a command channel anyone landing on master can drive | Only with signed/owner-approved items, a fixed allowlist, a HALT check, a private bus and no laptop pushes to master |
| DE-16 | **Cross-encoder rerank concurrent with hermes3:3b generation on the laptop** | PR #14 laptop measurements at git sha d3fec62 (d3fec62b0f76869bec094c0c26e95c848b2643ac), n=30, raw trial arrays not saved. While generating, ONNX cross-encoder 12-doc p95 was 785.585 ms (run 1) and 469.462 ms (run 2), both over the 400 ms budget. Idle p95 was 228.926 ms and 204.841 ms. Claim status UNVERIFIED (author) / REPRODUCED (Overseer recomputed what the committed files allowed; the laptop was not re-run; these p95 figures come from stats_summary). Source: Overseer review of PR #14, Step 6 ≤400 ms paragraph | Only if a later measurement on the owner's laptop, 3 runs, n ≥ 20 trials per metric, raw arrays saved, run-to-run drift ≤ 20%, shows concurrent 12-doc p95 ≤ 400 ms. Until then, rerank stays strictly before generation (PLAN.md Step 6) |
| DE-17 | **Opening a queue task that would run against the default (live) vault** (e.g. `evaluate_retrieval.py` with no args, so `BRAIN_DIR` resolves via vault-path.txt) | L-0031: FAILED at f2019827 (Q-003 was OPEN); L-0032: WORKED at 9714560b after Q-003 was marked BLOCKED, with no allowlist widening | Only after a reviewed, merged allowlist change gives the task a vault-copy `BRAIN_DIR`; keep the item BLOCKED until then |
| DE-18 | **A live-vault guard that compares unresolved paths** (`path_key` / normpath + casefold, no symlink or junction resolution) against a resolved `--vault-copy` | L-0034: FAILED at 1f10220f (code unchanged from 66cada27). A live vault behind a symlinked or junctioned ancestor was not refused when it carried a marker. | Only when both sides are resolved through symlinks and junctions before comparing, and a symlinked-ancestor test exists |
