# Ledger hygiene report (11 Dec 2026)

For the Brain Ledger Keeper. This is a report only. It adds no ledger id. It does not change `buildlog/ledger/entries.jsonl`, `buildlog/LEDGER.md`, or anything under `buildlog/ledger/drafts/`.

Every number below is UNVERIFIED until a second bot re-runs the commands on the named commit.

## Read this first

The ledger on master is intact: `check` prints `93 entries, 0 problems`. Three kinds of work are waiting:

1. Eleven open pull requests still carry `entries.jsonl`. Ten of them reuse an id that master has already given to a different row. One of them (`#132`) is a clean extra row, `L-0094`, chained to today's tip.
2. The Overseer's relayed rulings for PRs `#9`, `#10` and `#11` are still drafts. They are not on the chain.
3. `check` stays green if the last rows of the file are deleted. Deleting a middle row is caught. Deleting the tip is not. That is OQ-28, and it reproduces.

The Keeper renumbers. The way to renumber is `python3 buildlog/tools/buildlog.py add` on the then-current tip. Hand-editing an id, a `prev_hash` or a `hash` breaks the chain. Do not merge any of the colliding `entries.jsonl` files as they stand.

## Where this was read

| What | Sha |
|---|---|
| `origin/master` | `6ab91f7ebba30f2cfe2281baba8d5cfd3e7992c0` (10 Dec 2026, 07:00:28 +1300, merge of PR #135) |
| `buildlog/ledger/entries.jsonl` | blob `6ad317e58fb829d75a6fa201bf039d86dca22089` |
| `buildlog/LEDGER.md` | blob `1d2064bada056d22c3a44154e8038413e0a609c8` |
| `buildlog/tools/buildlog.py` | blob `f1dc714e773048b11572731067e559ce67e2bf4a` |
| `buildlog/open-questions.md` | blob `a65019496079eff2a7dea1a6ef02afc0f15da824` |
| Tip row | L-0093, hash `7f8dcb2a7fe733a310064e8f35d2fedf9fa992d06ccf4b3f7a50bb3e18dd4e25` |

No `buildlog/HALT` in the working tree, and none at `origin/master:buildlog/HALT`.

Open pull requests were listed from the GitHub API for `prodofthecentury/second-brain` (28 open; one page, 100 per page). Each ledger file below was downloaded from that PR's head commit. The blob sha is `git hash-object` of that download.

`LEDGER.md` matches what `render()` would write (446460 bytes, identical). The render was pointed at `/tmp` so the real file was not written.

## Check on master

Command, from the repo root, on `6ab91f7e`:

```
python3 buildlog/tools/buildlog.py check
```

Output:

```
93 entries, 0 problems
```

Exit code 0.

Ids run L-0001 through L-0093 with no gap and no duplicate. Every stored hash matches a fresh sha256 of the row with `hash` removed. Every `prev_hash` matches the previous row. L-0001's `prev_hash` is `GENESIS`.

## 1. Open PRs that reuse an id master already uses

Two shapes.

**Shape A.** The branch still contains the master row, then appends a second row that reuses an old id and an old `prev_hash`. `check` fails on that file. The branch is also missing L-0091, L-0092 and L-0093.

**Shape B.** The branch was cut before master used that id. Its own next row took the id. `check` passes on that shorter file, because the shorter file is a consistent chain of its own. It is a different chain from master. Taking that file as the ledger would drop every master row after the branch point.

`check` was run by copying each downloaded `entries.jsonl` into a temp tree (`/tmp/oq28`) and running the same `buildlog.py`. The repo file was not the one checked.

### Shape A — check fails

| PR | Head | Base | `entries.jsonl` blob | `check` on that file | Id reused | Master row that already owns it |
|---|---|---|---|---|---|---|
| [#129](https://github.com/prodofthecentury/second-brain/pull/129) | `5ac3046c3dda9c4561904a558be1155aa8180b5e` | master | `8143375297ca0fd76f1fc37b51b5c8867ac6f1ec` | `91 entries, 2 problems`, exit 1 | second L-0085 | L-0085 hash `fc3c1c9f4e4ceeca082cfe7de84f913149c27ff3158c615c456e386aa1d3d461` (correction to L-0076, PR #128) |
| [#123](https://github.com/prodofthecentury/second-brain/pull/123) | `9b32a7d7582c5c77103880157ff04bd0d6c4733f` | master | `07ff19e2c30e0c7830a09c66fe3643692f643c35` | `91 entries, 2 problems`, exit 1 | second L-0081 | L-0081 hash `85f80d3b8606086723ad8b00ae54c5a2e1ed2689fb7b06f1be32128d3fb75782` (PR #114 FAILED) |
| [#97](https://github.com/prodofthecentury/second-brain/pull/97) | `a6e4d4e234d762f2903a3fe8770a481f21c299ee` | master | `fc88907c85df1e6acd9b3ed5ac8670374a78a5f0` | `92 entries, 3 problems`, exit 1 | second L-0085 and second L-0086 | L-0085 as above; L-0086 hash `1402c5487082287f9d6613a5de1c5be7ebe056dce0ed9f2e885638463d9a78fd` (correction to L-0077, PR #128) |

Exact `check` lines:

```
#129
L-0085: id L-0085 should be L-0091
L-0085: prev_hash does not match the previous entry (ledger was edited?)

#123
L-0081: id L-0081 should be L-0091
L-0081: prev_hash does not match the previous entry (ledger was edited?)

#97
L-0085: id L-0085 should be L-0091
L-0085: prev_hash does not match the previous entry (ledger was edited?)
L-0086: id L-0086 should be L-0092
```

The first copy of the id in each of these files is the master row (same hash). The second copy is the new text, chained as if an older row were still the tip.

| PR | Extra row | Hash | `prev_hash` points at | What the extra row actually is |
|---|---|---|---|---|
| #129 | 2nd L-0085 | `fbc0ea475304279ec8efe1947940cdae2bc003cbf137f2e7f702d76acf3160e7` | L-0084 `cb7569a43d23f5d3940a533d92e4b6a553c9d336c2a573b63698d6317f169804` | mmap memory notes. `tried.sha` `c48a2df4aafc28a257941940701efcb256396a17`. Verdict INCONCLUSIVE. This text is not on master. |
| #123 | 2nd L-0081 | `195c72b0a1465d08d5b4db54b87e3aa335292102ce30664865f8256cd11d5974` | L-0080 `12cbf36bb5a93d688517df8179e992ee6d85f58ba816a8e422520f7616dcaca0` | Bench-script commands for #123. `tried.sha` `a507ccd94df250464934dd75343dfa160a37af0a` (older than the current head `9b32a7d7`). Verdict INCONCLUSIVE. |
| #97 | 2nd L-0085 | `ad3662c6451375b0d6bd46f74c6750219677f816aa95ab39b66483b70b16517e` | L-0084 (same hash as above) | Closed PR #95 FAILED. `tried.sha` `03ac110e37a0ff62aa606a11e86c9fb9eba0ead5`. |
| #97 | 2nd L-0086 | `bcebb15262437ff01e9ed9585d593e6f2b3dddb121e7bf0c8455976ba02b7d64` | the extra L-0085 above (not a master row) | Closed PR #94 FAILED. `tried.sha` `2b5e403a01504528fc778ffde85fcb4c107003e3`. |

**Fix (Ledger Keeper).** Do not merge these three `entries.jsonl` files. Keep the master rows. For each extra row that is still wanted, drop `id`, `prev_hash` and `hash`, and `add` it onto the tip that exists at merge time. #129's mmap row and #97's #95 and #94 rows are not on master, so they are the ones to add. #123's bench row is the record for that still-open PR; add it when #123 is accepted, against the head you are actually merging, and refresh `tried.sha` if the head has moved past `a507ccd9`.

### Shape B — check passes on a stale shorter chain

| PR | Head | Base | Blob | `check` | Rows that are not on master | Master row they collide with |
|---|---|---|---|---|---|---|
| [#99](https://github.com/prodofthecentury/second-brain/pull/99) | `46b6c4618776dd7ee4dc71bcfef3182036a1f634` | master | `c3515e7094cc9333962f504ad0d4f3ade306add8` | `78 entries, 0 problems`, exit 0 | L-0076, L-0077, L-0078 | L-0076 PR #106 WORKED `952cf6e8c44f2120dba684f2371d3c5bb81a3e3322062ca9c69ff03d02fdf150`; L-0077 PR #103 WORKED `9fe4551e87cca8614bd5abe716507e61b1dadcdb0145eb89bd71a7393e00cfc6`; L-0078 PR #119 WORKED `6746360dcfedd54f49e52830500d9898757fb342cdf6a5af5eee2487572ee204` |
| [#93](https://github.com/prodofthecentury/second-brain/pull/93) | `ebe7c5af80f3a8999179121f29d6c4421edba215` | master | `186d79da67b776ac4d9ca0757de75066070af794` | `77 entries, 0 problems`, exit 0 | L-0076, L-0077 | same L-0076 and L-0077 as above |
| [#88](https://github.com/prodofthecentury/second-brain/pull/88) | `4ddbf0767ff692d921ab51e51e7ae4099f5ca109` | master | `17576963beb26f807bfb615f6c95a5b436115e24` | `70 entries, 0 problems`, exit 0 | L-0070 | L-0070 PR #51 FAILED `2382284ae9bfe6a21512da062e320ca3f7685915b9909566a9f32f9660626946` |
| [#87](https://github.com/prodofthecentury/second-brain/pull/87) | `283cfb79ebbbdc7db782b389ecb8617696f03816` | master | `d6d53e5fb77b5217de61338175b2a71b698c0a1e` | `70 entries, 0 problems`, exit 0 | L-0070 | same L-0070 |
| [#73](https://github.com/prodofthecentury/second-brain/pull/73) | `abe10202b53a8bb634ee4524587c2ac97656b907` | master | `eca651c6e79aab532f2dab09a6dddbced62e0553` | `69 entries, 0 problems`, exit 0 | L-0069 | L-0069 reason-bench venv pin INCONCLUSIVE `326f820d0b2a9b44bc7eacaa44eebd36dc0baade19f654a1d740f4d898f87187` |
| [#72](https://github.com/prodofthecentury/second-brain/pull/72) | `7f37a5b2e55d85e0b1d84d055503783c11cb0d14` | master | `67d629dd0cdd05455cdcf56e86ffd530fcb2762a` | `69 entries, 0 problems`, exit 0 | L-0069 | same L-0069 |
| [#59](https://github.com/prodofthecentury/second-brain/pull/59) | `1eec41bafad3d543ead22229f67d25b4e0d5d6e8` | `packs/pilot-manifest` | `8a784088d590a9e2f0d12d3a38712e3976251a50` | `54 entries, 0 problems`, exit 0 | L-0054 | L-0054 PR #10 symlink-hop INCONCLUSIVE `e20f98a945dbc8c5496dfc126db4d641642afb9f3c0b1d6c50ae597fe6a7e4ad` |

The new rows, each chained to the master row that was the tip when the branch was cut:

| PR | Id on that branch | Hash | `prev_hash` is | Subject |
|---|---|---|---|---|
| #99 | L-0076 | `72c89fb58ea84db0c07b5983c0d7084e87a6e6b5894635a50b373ac93173bb3e` | L-0075 `2e2d4ca1f68937a6631094634e622cf562c881e57510f28629a41815e3607e54` | PR #95 FAILED, sha `03ac110e37a0ff62aa606a11e86c9fb9eba0ead5` |
| #99 | L-0077 | `458f58b50173ad30754fe23787fbb80c0619767c859717af687eb18dd17af1b5` | the #99 L-0076 above | Card `H-20261209-smoke-vault-guard-v2`, sha `0a95739ff1d82dfd056e546220b232736ae5635e`. The why says nothing was measured. |
| #99 | L-0078 | `76078e07cade70d32922ebafe861eea60ec44b878b912d12e484d45551829ac3` | the #99 L-0077 above | Digest-check draft, sha `5ea24aa1dcd702089d1c4aed2f43fb96228cf2c3` |
| #93 | L-0076 | `c4edc436e5afe3a6d2768748d8347de9a95a3a4eac2658e379119844417a7eac` | L-0075 | Earlier INCONCLUSIVE smoke-guard draft, sha `3738c345ba82c34fe30485d91bf28e8435bee96b`. Different text from #99's L-0076. |
| #93 | L-0077 | `fb592e7af0524daddd2e90b1870dfc32a55a68b22c1e1e22fecaa7d4639ba0c7` | the #93 L-0076 above | Same digest-check body as #99's L-0078 (sha `5ea24aa1` again) |
| #88 | L-0070 | `330a8fdff82b9d838f339568005576f59816c6d8ade401c383553b68b0d73588` | L-0069 `326f820d0b2a9b44bc7eacaa44eebd36dc0baade19f654a1d740f4d898f87187` | Q-036 STATUS BLOCKED, sha `38ec5c1` |
| #87 | L-0070 | `ae35ff9310e664ec6aa90aed0ac475e5e1c206b277acbb23aa79c39b01f2b491` | L-0069 | Q-035 STATUS BLOCKED, sha `38ec5c1` |
| #73 | L-0069 | `63cf5cd9ac7c2a39b24900a6993cd12965aa0a31d6d740e26bc37a32d005e7d1` | L-0068 `df3a995016d029924a78786b7cfe5a49c9949982992487a206290d4619cc8f03` | Q-026, 24 speed runs, sha `c145fe8` |
| #72 | L-0069 | `ab0a7ab22431337480244633ca7b6bd652b7580c09dde9745a3d6f353b07f831` | L-0068 | Q-025, 20 speed runs, sha `b331ea2` |
| #59 | L-0054 | `51051922d68b24e927be00cbf6233e88c8e28cc292470ed948119c8f3d1a5b5f` | L-0053 `7126aa0fe822ed5f5805eb5b70c5ee1a940ab8b5635b4eedbf69d533f6901f4d` | Knowledge-pack importer, sha `5324683153f7d9ddb2ca3e87e7dd64b34b9fec20`. The PR title already says "L-0054". |

#87 and #88 share one hypothesis sentence and differ in the task (Q-035 vs Q-036). They are two records. #72 and #73 are two records. Each pair collides with master and with each other.

**Fix (Ledger Keeper).** Do not take these files as the new ledger. `add` each row that is still wanted, with no id filled in, onto current master (or onto master after #132, if that has merged). Specific choices:

- Add the PR #95 FAILED row **once**. #97's extra L-0085 and #99's L-0076 are the same body apart from `id`, `prev_hash`, `hash` and `date`. The sha256 of that remaining body starts `000aefc95a68dfb4`.
- Add the PR #94 FAILED row **once** (it exists only as #97's extra L-0086).
- The digest-check text in #93's L-0077 and #99's L-0078 is the same body apart from `id`, `prev_hash`, `hash` and `date` (sha256 of that body starts `131d98e57b3b5587`; `tried.sha` `5ea24aa1`). A later draft of that work is on PR [#110](https://github.com/prodofthecentury/second-brain/pull/110), head `a3014f2e0d7359bc7dee342b16629887c39c93a7`, file `buildlog/ledger/drafts/reason-bench-crash-hardening-v3.json`, blob `0b5ba0a14e17bdd5c38c3bccb6ba1277c54588bb`. That draft has **no `id` field**. Its `tried.sha` is `92386533d800db97971d2b7dd8bc9cdb192252f3`, and the hypothesis, why, evidence and measured fields differ from the baked rows. When #110 is accepted, `add` that draft once. Do not also add the older baked copies from #93 and #99.
- #99's L-0077 names card `H-20261209-smoke-vault-guard-v2` and says nothing was measured. Master's L-0092 (hash `f27aea37e7d94d44b51707ac5d21fb81870464b810748805adc15072e6ecff87`, PR #121 FAILED) names that same card. Read L-0092 before adding the #99 row. If L-0092 is the record you want kept, skip the earlier "nothing measured" row.
- #93's L-0076 is a different, earlier INCONCLUSIVE draft (sha `3738c345`). Add it only if that distinct claim is still wanted.
- Add #87 and #88 as two rows (Q-035 and Q-036). Add #72 and #73 as two rows (Q-025 and Q-026).
- #59's base is `packs/pilot-manifest`, not master. Its L-0054 is consistent on that side branch and collides with master. Renumber it at the moment that line is brought onto master.

### The one clean append

PR [#132](https://github.com/prodofthecentury/second-brain/pull/132), head `493fcbd0b0301917bd8a38ae973f185a7cad357f`, base master, blob `1e55eed81060f3e74f1c6f8bcb255edaa3a33883`.

`check` on that file: `94 entries, 0 problems`, exit 0.

Its only new row is L-0094, hash `acc2a4f1243768c7dbb23c063d28c5c60a3ccf283e01b9bb4f95aff6f9385858`, `prev_hash` equal to master's L-0093 hash `7f8dcb2a7fe733a310064e8f35d2fedf9fa992d06ccf4b3f7a50bb3e18dd4e25`. Verdict INCONCLUSIVE. `tried.sha` inside the row is `1b400b9e716e3382470a5e3be1dbe9cd716e7a74` (the row says it names that commit because it cannot yet name the fix). No other open PR uses L-0094.

**Fix (Ledger Keeper).** Leave this id alone while #132 is the next merge. If any other ledger row is added first, #132's `prev_hash` will no longer match the tip: drop L-0094 from that branch and `add` the same body again so the tool assigns the new id and the new `prev_hash`. Do not give L-0094 to anyone else in the meantime.

### Drafts that do not pick an id

These two are the right shape. `add` assigns the id.

| PR | Head | File | Blob |
|---|---|---|---|
| #110 | `a3014f2e0d7359bc7dee342b16629887c39c93a7` | `buildlog/ledger/drafts/reason-bench-crash-hardening-v3.json` | `0b5ba0a14e17bdd5c38c3bccb6ba1277c54588bb` |
| [#101](https://github.com/prodofthecentury/second-brain/pull/101) | `107a76ebcd03a9109fbadd5dd30e62f6924f95f1` | `buildlog/ledger/drafts/L-draft-20261209-box-retrieval-baseline.json` | `2b79aa021ee0f8f0953315cbcfbd2c88b356ddb5` |

#101's hypothesis (three runs of `evaluate_retrieval.py` and `speed_benchmark.py` at `e2a0de64`) is not in `entries.jsonl` and not in the other open ledger files scanned here. Add it once, from the draft, when that PR is accepted.

### PRs scanned that do not touch the ledger

Of the 28 open PRs, these do not change `entries.jsonl`, `LEDGER.md`, or `buildlog/ledger/`: #139, #137, #136, #125, #111, #104, #96, #91, #61, #58, #48, #8, #4, #3, #2.

### OQ-27 is stale on one point

`buildlog/open-questions.md` OQ-27 says #123 (then `dd6d743d`) carries a provisional L-0081, and that #129, #113 and #97 also add L-0085. The #129, #123 and #97 collisions are real, at the heads in the tables above. #123's head is now `9b32a7d7582c5c77103880157ff04bd0d6c4733f`.

PR #113 is not open. It merged on 2026-12-09T15:51:27Z, head `0369e92c529cf8f16ff23cdc7b307ab614295c8b`, title "Ledger: L-0091 for PR #98". Master's L-0091 (hash `d5df36bd3ae50d2ee0f9ad890677dfa7a3ccba41a505fa743d1763b28c78776d`) is that PR #98 FAILED row. This report does not edit `open-questions.md`. A later docs pass can refresh OQ-27.

## 2. Rulings for PRs #9, #10 and #11

They are not on the chain. A search of `entries.jsonl` at blob `6ad317e5` finds no `f51d45a`, no `03a7d4c6` and no `ab0e650`.

The README and three JSON drafts are on master `6ab91f7e`:

| File | Blob | What it holds |
|---|---|---|
| `buildlog/ledger/drafts/verdicts-9-10-11-README.md` | `b848a6689b9d58f6edb7f6bd539b537fcd1f9240` | Says "Not on the chain yet." Gives the `add` order. Says the ids are assigned at `add` time. |
| `buildlog/ledger/drafts/verdict-pr11-ab0e650b.json` | `b897f1ff6b83d5bf03a31d0e443730c4da07d560` | PR #11, sha `ab0e650b21edf1c674a9bc5b70e85d11cc7fe5a8`. `verdict` field `INCONCLUSIVE`, `claim_status` `UNVERIFIED`. The relayed Overseer word WORKED is in `tried`, `result` and `why`. |
| `buildlog/ledger/drafts/verdict-pr9-f51d45a.json` | `7b5c2e3d047a68c033605575544f786f37b346ca` | PR #9, sha `f51d45ae0ff264670568e91434a5d1e053c1ee97`, merged head `3d11c5557024e38b129435c5f2deccb1cc3a9f5c`. Same INCONCLUSIVE / UNVERIFIED shape. The README and the draft both say the Red-team GO for `3d11c555` is not shown. |
| `buildlog/ledger/drafts/verdict-pr10-03a7d4c6.json` | `0756e5fe4228ccbcbc765f8ed173232837569781` | PR #10, sha `03a7d4c6d4a35ba70da9006a79417b87da122d63`, merged head `ea4f26282c9dd0e40b65655d0962f7f38fba9648`. Same shape. |

The short version of the lead ("they sit only in the README") is the index. The ruling text itself is in the three JSON files. None of those four files is a chain row. None of them contains an `id`, `prev_hash` or `hash`.

Rows already on the chain that mention these PRs are other findings, and they stay as they are:

- L-0001, L-0002, L-0006, L-0009: early PR #9 engine findings.
- L-0007: PR #10 harness numbers at `fb57089`, not the `03a7d4c6` ruling.
- L-0008: says the PR #11 fix is still awaiting Overseer review (`do_not_retry_unless`). Hash `3770fd9a955820fd14882b4e18d32a02e1e9f199bee0efda499ef758e2098847`.
- L-0023: merge count of PRs #8, #9 and #10 as of 2 Dec 2026 06:00 NZDT.
- L-0048, L-0049, L-0051, L-0055: `ea4f2628` as a harness pin. That sha is also PR #10's merged head. Those rows are pin records.

`buildlog/proven-patterns.md` PP-10 still says "PR #11 pending".

**Fix (Ledger Keeper).** One PR, on whatever the tip is after you have decided #132, run the README commands in this order and then delete the four draft files in that same PR:

```
python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/verdict-pr11-ab0e650b.json
python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/verdict-pr9-f51d45a.json
python3 buildlog/tools/buildlog.py add buildlog/ledger/drafts/verdict-pr10-03a7d4c6.json
python3 buildlog/tools/buildlog.py check
```

Leave each draft's verdict as INCONCLUSIVE. The README says the owner chose that, with the relayed WORKED wording kept inside `result` and `why`. The #11 draft says it does not supersede L-0008 or L-0024. Do not edit those rows. A later correction entry can cover L-0008's "awaiting review" sentence, and a docs pass can refresh PP-10. Those are separate from the three `add`s.

## 3. OQ-28 — `check` misses a deleted tip

`buildlog/open-questions.md` line 40 says: dropping L-0082 and L-0083 still gives `81 entries, 0 problems`, attributed to `riskgate-103-5c1ab57e.md` finding 5, "cited by L-0077".

What is actually in the repo:

- The riskgate file is not in the repo. This report does not confirm that file's wording.
- L-0077 (hash `9fe4551e87cca8614bd5abe716507e61b1dadcdb0145eb89bd71a7393e00cfc6`) names the file in evidence with sha256 `968b0bcbe5e0a6151598ca4a0b30322cd6f56c530d6a67b8a1862262ea91515f`, as the Red-team delta GO. The row does not contain the words "81 entries". The "finding 5" sentence inside L-0077 is about the PR body's 45/45 and 41/45 figures.
- L-0086 names "findings 3-5, lines 82-84" of that same file and does not quote a tip-deletion sentence.

The tool behavior is real. It was re-run on copies under `/tmp/oq28` (a copy of `buildlog.py` plus a copy of the ledger). The repo file was not edited.

| Step | Command setup | Output | Exit |
|---|---|---|---|
| Ledger at the commit that added L-0083 | `git show 69207027ecb86981025d4fdb5f41b4af40b4555f:buildlog/ledger/entries.jsonl` (83 lines, last id L-0083, hash prefix `7910ccbbe5dc0fe3`) then `check` | `83 entries, 0 problems` | 0 |
| Delete the last two rows of that file (L-0082 and L-0083) | same temp file, then `check` | `81 entries, 0 problems` | 0 |
| Current master, delete L-0092 and L-0093 | copy of blob `6ad317e5`, then `check` | `91 entries, 0 problems` | 0 |
| Current master, delete the middle row L-0050 | copy of blob `6ad317e5`, then `check` | `92 entries, 44 problems`, first lines `L-0051: id L-0051 should be L-0050` and `L-0051: prev_hash does not match the previous entry (ledger was edited?)` | 1 |

Why the tip case passes: `check` (`buildlog/tools/buildlog.py` lines 86-95) walks whatever list it loaded. Position *i* must be id `L-` plus *i*, and `prev_hash` must equal the previous row's hash. A shorter file that is still a prefix of the old chain meets both tests. A hole in the middle fails the next row. The docstring (lines 9-12) says any deletion breaks `check`. That sentence is false for a deletion at the end.

`check` never opens `LEDGER.md`. A deleted tip in `entries.jsonl` with a stale `LEDGER.md` would still print 0 problems. Today they match, so this is a hole in the tool, not a current split between the two files.

**Fix.** Two owners.

- **Ledger Keeper, on every ledger merge, until the tool changes.** Green `check` is not enough. The new file must still contain every hash from the previous master file, in the same order. The first new row's `prev_hash` must be the old tip hash (`7f8dcb2a7fe733a310064e8f35d2fedf9fa992d06ccf4b3f7a50bb3e18dd4e25` until something appends). Count must be the old count plus the rows just added.
- **Builder, separate card, then the Overseer.** Teach `check` to fail when hashes from the parent commit's `entries.jsonl` are missing. Correct the docstring in that same change. Putting the expected tip only inside a ledger row does not hold: deleting that row deletes the anchor. The Keeper does not renumber anything for OQ-28.

## 4. Supersedes links and the rest of the chain

No broken supersedes link on master.

Fifteen rows set `supersedes`. Every `L-NNNN` written in those fields names an earlier row that exists. Nothing points forward. Nothing points at itself. Nothing cycles.

Three fields are exactly an id:

| Row | Points at | Note in the row |
|---|---|---|
| L-0024 | L-0008 | exact |
| L-0040 | L-0039 | exact |
| L-0084 | L-0075 | the why says the pinned-env command supersedes L-0075's pytest command |

The other twelve are sentences. L-0031 is `none (...)` and names no id; it says the review adds no entry inside PR #16. L-0026, L-0027, L-0030 and L-0038 start with `none` and name a row they are not replacing. L-0041, L-0050, L-0085, L-0086, L-0087, L-0088 and L-0089 start with an id plus a note that the old row is not edited.

`check` (lines 54-83) does not read `supersedes`. A future typo would still print 0 problems. Nothing to renumber today. A later Builder card can make `check` require each cited id to exist and to sit earlier. That card is optional. It is not this report.

Two hypothesis strings are shared, on purpose, and both rows stay:

- L-0072 (PR #66) and L-0073 (PR #67).
- L-0084 and L-0090. L-0090's result says the row supersedes nothing. Hash of L-0090 is `21ffd8047f119f63c564b2cb5af931a737386b477c3bace12239dbfb90f56da2`.

`LEDGER.md` has 93 table rows, 93 headings, and 15 "Supersedes:" lines, matching the jsonl.

## 5. Order of work for the Ledger Keeper

1. Do not merge a colliding `entries.jsonl`. Re-add wanted rows with `buildlog.py add` so the tool sets `id`, `prev_hash` and `hash`.
2. While #132 is open and still chained to L-0093, L-0094 is taken. Add other rows after it merges, or re-add #132's body if you append something first.
3. Add once: the #95 FAILED row, the #94 FAILED row, #129's mmap row (when that PR is accepted), #87, #88, #72, #73, and #59's importer row when that branch comes onto master. Use the #110 draft for the digest-check record, not the older copies in #93 and #99. Decide the #99 card note and the #93 early smoke draft against L-0091 and L-0092 before adding them.
4. Add the three verdict drafts in the README's order (#11, then #9, then #10), then delete the drafts and the README in that PR. Leave the verdict field INCONCLUSIVE.
5. On each of those merges, compare the new chain to the previous master tip (section 3). Green `check` alone does not prove the tip is still there.
6. Leave `buildlog.py` for a Builder card. This report does not change it.

## 6. What this report did not do

- Did not edit `entries.jsonl`, `LEDGER.md`, the drafts, `QUEUE.md`, the allowlist, or `PINNED_HARNESS_SHA`.
- Did not add an L-number. The tool assigns the next id at `add` time. Today's tip is L-0093. #132 already holds a valid L-0094 on top of it.
- Did not merge, force-push, or tag.
- Did not read `riskgate-103-5c1ab57e.md`. It is not in the repo. The 81-entry result above is this run's reproduction on commit `69207027`, not a quote from that file.
- Did not run anything on the laptop.

Machine for the commands in this report: the cloud Linux checkout of `6ab91f7e`. Dataset: the ledger file itself (blob `6ad317e5`) and the PR head files listed above.
