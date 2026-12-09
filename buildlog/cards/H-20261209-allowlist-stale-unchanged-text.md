# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-allowlist-stale-unchanged-text
- Author bot: Cursor cloud agent (helper; prepared for gork; Risk-Gate item: allowlist change, text-only, neither widens nor narrows; needs the Red-team Risk Gate (37b9b8cf) and then the Brain Overseer; this card never merges anything)
- Area: process
- Source: the Brain Overseer's residual from #107, named in card H-20261209-allowlist-series-v5-scope-v2 section 4 ("lines 83 and 88 still say 'every line above is unchanged'"), asked for as a new card and PR.
- Prior attempts checked: on origin/master `74a5bb5f1b0e25d85451c92c01cc26549ac1fb8a`, `python3 buildlog/tools/buildlog.py check` (75 entries, 0 problems); `search allowlist` and `search unchanged` (relevant: L-0069 freezes allowlist lines 1-69 byte-identical to 9b8442be; lines 83 and 88 are outside it; L-0031/L-0032, no allowlist widening in a queue PR; nothing covers this text); `search "every line above"`, `search "pure append"`, `search "stale text"`: 0 hits. Dead-ends DE-15 and DE-17: not touched (no queue item, command or vault change).

## 1. Hypothesis (one sentence)
If the phrase `every line above is unchanged` (29 bytes) on `buildlog/loop-allowlist.txt` line 83 and line 88 is replaced in place by `#83 left lines 1 to 82 unchanged` (32 bytes), then both block headers state a fact that is true now and cannot go stale (it describes #83's own diff), and no command, argument, flag, environment variable, branch, refspec, network target or Q-id scope changes.

Why the current text is false: #83 (2d99b03, merge 38ec5c1) appended lines 83-96 to an 82-line file without touching lines 1-82 (`cmp <(git show 38ec5c1^1:buildlog/loop-allowlist.txt) <(git show 38ec5c1:buildlog/loop-allowlist.txt | head -n 82)` exits 0). The only later edit, #107 (1a422b5; `git log --format=%h 38ec5c1..74a5bb5f -- buildlog/loop-allowlist.txt`), changed line 74 in place (above both headers) and line 88 itself. #81 was closed unmerged; its text landed through #83, so #83 is the PR to cite.

Exact edits (nothing else on either line changes):
- Line 83 now: `codex runner (pure append for the second laptop runner, Codex; owner request 3 Dec 2026; every line above is unchanged):`
- Line 83 new: `codex runner (pure append for the second laptop runner, Codex; owner request 3 Dec 2026; #83 left lines 1 to 82 unchanged):`
- Line 88 now: `series-claim-reads for Codex (pure append; #81 fix after #79; every line above is unchanged; same scope as the series-claim-reads block: Q-032 to Q-037 and Q-044 to Q-049, and Q-043 if a reviewed PR later unblocks it; may run before the claim, by either laptop runner):`
- Line 88 new: `series-claim-reads for Codex (pure append; #81 fix after #79; #83 left lines 1 to 82 unchanged; same scope as the series-claim-reads block: Q-032 to Q-037 and Q-044 to Q-049, and Q-043 if a reviewed PR later unblocks it; may run before the claim, by either laptop runner):`

## 2. Gates (fixed now; cannot be changed after this card is committed; no addendum to this card)
With `F=buildlog/loop-allowlist.txt` and `BASE=$(git merge-base HEAD origin/master)` (74a5bb5f when written):
- Hard, 2 lines only: `git diff --numstat $BASE -- $F` prints `2 2` (tab-separated) for $F; `git diff -U0 $BASE -- $F | grep '^@@'` prints exactly `@@ -83 +83 @@` and `@@ -88 +88 @@`; `wc -l < $F` prints 96.
- Hard, reversal diff: `diff <(git show $BASE:$F) <(sed 's/#83 left lines 1 to 82 unchanged/every line above is unchanged/' $F)` prints nothing and exits 0. `grep -c 'every line above is unchanged' $F` prints 0 (BASE: 2, lines 83 and 88 only); `grep -c '#83 left lines 1 to 82 unchanged' $F` prints 2 (BASE: 0).
- Hard, line 95 unchanged: `sed -n 95p $F | sha256sum` equals `74bb36d2093aa79476d39991228539909a8e77e50bd6f9d22184510cdbe7b4fa` (BASE's value) and the line still begins `  Fail closed, like the antigravity block's line 81`.
- Hard, no permission change: by the reversal diff every byte outside the two swapped phrases is BASE's, and neither phrase names a command, argument, flag, environment variable, branch, refspec, network target or Q-id. Lines 1-69 stay byte-identical to 9b8442be (L-0069): `cmp <(git show 9b8442bed940cc7a78937d66702d8e42f4180824:$F | head -n 69) <(head -n 69 $F)` exits 0. Text-only: it neither widens nor narrows.
- Hard, files: `git diff --stat $BASE` lists only this card and $F. No QUEUE, ledger, HALT, gate, harness, pin, scripts, sealed-data or `.github` change.
- Hard, no overlap: after `git fetch origin pull/105/head`, `git merge-tree --write-tree HEAD f7035dcd52f11b7b7ef833b48144c749d21afd11` (open #105's head; it appends lines 97-101) exits 0 with no conflict. Lines 49-50 (the pending bench vault-copy allowlist card's target) are untouched (covered by the reversal diff).
- Measure: the checks above, `python3 buildlog/tools/buildlog.py check` exits 0, CI green on the head sha. Laptop: NOT MEASURED (n=0); this proves what the text says, not that a runner obeys it; enforcement stays UNVERIFIED (AGENTS.md section 6).
- Process: Red-team Risk Gate first, then the Brain Overseer; only gork merges, on an Overseer WORKED for the exact head sha plus no Risk Gate STOP.

## 3. Smallest change that tests it
Commit 1: this card alone. Commit 2: the two in-place phrase swaps in $F, nothing else (2 files, 2 changed lines in $F, +6 bytes). The card is never edited after commit 1; any later note goes in a new file.

## 4. How it could fool us
A hidden byte elsewhere (reversal diff plus the line-95 sha256 catch it). A new present-tense claim that goes stale again: the new phrase is a fact about #83's diff, so later in-place edits cannot falsify it. Losing a rule: the old phrase described the diff, not a permission; line 87 keeps the normative "Every other line of this file ... applies to Codex unchanged", and lines 84-87 and 89-96 are untouched. Checked and left as written: line 82 ("lines 1 to 73 ... are unchanged") is still true (`cmp <(git show 64df796:$F | head -n 73) <(head -n 73 $F)` exits 0; 64df796 is #80's merge); "pure append" on both lines still describes how #83 added them. Open #105's proposed line 97 repeats "every line above is unchanged"; that is #105's text and is not touched here. Merge order: independent of #105 and of the bench vault-copy card; whichever merges second merges master and re-runs its own gates (#105's pinned prefix sha256 4b19330c is already pre-#107).

## 5. Kill condition
At most 2 fix rounds. If a gate still fails after round 2, stop, log FAILED, and write a new card.
