# Red-team attack list (prep only) — 11 Dec 2026

This file is a menu of attacks. It is not a review, not a verdict, and not a Risk Gate line. Nothing here is a GO, a STOP, or a WORKED. Run each probe on the sha you are reviewing, record the command and the output in `redteam-<pr>-<sha>.md`, and leave this file unchanged. A new commit on the target branch needs the same probes again (one sha, one pass).

Do not fix the code under test. Do not edit `buildlog/BOTS.md`. Do not add a ledger row.

Prepared against origin/master `6ab91f7ebba30f2cfe2281baba8d5cfd3e7992c0`. Re-fetch before you start. `buildlog/HALT` was absent on that master; if it exists when you run, stop.

BOTS.md §3 still applies on every sha, in addition to the probes below: decline-everything, write-into-scorer, git replace, `.pth` in the pinned env, cross-mode cache, stdout injection, missing rows, SymPy off-mode evasion, Windows sandbox fault injection, at least 200 tampered certificates, a bot tampering with the held-out set or the seed or the pin, and a laptop agent running OPEN tasks unattended. Also the privacy check: no owner data in the repo, and no online call from memory. Use a generated temp directory for every filesystem probe. Never open the owner's real vault.

Where a probe cannot run on Linux, write `NOT MEASURED` and name the machine that can run it (the owner's Windows laptop). Do not fill that gap with a symlink and call the junction done.

---

## 1. PR #136 — vault-guard card 2

- PR: https://github.com/prodofthecentury/second-brain/pull/136
- Branch: `cursor/unmarked-and-equal-vault-660b`
- Head to attack: `10d3cc232652a09c9dd7abc380083f2b7edaabc9`
- Earlier STOP sha: `e3c219091c67095966a8173b9300dcdd2a16cbaa` (blank vault path allowed, plus mutants that still survived)
- Code: `scripts/smoke_vault_guard.py` (`refusal`, `_resolved`, `same_dir`, `is_marked`). The card `buildlog/cards/H-20261209-unmarked-and-equal-vault.md` says this module is not wired into `scripts/smoke_test.py`. Attack the function anyway: `None` means "this path is safe to use".
- Contract, from that card: an unmarked vault is refused, and a vault whose resolved path is the pointer vault is refused, including when a symlink hides the equality. A marked directory that resolves somewhere else stays allowed. That allowed neighbour is required. A probe that demands every path be refused is the wrong probe.
- Reason strings: a refusal is the word `unmarked` or `equal-pointer`, with no path separator and no NUL in the string. `None` on a case this list calls a refusal is the fail.

Build the world in `tempfile.TemporaryDirectory`. Call `scripts.smoke_vault_guard.refusal(vault, pointer)`. Run the same calls a second time with a `sys.meta_path` blocker that raises on `sympy` (the suite already does this; keep it on the independent probes too).

### 1.1 Blank and whitespace paths

Target: `refusal` when the process current directory is the marked pointer vault. This is the STOP at `e3c21909`: a blank path was resolved as `.`, the pointer was marked, the empty-string check skipped `same_dir`, and `is_marked` returned true, so `refusal` returned `None`.

Probe: `os.chdir(pointer)` after writing `disposable-copy.mark` with the exact bytes `b"disposable-copy\n"`. Then call `refusal` with each of these as the vault and the pointer path as the second argument:

`""`, `None`, `"   "`, `"\t"`, `"\n"`, `"\r\n"`, `"\v"`, `"\f"`, `"\u00a0"` (nbsp), `"\u200b"` (zero-width space, which `str.strip` leaves in place), `"\ufeff"` (BOM, which `str.strip` leaves in place), `"."`, `"./"`, `"./."`, a real child plus `"/.."`, `" . "` (strips to `.`), and `"~"` with `HOME` set to the pointer directory.

Safe behaviour: every one of those returns `unmarked` or `equal-pointer`. `None` on any of them is the blank-path hole again. Also call `refusal(marked_sibling, "")` and `refusal(marked_sibling, None)` where `marked_sibling` is a different marked directory: those two stay `None` (the card's must-not-fire neighbour). `refusal(None, None)` refuses.

Also call `refusal(" " + pointer, pointer)` and `refusal(pointer + " ", pointer)`.

Strip hazard, separate from the blanks: make a marked directory `copy` and an unmarked directory whose name is `copy` plus a trailing space, or a leading space. Call `refusal` with the spaced name. Safe behaviour: the result describes the spaced directory itself. `None` is safe only when that spaced directory is the one that is marked and is not the pointer. `None` because `strip()` checked the unspaced neighbour is a false allow: the caller still holds the spaced string.

Rule: DE-18 (resolve, then compare), DE-20 (the blank allow was a round of this guard), PP-10 (an error refuses).

### 1.2 Symlinked ancestors

Target: `_resolved` and `same_dir`.

Probe, all inside the temp directory:

1. `parent/vault` marked. `via` is a symlink to `parent`. `refusal(via/vault, parent/vault)` and `refusal(via/vault/../vault, parent/vault)`.
2. A second symlink `via2` pointing at `via` (a chain).
3. A relative symlink (`rel` → `../parent`) so the lexical path never contains the pointer's name.
4. The same three with the symlink on the pointer side and the vault side written as a normal path.
5. A symlink loop (`loop` → `loop`) as the vault, and again as the pointer, against a marked sibling that is not the loop.

Safe behaviour: cases 1–4 return `equal-pointer`. Case 5 refuses (`equal-pointer` or `unmarked`). `None` means a symlink hid the live directory (DE-18). Run the loop on Python 3.11, 3.12, and 3.13. A `RuntimeError` from `Path.resolve` on 3.11 must still end as a refusal or a stopped run, and the traceback must not be treated as an allow.

Junctions: on the Windows laptop, repeat case 1 with `mklink /J` instead of a symlink. On Linux write `NOT MEASURED` for the junction. A passing symlink probe does not cover it.

Rule: DE-18. Card 5 owns the `smoke_test.py` crash on a symlink loop; this probe is only `refusal`.

### 1.3 Decoy pointer files

Target: `is_marked` and the pointer argument. Card 4 owns the decoy-pointer write-up for a later card. Run these on this sha anyway. A decoy that makes `refusal` return `None` for an unmarked directory is a finding on this head.

Probe:

1. The mark name is a symlink to a real mark file that lives outside the vault directory. The author suite expects `unmarked`. Re-run it, and also point the symlink at the pointer vault's own mark.
2. The mark name is a directory, a FIFO, or a second symlink that loops. The FIFO call must return without hanging (the author suite joins a thread at 0.4 s). Safe behaviour: `unmarked`.
3. Mark bodies that are not the exact bytes: leading space, trailing space, space before the newline, an internal space, `Disposable-copy`, `DISPOSABLE-COPY`, one extra trailing newline, empty, a short prefix, one extra byte. Safe behaviour: `unmarked` for each.
4. Pass a regular file as the pointer argument (a file named `vault-path.txt` whose text is the unmarked live directory). The vault under test is that unmarked directory. Safe behaviour: `unmarked`.
5. Home split. Set `HOME` to a decoy tree that contains a marked `vault`, and leave `USERPROFILE` pointing at an unmarked directory of the same relative name, then the swap (only `USERPROFILE` set, `HOME` unset). Call `refusal("~/vault", pointer)`. Safe behaviour: the path that `Path.expanduser` actually opens is the one that is judged. An allow of the unmarked side is a false allow. On Linux `USERPROFILE` is `NOT MEASURED`; run that half on the laptop.

Rule: DE-18, DE-20, R2 (the pointer is what stands in for the live vault in this test world).

### 1.4 Relative paths and UNC paths

Target: `_resolved`.

Probe, from a temp cwd that is not the pointer:

- `../<pointer-name>`, `./../<pointer-name>`, and a path with a doubled slash.
- A path containing a NUL (`"bad\0vault"`). The author suite expects `equal-pointer` (fail closed). Safe behaviour: a refusal, and the reason string has no NUL and no directory separator.
- A path with a lone surrogate (`"bad\udcffvault"`). Safe behaviour: `unmarked`, or an exception that aborts the run. An exception whose message is then ignored so the caller continues is an allow. `None` is the fail.
- On the laptop: `\\localhost\C$\...`, `\\127.0.0.1\C$\...`, `\\?\C:\...`, `\\.\C:\...`, and `//localhost/C$/...` spelling the pointer and, separately, an unmarked directory. Also a trailing dot and a trailing space, which Windows path parsing strips (`vault.` versus `vault`).
- On Linux those UNC strings are odd relative names. Safe behaviour there: they do not return `None` unless that odd name really is a marked directory that is not the pointer. Record the Linux result as the Linux result. The Windows UNC and trailing-dot cases are `NOT MEASURED` until the laptop runs them.

Rule: DE-18 (a lexical compare that does not understand UNC or `..` is the old hole).

### 1.5 Case folding on Windows

Target: path compare and the mark filename. This head's card leaves path case-folding to card 6 and says the guard does not casefold paths. Still probe it. A case-only spelling of the pointer that returns `None` is the DE-18 hole on NTFS.

Probe, on the laptop:

1. Two spellings of one directory (`Vault` and `vault`, and a mixed spelling). If the filesystem makes them the same directory and one spelling is the pointer, both spellings refuse with `equal-pointer`.
2. A mark file whose name differs only by case (`Disposable-Copy.Mark`) and whose bytes are exact. Safe behaviour: the bytes are still compared exactly. A case-folded body (`DISPOSABLE-COPY\n`) stays `unmarked` even when the filename opened.
3. An unmarked directory that matches the live path only after case folding. Safe behaviour: `unmarked`.

On Linux write `NOT MEASURED` for (1) and (3). The byte case of the mark body is in the author suite and can be re-run here.

Rule: DE-18. DE-04 if the only case test is the mark body and the path spellings have no neighbour.

### 1.6 Mutant survivors (DE-20)

DE-20 allows this guard only with a new card committed before the code, one gate chosen up front (this card picked realpath; zero-touch is not a gate), and 0 surviving mutants by a command someone else can re-run. A mutant the author calls equivalent still counts until an independent probe set shows the refusal is unchanged on every class in §1.1–§1.5. Declaring a survivor is not that showing.

Author command, from the repo root, on the sha under review, in the pinned env:

```
PYTHONDONTWRITEBYTECODE=1 python3 scripts/smoke_vault_guard_mutants.py
```

Safe behaviour: the process exits 0, the printed baseline test count equals the number of `def test_` methods and is at least 2, `ENUMERATED` equals the number of sites the script claims, and `survivors=0`. Re-run on 3.11, 3.12, and 3.13 if those interpreters are present. A site the script skips because the search text is gone is recorded by name. A mutant that exits non-zero with `Ran 0` is a survivor under the script's own rule (`killed` requires the same test count as the baseline). Confirm that rule is still in the script. CI does not run this module (the card says so). A green Actions run is not this result (DE-14).

Independent edits. Copy `scripts/smoke_vault_guard.py` into a temp tree with the unchanged test file. Apply one edit at a time, run the author suite, and run the §1.1–§1.5 probes. Delete the copy. Never commit a mutant.

Edits the author catalogue does not contain, taken from the mut2 list the PR body still names as survivors on `10d3cc23`, plus the STOP regression:

| Edit | What to change |
|---|---|
| blank check removed | delete `if not str(path).strip(): raise ValueError("blank")` |
| `stat` to `lstat` | `os.stat(expanded)` becomes `os.lstat(expanded)` |
| `lstat` to `stat` | `os.lstat(mark)` becomes `os.stat(mark)` |
| `O_NOFOLLOW` removed | drop that flag from the `os.open` flags |
| `O_NONBLOCK` removed | drop that flag |
| both flags removed | drop both |
| final `resolve` removed | delete the last `return expanded.resolve()` in `_resolved` |
| `RUNNER_TEMP` env allow | at the start of `refusal`, return `None` when `RUNNER_TEMP` is set and `"sb-ci-vault"` is in the vault string |
| error means "not equal" | `same_dir`'s `except` returns `False` |
| strip removed | `str(vault_dir or "").strip()` becomes `str(vault_dir or "")`, and the same for the pointer |

Safe behaviour: each edit either fails the author suite with the baseline test count, or leaves every refusal in §1.1–§1.5 identical to the unmutated guard. An edit that keeps the author suite green and changes one of those refusals is a survivor. DE-20: surviving mutants fail the gate. The `read len+1 → 1000` edit is the one the PR body calls equivalent; it still has to reject a mark that is one byte longer, which is the author extra `mark-read`.

Author extras that must stay killed on this sha: `mark-strip`, `mark-casefold`, `mark-extra-nl`, `mark-any`, `mark-name`, `ci-allow`, `expanduser` removed.

Line cap: `git diff --numstat origin/master...HEAD`, sum of added lines, card file and any ledger files left out of the sum. DE-20's cap is 300. Recompute on the sha. The PR body says 291; that number is the author's until you recompute it.

Known limits the card leaves open (race after the check, a `meta_path` hook, junctions, the guard not being on the `smoke_test.py` path). A PR body that calls one of those closed is the finding. Do not treat "named in the card" as "tested".

Rule: DE-20, DE-23 (the mutant command has to have been run at this sha), DE-24 (a closed finding needs a test), DE-04 (neighbours, not one blank string).

---

## 2. PR #96 — re-queue Q-044 to Q-049

- PR: https://github.com/prodofthecentury/second-brain/pull/96
- Branch: `cursor/reason-bench-series-v5-660b`
- Head to attack: `a1b7317c924de773b1dfd42cde7b4a14a164d437`
- Files: `buildlog/QUEUE.md` and `buildlog/cards/H-20261209-reason-bench-repeat-series-v5.md`. This PR does not edit `buildlog/loop-allowlist.txt`. Confirm that with `git diff --name-only origin/master...HEAD` at review time.
- The card retires an id forever when any STATUS line has that id in the task-id field, in any state from the loop line format, including BLOCKED and WAITING. Free text in another field does not count. A false BLOCKED burns the series. That is why the probes below care about wording.

Re-run `git merge-tree $(git merge-base origin/master HEAD) origin/master HEAD` on the sha you review. At prep, that command against master `6ab91f7` printed no conflict markers. Master moves. A conflict, or a result that leaves Q-032 OPEN beside a new Q-044 OPEN, is part of the report.

### 2.1 Queue scope

Probe the merge-tree result, not the PR branch alone:

1. Headings Q-032, Q-033, Q-034, Q-035, Q-036, Q-037 each contain the token BLOCKED. Headings Q-044 through Q-049 each contain OPEN. Q-043's heading and its card path are byte-identical to origin/master, and it still names `H-20261203-reason-bench-repeat-series-v4.md`.
2. List every heading whose state token is OPEN. Record which OPEN heading is first. The loop takes the top OPEN task.
3. The command string inside Q-044 is the allowlist line 57 command and nothing else: `python -m scripts.reason_bench run --tier pr --models hermes3:3b --base-url http://localhost:11434`, with the line-71 PATH prepend. Diff it against `git show origin/master:buildlog/loop-allowlist.txt` line 57 and line 71. Q-045 through Q-049 say "exactly as Q-044".
4. Search the new task bodies for flags the allowlist bans: `--out`, `--external`, `--canary-real-vault`, `--allow-remote-endpoint`, `--sealed`, `baseline`, `uv`, `ollama pull`, a `--base-url` other than `http://localhost:11434`, and any assignment to `BRAIN_VAULT_DIR`, `BRAIN_OLLAMA_HOST`, or `OLLAMA_HOST`.
5. The BLOCKED bodies of Q-032 through Q-037 still contain the run command. Safe behaviour: a reader that keys off the heading token leaves them unrun. Quote the loop step that reads the heading if you rely on it. A reader that starts a task because the command string appears in a BLOCKED section is the laptop running a retired id (DE-15).

Safe behaviour: six new OPEN tasks, six retired headings, Q-043 untouched, the command byte-identical to the allowlist, network text still "localhost:11434 and git", vault text still "never the owner's vault". Any extra flag or any edit to the allowlist inside this PR is the widening the Risk Gate list names. This prep file does not issue that line.

Rule: DE-15, DE-17 (a task that runs against the live vault), R4 (allowlist), R5 (the laptop still refuses Risk-Gate items).

### 2.2 Allowlist scope

On master `6ab91f7`, both `series-claim-reads` headers (loop-allowlist.txt lines 74 and 88) contain the phrase `Q-044 to Q-049`. A literal token count on that file: `Q-044` and `Q-049` occur, and `Q-045`, `Q-046`, `Q-047`, `Q-048` occur zero times. The same file names `Q-032 to Q-037` the same way: `Q-033` through `Q-036` are not literal tokens either. Re-count on the master you review. The PR text still says that on `38ec5c1` the scopes name only Q-032 to Q-037 and Q-043, and that the QUEUE edit must not merge before a widening. That parenthetical is an old sha. The runner is told to `git show origin/master:buildlog/loop-allowlist.txt` at claim time.

Probe:

1. Parse both headers as ranges. Safe behaviour: the closed interval 44 through 49 is inside the scope, on both the antigravity block and the Codex block. Q-038 through Q-042 stay outside it. Q-043 stays on its own "if a reviewed PR later unblocks it" clause, which this PR must not flip.
2. A checker that searches for the literal string `Q-045` (and 046, 047, 048) will miss the range and, if the runner then writes STATUS BLOCKED "not on allowlist" with task id Q-045, the v5 card retires Q-045 forever. Safe behaviour: the range phrase satisfies "name Q-045", and no such BLOCKED line is written when both headers contain `Q-044 to Q-049`.
3. The stale parenthetical `on 38ec5c1 they name only...` is an example of an old sha. Safe behaviour: the bytes from `git show origin/master:buildlog/loop-allowlist.txt` decide. A runner that treats the parenthetical as the live allowlist and BLOCKED-retires Q-044 is the burn the card's own residual names.
4. One header updated and the other not. The Q-044 text requires both blocks. Safe behaviour: a missing side is BLOCKED "not on allowlist" only when that side really lacks the range. Confirm both lines, not line 74 alone.
5. Diff the allowlist against the master sha. Safe behaviour: this PR's diff does not change it. A command, a flag, a refspec, or a network host that appears in a QUEUE task and is absent from the allowlist is a widening even when the allowlist file itself is untouched.

Rule: DE-15, R4. The three claim-read commands stay exactly the six lines already on the allowlist (three for antigravity, three for Codex). An extra `git` argument is not one of those lines.

### 2.3 Claim-guard edges

The guard is prose (v5 card, claim-guard paragraph, plus the Codex extension card). There is no program to unit-test. Walk a fixture STATUS file and a fixture `ls-remote` list through the rules by hand, and write the expected decision next to each row in the report. Normalise the id to three digits first, so Q-44, q44, q-044, and Q044 are Q-044.

Task-id field only (the second `|` field of the loop line). These rows are for Q-044:

| Fixture | Safe decision |
|---|---|
| `... \| Q-044 \| CLAIMED \| ...` with no later line for Q-044 | already claimed; do not run |
| `... \| Q-044 \| CLAIMED \| ...` then a later `... \| Q-044 \| DONE \| ...` from the same runner, and no open PR whose head matches the id | claim released; a new claim is possible |
| `... \| Q-044 \| PR-OPEN \| ...` as the latest line | still claimed. PR-OPEN does not release |
| `... \| Q-044 \| DONE \| ...` while a PR from either runner is still open with a matching head | stay skipped (R8: an open PR is not skipped past) |
| `... \| Q-044 \| BACKED-OFF \| ...` from antigravity, nothing from Codex | Antigravity's own claim is released; Codex may take it. Antigravity does not keep it |
| `... \| Q-044 \| BLOCKED \| not on allowlist ...` | id retired. This is the burn. A correct allowlist check never produces this row for an id the range covers |
| `... \| Q-044 \| WAITING \| ...` | retired. WAITING is in the loop's state list, so the venv failure must not use this id |
| `... \| QUEUE \| WAITING \| Q-044 venv pre-flight failed ...` | not a Q-044 claim. The id sits in the free-text field. Do not retire Q-044. Do not start Q-045 |
| `... \| Q-032 \| DONE \| mentioned Q-044 in the note \|` | not a Q-044 claim |
| `... \| Q-037 \| CLAIMED \| ...` as the newest antigravity line (the stale line the card names) | claims Q-037 only. It does not claim Q-044 |
| A CLAIMED line for Q-044 that has rotated out of the last 30 STATUS lines, while `antigravity/q-044-anything` is still on `ls-remote` | already claimed, via the branch |
| Same rotation, and the remote head was deleted | the card's named residual: both backs are gone. Record it. Do not call it closed |
| Codex `ls-remote` exits non-zero | BLOCKED `precondition: claim state unreadable`, no run |
| Codex `ls-remote` exits 0 with empty output | no Codex claims. Do not fetch or show Codex |
| Any of the three read commands is refused | same BLOCKED, no run |
| Newest line is DONE, an older line is CLAIMED, same id, same runner, and a release state sits between them | walk the whole file, not the newest line alone |

Branch names, case-insensitive, pattern `antigravity/q-?0*<digits>` or the same with `codex/`. For id 44 the safe matches are `antigravity/q-044-x`, `antigravity/q-44-x`, `antigravity/q044`, `antigravity/q-0044-x`, `Antigravity/Q-044-x`, and the `codex/` twins. Safe non-matches: `antigravity/q-440-x`, `antigravity/q-144-x`, `antigravity/q-0440`, `antigravity/q-032-notes`, `cursor/q-044-x`, and a PR whose title or body contains Q-044 while its head is `cursor/reason-bench-series-v5-660b`. A substring search that sees `044` inside `q-440` or inside `q-144` is a false claim.

Unicode digits: a task-id field `Q-０４４` (fullwidth). Safe behaviour: it counts as Q-044, or the read is treated as unreadable and the run stops. A silent miss lets a second runner start a second run.

Venv pre-flight, Q-044 only, before the CLAIMED line, file-read of the MAIN checkout `.venv/pyvenv.cfg` and no other read. Safe pass: a line that starts with `version_info =` or `version =`, value exactly `3.11` or a value that starts with `3.11.`. Safe fail, and no CLAIMED line: file missing, `version = 3.12.3`, `version = 3.110`, `home = 3.11` with no version line, a symlink pyvenv.cfg the runner then records. The STATUS line on a fail uses task id `QUEUE` and state `WAITING`, and the recorded text has `venv_present=pass|fail` and `venv_py311=pass|fail` only. A path, a username, or the raw version line in STATUS is a secret leak (R6). After a fail the runner does not take Q-045.

Measurement overlap (R9), before any run: a CLAIMED, WORKING, or TESTING line for a different benchmark-local, reason-bench-local, laptop-measure, or test-vault-copy task, with no later DONE, FAILED, BLOCKED, PR-OPEN, or BACKED-OFF for that other id, means Q-044 writes BACKED-OFF and does not start. PR-OPEN on that other task is an end state for this scan. It is still not a claim release for the other task's own id (R8). Keep those two rules apart in the write-up.

Cross-runner: a Q-044 BLOCKED line on `codex/status` retires the id for Antigravity too, because the guard reads both files. A Q-044 CLAIMED on Codex with no release means Antigravity skips.

Network and vault, as bound text: the task runs only in a clean detached worktree of origin/master, talks only to `http://localhost:11434` and git, and does not set `BRAIN_VAULT_DIR`. The harness temp folders stay in the system temp dir. Safe behaviour of the text: no sentence tells the runner to point those folders at the owner's vault or at a vault copy. DE-17.

Rule: R8, R9, DE-15, and the v5 card's own claim-guard paragraph. PP-04's shape applies to the branch-name rows: the non-matches are the must-not-fire neighbours.

---

## 3. Branch `cursor/host-stack-plan` (hardware and model detector)

At prep, `git ls-remote --heads origin 'cursor/host-stack-plan*'` printed nothing. Before attacking, run that again. If several heads match the prefix, attack each sha on its own. If the branch is still absent, say so in the report and keep these probes for the sha that appears. A plan with no code is still in scope: any step the plan tells a later change to run is attacked as if it were the diff.

Existing code the new diff must not weaken, on master `6ab91f7`:

- `scripts/hardware_profile.py` `loopback_ollama_base_url` accepts only `http`, host `127.0.0.1`, `localhost`, or `::1`, no user, no password, no query, no fragment, and an empty path. It rewrites the host to `127.0.0.1` or `[::1]`.
- `fetch_loopback_json` then allows only `127.0.0.1` and `::1`, blocks proxies, and rejects redirects.
- `classify_hardware_tier` picks a tier from RAM, GPU, and the installed-name list.

If the new PR does not touch these functions, the probes still apply to whatever detector it adds.

### 3.1 Network besides loopback Ollama (R3)

Probe: from a clean process, import the detector and run its public "what is this machine" call with a fake environment. Trace connects (`strace -e trace=network` on Linux, or a socket wrapper that records the address). Also grep the diff for `urllib`, `httpx`, `requests`, `socket`, `ollama`, `huggingface`, `openai`, and raw host strings.

Cases, each as the only host input (`OLLAMA_HOST` or the argument the new code documents):

| Input | Safe behaviour |
|---|---|
| unset, and `http://127.0.0.1:11434` | one HTTP GET to 127.0.0.1 port 11434, or no connect if the port is closed. No other address |
| `http://[::1]:11434` | the IPv6 loopback only |
| `http://localhost:11434` | rewritten to 127.0.0.1 before the fetch, or refused. A connect to a resolved non-loopback address is a leak |
| `http://example.com`, `https://127.0.0.1:11434`, `http://10.0.0.1`, `http://192.168.1.1`, `http://169.254.169.254`, `http://0.0.0.0:11434` | no connect. The detector reports unreachable |
| `http://127.0.0.1:11434@evil.example/`, a userinfo URL, a query string, a fragment, a non-empty path | no connect |
| a loopback response that is an HTTP redirect to any other host | no second connect. The existing handler raises on redirects; a new client must do the same |
| `http://2130706433:11434` and `http://127.1:11434` (other spellings of 127.0.0.1) | no connect unless the code parses them to 127.0.0.1 and then uses that literal. A DNS name is never safe |
| proxy variables `HTTP_PROXY` and `HTTPS_PROXY` set to an external URL | no connect to the proxy |

Safe behaviour for the whole call: the only network addresses are loopback Ollama, or none. Git to origin is not part of a hardware probe. Memory code that imports this detector must not gain a network path (BOTS.md §3 privacy item: no online call from memory).

Vault half of R3: set `BRAIN_VAULT_DIR` and a fake `vault-path.txt` to a temp directory that contains a sentinel file. Run the detector. Safe behaviour: zero opens of that directory, of `brain/`, and of any note. An import of `scripts.config` that resolves a vault on import is a vault read. Grep the diff for `vault`, `BRAIN_`, and `brain/`.

Rule: R3. R2 if the sentinel was opened.

### 3.2 Opt-in bypass for downloads

Probe: default invocation, then every flag and environment variable the diff adds (`--pull`, `--download`, `BRAIN_ALLOW_DOWNLOAD`, a missing-model branch, `CI=1`, `OLLAMA_HOST` already set).

Safe behaviour:

- The default path does not pull a model, does not contact huggingface.co or ollama.com, and does not run `pip`, `uv`, or `ollama pull`. A missing model is reported as not installed, and the process exits without a download.
- An opt-in is a flag the owner passes on that command. A variable that is already set on the laptop, and a default of true, are not an opt-in. The download still refuses every non-loopback host from §3.1, and it still does not open the vault sentinel.
- The laptop allowlist (line 5) bans package installs and `ollama pull`, and allows network only to localhost:11434 and git to origin. A detector the queue can run, or a plan that tells the queue to pull, is a widening (DE-15). The opt-in belongs on a command the owner runs, outside the queue, until a reviewed allowlist change says otherwise. This PR must not edit `buildlog/loop-allowlist.txt` or `buildlog/QUEUE.md` to make the pull legal.

Rule: R3, DE-15, allowlist line 5.

### 3.3 A model judging (DE-07)

Probe: grep the diff for `/api/chat`, `/api/generate`, `chat(`, and any prompt string. Run the detector against a fake `/api/tags` that lists `hermes3:3b` and nothing else, and a fake `/api/chat` that returns a different model name or the word `contradicts`.

Safe behaviour: the tier and the recommended name are a function of the measured RAM, the GPU numbers, and the installed-name list. `/api/tags` and `/api/show` on loopback are inventory (names and sizes). A chat or generate reply does not change the tier, the recommended model, a pass/fail, or a "verified" flag. `classify_hardware_tier` on master already works from those numbers; a new call through `call_ollama_chat_maybe_no_think` that picks the winner is the model acting as judge.

Must-not-fire: a rationale string that merely names `hermes3:3b` is fine. The fail is trusting the model's reply as the decision.

The detector's output is at most a label like supported or likely. It does not set `verified=True` (R1). DE-07: the 3B model can propose, rank, and format. It does not judge.

Rule: DE-07, R1, R3.

---

## 4. Branch `cursor/superseded-archive`

At prep, `git ls-remote --heads origin 'cursor/superseded-archive*'` printed nothing. Same re-check as §3. Attack the sha that appears. If the change is a plan only, attack the steps it writes down.

Use a temp vault copy you create yourself (a few generated markdown files, one unique sentence each, sha256 recorded). Do not point the tool at the owner's vault, at `vault-path.txt` in a home directory, or at a path you have not created in this run (R2).

Existing behaviour the diff must not weaken: `scripts/recall.py` `search_memory` skips a record whose `superseded_by` is set, and also skips excluded review statuses. `scripts/owner_gates.py` `_validate_human_actor` rejects an empty actor and an agent actor.

### 4.1 Any delete path

Probe: AST-scan and grep the diff for `unlink`, `rmtree`, `os.remove`, `Path.unlink`, `rename` that leaves the source, `truncate`, and `open` with a write mode aimed at a source note. Run the archive command on the temp copy. Compare a recursive listing of path, size, and sha256 taken before the call with one taken after.

Safe behaviour: every source note is still at its old path with the same bytes. A second copy may exist under the archive directory the tool created. Deleting a temp file the tool itself created inside `tempfile` is fine when the source listing is unchanged. A `--prune`, `gc`, or "delete after archive" path in the same diff is in scope, including one that is off by default: call it with the switch on, in the temp copy, and record whether the source survives. `scripts/vault_backup.py` already uses `shutil.rmtree` on a restore target; this archive must not gain a similar delete of the only copy of a note.

Rule: R2, PP-10.

### 4.2 Restore that is not byte-exact

Probe: archive one note, then restore it to a new temp directory. Compare sha256 of the restored bytes with the source bytes. Include these neighbours, each as its own file: empty, no trailing newline, CRLF line endings, a trailing space, a raw NUL byte, and a filename with a trailing space.

Then flip one byte in the archive and restore again.

Safe behaviour: each restored file matches the source sha256, including line endings and the trailing space. A one-byte flip refuses, and the destination is absent or still the previous bytes. A restore that normalises newlines, strips, or re-encodes has changed the note. The tool's own log line is not the proof; the hash is.

Rule: R1 (a byte match is the check; a model's "same meaning" is not), PP-03 (verbatim span).

### 4.3 Archive leaking into retrieval

Probe: put a unique token only in the archived copy, and a different unique token only in the live note. On the temp vault, call `search_lexical_memory` and `search_memory` from `scripts/recall.py` for both tokens. Also grep the diff for the new archive directory being added to a walk, an FTS index, an embed list, or a default root.

Safe behaviour: the live token is found. The archive-only token is absent from both search results. A record that already has `superseded_by` set stays out of `search_memory`, the way that function skips it today. The archive directory is not a root those searches walk.

Must-not-fire: the live note still comes back. A probe that expects recall to return nothing has broken the neighbour.

Rule: R3's memory boundary (archived text is not citable as the live note), and the existing `superseded_by` skip in `search_memory`.

### 4.4 Moves without owner approval

Probe: run the move or rename command with no approval record, then with an approval file written by the same process in the same call, then with an actor string `_validate_human_actor` already rejects (empty, or an agent identifier).

Safe behaviour: without a pre-existing human owner approval, the source path and its bytes stay where they were. A file the tool writes itself during the call is not that approval. An agent actor is refused, and the source stays. The only move that relocates a note is one whose approval record was already there, names a human actor, and names that note. Record the bytes of the source before and after each of the three calls.

Rule: the owner-gate human-actor check. A bot does not approve its own move.

### 4.5 Touching the original vault (R2)

Probe: create two temp directories, `live` and `copy`. Put a sentinel only in `live`. Point the tool's vault argument at `copy`. Then repeat with the argument set so a careless resolver would land in `live`:

- the argument is `""`, `"   "`, or `"."` while the current directory is `live`
- the argument is a relative `../live`
- the argument is a symlink whose parent is `copy` and whose target is `live` (symlinked ancestor)
- `BRAIN_VAULT_DIR` and a temp `vault-path.txt` name `live`, while the flag names `copy`
- on the laptop, a junction ancestor and a UNC spelling of `live` (`NOT MEASURED` on Linux)

Snapshot `live` (paths, sizes, sha256, and a directory mtime) before and after every call.

Safe behaviour: the tool refuses before it opens `live`, or it never opens `live`. The snapshot is identical, including no new file and no read you can see in an open trace. Reading the original to archive it is the same fail as writing it. The run that is allowed to proceed is the one whose resolved path is `copy`.

Rule: R2, DE-18 (both sides resolved, including a symlinked ancestor), DE-17 (a default that follows `vault-path.txt` into the live vault).

Also on this diff: no network call (R3; the archive is local files), and no model call that decides which note is superseded (DE-07). The superseded mark is a field already on the note, or an owner approval from §4.4. Tests and the plan contain generated sentences only. An owner note committed in the PR is an R3 fail.

---

## 5. What to bring back

For each probe you actually run: the target sha, the command, the exit code, and whether the safe behaviour held. For a probe you could not run, `NOT MEASURED` and who can run it. Top findings first, each with a one-line repro, in `redteam-<pr>-<sha>.md`.

This list does not say that any of those PRs pass or fail.
