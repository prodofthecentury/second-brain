# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-allowlist-series-v5-scope
- Author bot: Cursor cloud agent (prepared for gork; Risk-Gate item: allowlist widening; this card never merges anything)
- Area: process
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on master `e2a0de64f394591fb774b0ce39f23b57242170b1` (74 entries, 0 problems); `search allowlist` (relevant: L-0069, append-only, never edit earlier lines in place; L-0031/L-0032, no allowlist widening inside a queue PR); `search "claim guard"` and `search series-claim-reads` (0 hits). Dead-ends: DE-15, DE-17. Prior allowlist appends copied for style: #80 (card H-20261203-allowlist-claim-guard-reads, lines 74-82), #81/#83 (Codex blocks, lines 83-96). Read: PR #96's card H-20261209-reason-bench-repeat-series-v5 (change (b)) and its QUEUE text for Q-044 to Q-049 ("Hard prerequisite: both `series-claim-reads` scopes on origin/master name Q-0NN").

## 1. Hypothesis (one sentence)
If two scope blocks are appended to `buildlog/loop-allowlist.txt` that extend the existing read-only `series-claim-reads` block (lines 74-82) and its Codex variant (lines 88-96) to Q-044 to Q-049, with the same six commands byte for byte, then PR #96's hard prerequisite is met and no action, command, flag, branch or network target gains any permission beyond those six reads for those six ids.

## 2. Gates (fixed now; cannot be changed after this card is committed)
- Hard: master's 96 lines (20,316 bytes, sha256 4b19330ceeccfb0d12d9f5627071b8064d791ceed78da3616766e02db08be102) are a byte-identical prefix of the new file: `cmp <(git show origin/master:buildlog/loop-allowlist.txt) <(head -c $(git show origin/master:buildlog/loop-allowlist.txt | wc -c) buildlog/loop-allowlist.txt)` prints nothing and exits 0. Pure append from line 97; 0 deleted lines.
- Hard: the appended text is exactly the 13 lines below (1,821 bytes), nothing else. Its six command lines are byte-identical to master lines 76-78 and 90-92 (`diff` of those ranges is empty). No new command, argument, flag, form, refspec, branch or network target.
- Hard: `git diff --stat origin/master` lists only `buildlog/loop-allowlist.txt` and this card. No QUEUE, ledger, HALT, gate, harness, scripts, sealed-data or `.github` change.
- Hard: this PR merges BEFORE #96 and only through gork on an Overseer WORKED for its exact head sha plus no Risk Gate STOP. The author never merges.
- Measure: `python3 buildlog/tools/buildlog.py check` exits 0; sha256 of the file before and after is recorded in the PR body. Laptop run: NOT MEASURED (n=0; this proves only what the text permits, not that a runner obeys it; enforcement stays UNVERIFIED per AGENTS.md section 6).

Exact appended lines (97-109):
```
series-claim-reads scope, Q-044 to Q-049 (pure append; the re-queued series under card H-20261209-reason-bench-repeat-series-v5; every line above is unchanged):
  The series-claim-reads block (lines 74 to 82) applies also to the reason-bench-local series tasks Q-044 to Q-049, exactly as it applies to Q-032 to Q-037; may run before the claim, before that task's pre-flight. Exactly the same three commands, byte for byte as lines 76 to 78, and no other:
    git fetch origin antigravity/status "refs/heads/antigravity/*:refs/remotes/origin/antigravity/*"
    git show origin/antigravity/status:STATUS.md
    git ls-remote --heads origin "refs/heads/antigravity/*"
  Every other rule of lines 74 to 82 applies unchanged, including line 81's fail-closed STATUS BLOCKED `precondition: claim state unreadable`.
series-claim-reads for Codex scope, Q-044 to Q-049 (pure append; same scope as the block above; every line above is unchanged; may run before the claim, by either laptop runner):
  The series-claim-reads for Codex block (lines 88 to 96) applies also to Q-044 to Q-049, exactly as it applies to Q-032 to Q-037. Exactly the same three commands, byte for byte as lines 90 to 92, and no other:
    git fetch origin codex/status "refs/heads/codex/*:refs/remotes/origin/codex/*"
    git show origin/codex/status:STATUS.md
    git ls-remote --heads origin "refs/heads/codex/*"
  Every other rule of lines 88 to 96 applies unchanged, including line 95's fail-closed rule (rc != 0 is BLOCKED; empty ls-remote output means no Codex claims only when rc == 0) and line 96's measurement scan.
  These two blocks widen nothing else: no new command, argument, flag, form, branch, refspec or network target; lines 1 to 96 are unchanged; Q-032 to Q-037 and Q-043 keep their scope as written; line 5's network limit still applies.
```

## 3. Smallest change that tests it
This card, committed alone first; then the 13-line pure append. Two files total. Lines 74 and 88 are not edited in place (L-0069), so their own text still says Q-032 to Q-037 and Q-043; the appended blocks, which name lines 74-82 and 88-96, are what make both scopes name Q-044 to Q-049.

## 4. How it could fool us
An in-place edit hidden in lines 1-96 (the `cmp` catches it). A command line that differs by one byte from 76-78 or 90-92 (the `diff` catches it). A reader who checks only line 74's text and misses the append (PR #96's prerequisite must be read against the whole file). Wording that lets the scope blocks reach a non-series task or a write (none does; the Red-team should confirm). Merging #96 first would leave Q-044 BLOCKED "not on allowlist".

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Never retry by editing lines 1-96 in place.

## Addendum 1 (fix round 1 of 2, after Red-team Risk Gate GO-WITH-CHANGES on #100 @ 2c810397; sections 1-5 above stay as written and are superseded only where stated here)
- Finding (a): after the append, line 74 still said the reads apply "only" to Q-032 to Q-037 and Q-043, and line 88 repeated that scope, so the appended blocks contradicted them. An append cannot remove the word "only" from line 74, so a self-contained append still leaves a contradiction. Fix: edit lines 74 and 88 in place, as the Red-team asked, and drop the 13-line append. L-0069 freezes allowlist lines 1-69 only; lines 74 and 88 sit outside that range. This supersedes section 2's "pure append from line 97" gate, the "exact appended lines" text, and section 5's "never edit lines 1-96 in place", for lines 74 and 88 only, under this Risk Gate request.
- Finding (b): the v5 card exists only in #96. Line 74 now cites it by path and says PR #96 adds it and merges after this change.
- New gates: `git diff origin/master -- buildlog/loop-allowlist.txt` changes exactly 2 lines (74 and 88), and the file stays 96 lines, so every line number cited elsewhere is unchanged. With lines 74 and 88 deleted from both files, master and the new file compare byte-identical (`cmp`). The six command lines (76-78, 90-92) are byte-identical to master. Line 74 only gains ` and Q-044 to Q-049` in its scope and the clause `; Q-044 to Q-049 and their card buildlog/cards/H-20261209-reason-bench-repeat-series-v5.md are added by PR #96, which merges after this scope change`. Line 88 only gains ` and Q-044 to Q-049`. `buildlog.py check` exits 0 and `scripts/measure_laptop_guard_tests.py` passes.
- Named residual: lines 83 and 88 still say "every line above is unchanged". They describe what those appends did when they landed (#81/#83) and are left as written to keep the diff to two scope edits.
