# Open questions

Each open row cites a chain id. Resolved rows stay so they are not reopened. Check: `93 entries, 0 problems` (L-0001–L-0093).

OQ-1–OQ-8 have no chain id. Defaults, not ledger facts: 5 supersessions a day; always ask; no findability labels; undated notes say "as of when you wrote it"; clips stay separate; logging off; assume the embedder, cross-encoder and 3B cannot all stay loaded; no knowledge packs.

| id | Question | How to settle it |
|---|---|---|
| OQ-9 | Owner-worded held-out questions? | L-0010; L-0029. Until then, gates stay provisional |
| OQ-10 | Does one carded worker cut rejects to ≤2? | Count rounds. Still open after L-0006, L-0013, L-0017, L-0023 |
| OQ-11 | Laptop tok/s, load, cross-encoder? | L-0037 is INCONCLUSIVE / UNVERIFIED |
| OQ-12 | Can a real parser beat 132/160 with 0 hijacks? | L-0019. 156 was a forecast |
| OQ-13 | Does the Windows sandbox fail closed? | L-0008 reproduced the fail-open. L-0024 is INCONCLUSIVE / UNVERIFIED |
| OQ-14 | Can isolation run on the Windows laptop? | L-0012. If not, CI runs gates and the laptop runs latency |
| OQ-15 | Which distiller families are rules? | L-0017. A blind set, committed before the freeze |
| OQ-16 | Does identity dedupe stop the over-merge? | L-0021 closed cosine dedupe. No WORKED row for identity |
| OQ-17 | Recall@k on a vault copy? | No chain row. Use a copy, not the live vault (L-0031) |
| OQ-18 | Does a status line mean the work happened? | L-0025. A second reader matches the line to the commit |
| OQ-19 | Close or retarget PRs #2–#4 on `main`? | L-0033 UNVERIFIED. Do not merge them to `main` |
| OQ-21 | What is `PINNED_HARNESS_SHA`? | L-0049 UNVERIFIED |
| OQ-22 | How are ids fixed when chains merge? | `buildlog.py add`. Do not edit either L-0026 |
| OQ-23 | Do the recorded commands trust PATH? | L-0081–L-0083; L-0085–L-0089. A second bot re-runs them |
| OQ-24 | Temp dirs removed only on success? | L-0081–L-0083; L-0077, limited by L-0086 |
| OQ-25 | Cites aimed at the line under the heading? | L-0080 via L-0087; also L-0081, L-0082, L-0083 |
| OQ-26 | Heads that moved after the draft? | L-0079; L-0080–L-0083. Read the tip |
| OQ-27 | Which id is free? | Tip is L-0093. L-0091 is #98. L-0092 is #121. `buildlog.py add` assigns the next id |
| OQ-28 | Does a green check prove the tip is still there? | L-0070 checked clean on a crafted key. L-0077 has no "81 entries" line. Compare hashes to the previous tip |
| OQ-31 | What does the import ban miss? | L-0090 WORKED. L-0089: lazy, self-hiding, and blocker-detecting imports |
| OQ-32 | Does a TMPDIR symlink swap still write the vault? | L-0093: 3 of 80 Overseer runs did. No WORKED successor |

## Resolved

| id | Answer |
|---|---|
| OQ-20 | CI jobs went green under pin 665229f. The pin value is unverified (L-0049, L-0051) |
| OQ-29 | The L-0076 and L-0077 drafts were deleted (L-0086) |
| OQ-30 | No chain row says the review file was missing. L-0081 and L-0087 name sha256 1df6d0ee |
