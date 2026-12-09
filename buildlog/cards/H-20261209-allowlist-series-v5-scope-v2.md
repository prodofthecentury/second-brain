# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-allowlist-series-v5-scope-v2
- Author bot: Cursor cloud agent (prepared for gork; Risk-Gate item: allowlist widening, needs Red-team Risk Gate and Brain Overseer; this card never merges anything)
- Area: process
- Replaces: closed PR #100 (branch cursor/allowlist-series-v5-scope-660b, card H-20261209-allowlist-series-v5-scope), which gork closed unmerged after the Brain Overseer FAILED it in round 1 at 15b6df2a: an addendum was added to the committed card after the code, overriding its frozen gates, and the tree then edited lines 74 and 88 in place. This card freezes the in-place edit as its gate from the start. Review of this replacement is round 2 and FINAL. Branch #100 is not touched.
- Prior attempts checked: on origin/master `eee6037fd2b4110ef4c474265e4162fa2154782e`, `python3 buildlog/tools/buildlog.py check` (75 entries, 0 problems); `search allowlist` (relevant: L-0069 freezes allowlist lines 1-69 byte-identical; lines 74 and 88 are outside that range; L-0031/L-0032, no allowlist widening inside a queue PR); `search series-claim-reads` (0 hits). Dead-ends: DE-15, DE-17. Read PR #96's QUEUE text for Q-044 to Q-049 ("Hard prerequisite: both `series-claim-reads` scopes on origin/master name Q-0NN").

## 1. Hypothesis (one sentence)
If the text ` and Q-044 to Q-049` is inserted in place into `buildlog/loop-allowlist.txt` line 74 (the `series-claim-reads` block header) and line 88 (the `series-claim-reads for Codex` block header), right after `Q-032 to Q-037`, then both read-only claim-guard scopes name Q-044 to Q-049 (PR #96's hard prerequisite), and no command, argument, flag, branch, refspec or network target gains any permission beyond the same six reads.

## 2. Gates (fixed now; cannot be changed after this card is committed; no addendum will be added to this card)
- Hard: exactly 2 lines change, both in place: line 74 and line 88. `git diff origin/master -- buildlog/loop-allowlist.txt` shows 2 removed and 2 added lines, at 74 and 88 only. The file stays 96 lines.
- Hard: the only change on each line is the inserted text ` and Q-044 to Q-049` (leading space, 19 bytes). Line 74 goes from `... series tasks Q-032 to Q-037, and to Q-043 if ...` to `... series tasks Q-032 to Q-037 and Q-044 to Q-049, and to Q-043 if ...`. Line 88 goes from `... block: Q-032 to Q-037, and Q-043 if ...` to `... block: Q-032 to Q-037 and Q-044 to Q-049, and Q-043 if ...`. Check: `diff <(git show origin/master:buildlog/loop-allowlist.txt) <(sed 's/ and Q-044 to Q-049//' buildlog/loop-allowlist.txt)` prints nothing and exits 0; `grep -c ' and Q-044 to Q-049' buildlog/loop-allowlist.txt` prints 2 (master: 0).
- Hard: no other allowlist line changes. The six command lines (76-78, 90-92) stay byte-identical to master.
- Hard: line 95 still fails closed and is unchanged. Line 95 is the Codex block's fail-closed rule: `Fail closed, like the antigravity block's line 81: if any of the three codex read commands fails or is refused (exit code rc != 0, including git ls-remote), or git show finds no STATUS.md, the series task writes STATUS BLOCKED precondition: claim state unreadable and stops with no run. Empty git ls-remote output counts as no Codex claims ONLY when rc == 0; ...`. Check: `sed -n 95p buildlog/loop-allowlist.txt | sha256sum` equals master's `74bb36d2093aa79476d39991228539909a8e77e50bd6f9d22184510cdbe7b4fa`, and line 95 still begins `  Fail closed, like the antigravity block's line 81`. Because line 88 now names Q-044 to Q-049 in the same block, line 95's fail-closed rule covers those ids too; nothing weakens it.
- Hard: `git diff --stat origin/master` lists only this card and `buildlog/loop-allowlist.txt`. No QUEUE, ledger, HALT, gate, harness, scripts, sealed-data or `.github` change.
- Hard: this PR merges BEFORE #96, and only through gork on an Overseer WORKED for its exact head sha plus no Risk Gate STOP (Red-team 37b9b8cf). The author never merges.
- Measure: the checks above plus `python3 buildlog/tools/buildlog.py check` exits 0; CI green on the head sha. Laptop run: NOT MEASURED (n=0; this proves only what the text permits, not that a runner obeys it; enforcement stays UNVERIFIED per AGENTS.md section 6).

## 3. Smallest change that tests it
Commit 1: this card alone. Commit 2: the 2-line in-place edit to `buildlog/loop-allowlist.txt`, nothing else. Two files, 2 changed lines in the allowlist. The card is never edited after commit 1; any later note goes in a new file.

## 4. How it could fool us
A hidden edit elsewhere in the file (the `sed`-reversal `diff` against master catches any byte outside the two insertions). A one-byte change to a command line or to line 95 (same `diff`, plus the line-95 sha256). Merging #96 first would leave Q-044 BLOCKED "not on allowlist" (fails closed, not open). Q-044 to Q-049 do not exist on master until #96 merges, so the scope names ids that are inert until then. Named residual: lines 83 and 88 still say "every line above is unchanged"; they describe what those appends did when they landed (#81/#83) and are left as written to keep the diff to the two scope insertions.

## 5. Kill condition
This is round 2 and FINAL. If the Overseer FAILs it, stop, log FAILED, and do not retry without a new card and an Overseer ruling.
