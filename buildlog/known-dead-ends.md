# Known dead ends

Closed doors. Reopen one only when its unless holds, and say so on the card. Check: `93 entries, 0 problems` (L-0001–L-0093).

| id | Dead end | Evidence | Unless |
|---|---|---|---|
| DE-01 | Keyword blocklists | L-0001: 14/26 still wrong | Never |
| DE-02 | Intent-word routing | L-0002: 29/30 hijacked | Never. See PP-02 |
| DE-03 | Word overlap called verified | L-0003: 7/7 wrong | Never |
| DE-04 | A patch with no family test | L-0006: 4 rounds | Only with a family test and neighbours that must not fire |
| DE-05 | Same-user isolation | L-0012: 5 exit-0 bypasses | Only a separate user or container, and a pinned clone |
| DE-06 | A passing test called verified | L-0009 | Never (R1) |
| DE-07 | The 3B model as a judge | L-0020: 9/20, and 9/11 false | Never as judge |
| DE-08 | Cosine dedupe | L-0021 | Never for dedupe |
| DE-09 | A lexical check of a paraphrase | L-0014 | Only if every perturbation class is rejected |
| DE-10 | An agent-visible held-out set | L-0010; L-0022; L-0029 | Never for a gate. Label it bot-controlled |
| DE-11 | A forecast counted as progress | L-0019 | Never. Count real parses |
| DE-12 | One growing spec | L-0017: 48 KB to 246 KB, 6 rejects | One-page cards only |
| DE-13 | Many builders at once | L-0023 (UNVERIFIED): 7, 9 and 6 reviews; 0 of #8, #9, #10 merged | After 3 one-worker merges, with the owner's OK |
| DE-14 | A bar the run does not enforce | L-0016 | A missed bar must fail the run |
| DE-15 | A public queue the laptop runs | L-0026; L-0027; L-0029 | Allowlist, HALT, no secrets, no laptop push to master |
| DE-16 | Rerank while the 3B generates | L-0028; L-0037 (UNVERIFIED): p95 785.585 and 469.462 ms, both over 400 | A later laptop run: 3 runs, n≥20, arrays saved, drift ≤20%, p95 ≤400 ms |
| DE-17 | A task whose default path is the live vault | L-0031; L-0032 | A merged allowlist must set a vault copy |
| DE-18 | An unresolved live path vs a resolved copy | L-0034 | Resolve both sides, and test a symlinked ancestor |
| DE-19 | A pin that reads `origin/<base>` | L-0048; L-0051 at 665229f; L-0049 unverified | The pin contains 665229f and CI is green |
| DE-20 | Realpath and zero-touch demanded in one card | L-0072; L-0073 | A new card, one gate, ≤300 lines, 0 surviving mutants |
| DE-21 | An expected rc copied from the code | L-0077; L-0079; L-0086 | Never. The wrapper exits 0 only on the exact result |
| DE-22 | A host PATH in the recorded command | L-0079 | Never. Build PATH inside the command |
| DE-23 | A command never run on that code | L-0080; L-0081; L-0082; L-0083 | Run it at the card sha, in the pinned env, and name its CI path |
| DE-24 | "Closed" with no test and no source | L-0080; L-0081; L-0083 | A test that fails first, or the ruling file and its sha256 |
| DE-25 | A smoke-vault guard that still writes, or passes 300 lines | L-0091 (UNVERIFIED); L-0092; L-0093 | Only the later cards in L-0093: realpath, zero-touch is not a gate, no shell exemption, ≤300 lines |
