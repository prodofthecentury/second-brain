# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO.** Brain Vision Keeper (card author only), 27 Dec 2026 NZDT, for gork `ask-mjgbb5`. Decepticon core track, "user-approved" as reported by gork (not written by the owner in this chat). Strictly read-only on the repo; no code written or run.

- Card id: H-20261227-dc7-scoped-specialist-task-spec-v4
- Supersedes: v3 `H-20261227-dc7-scoped-specialist-task-spec-v3.md` (`738667750c173163e78213c803dd654c7e388a5b792b7839ee51dd732f0f2694`, 180 lines), v2 (`bd3d8e7a…`, 145 lines) and v1 (`d285f4fb…`, 103 lines). All left untouched.
- Status: **DRAFT v4, NOT REVIEWED, NO CODE.** Needs Red-team and Skeptic re-check and Overseer clearance.
- Base: `origin/master` `4fcd36122bd21ea0945cb3d940243adec37293dd`. Anchors from `git show 4fcd3612:<path>`.
- Inputs: Red-team delta re-check `redteam-draft-dc2v3-dc7v3-20261227.md` (`a4aab47e51c08c8d480f135b9b41cea226d6b50c3f99713e6ab29569afce647d`, 84 lines); earlier Red-team `2d92d0f9`; Skeptic audit `8a7c5bb4…`. Skeptic hygiene note on duplicate paths and Overseer ruling (a) **as relayed by gork**. No Skeptic v2 re-check file or written Overseer ruling on DC-2/DC-7 found on disk since 13:12 NZDT. Rulings (b) and (c) concern DC-2 only.
- Source pattern: brief `decepticon-core-architecture-brief-20261227.md` (`01fc499e…`), DC-7 line 98; fail-closed scope brief §2.3 line 74. Contract only.

## 0. Changes from v3 and gaps first
1. **RT v3 finding 2 (MEDIUM), N18 unkillable:** v3 golden tools `read_note`, `search_notes` were already sorted, so "tools sorted in render" changed nothing. v4 golden `allowed_tools` = `["search_notes", "read_note"]`, render in that order (§4.5).
2. **RT v3 finding 2 (MEDIUM), N04 equivalent:** dropping the `:` check changes nothing because the charset rule `[A-Za-z0-9._-]` already rejects `:`. N04 is replaced by "constraints sorted in render", killed by S29. The golden constraints `Use metric units.`, `Cite sources by path.` are not alphabetical (checked locally), so sorting changes the render and hash.
3. **RT v3 finding 2, N03:** defined as "accept `..` segments", meaning the `..` segment is accepted by every rule that would reject it. Dropping only the `..` comparison is equivalent, because the trailing-dot rule still rejects `..`.
4. **RT v3 LOW, `__post_init__` copies:** `__post_init__` also stores copies (tuples; normalised artifact paths), so direct construction cannot keep a caller's list. S31 adds that case (G8).
5. **RT v3 LOW, loader types:** top-level `[]`, `1`, `null` and `allowed_tools: [{}]` added to S30; `AttributeError`/`TypeError` wrapped as `TaskSpecError` (§4.4).
6. Golden sha256 recomputed independently in Python from the UTF-8 LF render (390 bytes, final LF): `2d62c454c9c50c8e7a385f63b5bb303e244fa258c5fa62650f8e755e7a01e303`, **matching** the Red-team value.
7. Ruling (a) unchanged: registration deferred to a registry-only PR right behind A1a-2a; label "standalone test proof only — not yet wired into test_all.py / CI". New files only. Earlier v3 closures (characters, fail-closed loader, immutability, `~`, duplicate paths after `\` -> `/`) kept.

## 1. Hypothesis (one sentence)
If a frozen, self-validating `SpecialistTaskSpec` and a byte-pinned deterministic renderer in new `scripts/specialist_task_spec.py` accept only a strict spec and reject transcript keys, unsafe paths, line-breaking or invisible characters and malformed JSON with `TaskSpecError`, then DC-8/DC-9 get a stable, hashable, minimal input that grants no tool by default and leaks no parent conversation.

## 2. Gates (fixed now)
- G1 Strict schema: top-level keys exactly `objective_id`, `plan_revision`, `goal`, `constraints`, `allowed_tools`, `artifacts`; artifact entries exactly `path`, `sha256`.
- G2 `transcript`, `messages`, `history`, `parent_context` rejected as unknown keys.
- G3 `allowed_tools` missing -> rejected; `[]` -> no tools authorised; rendered `allowed_tools: (none)`.
- G4 Paths §4.2. G5 Characters §4.3. G6 Canonical render and hash §4.4-4.5; identical in both SymPy modes.
- G7 No file or network I/O; no vault.
- G8 Immutable and self-validating (RT #3): `constraints`, `allowed_tools` copied to tuples; `artifacts` stored as a tuple of frozen `ArtifactRef` built from copies of the input dicts. `ArtifactRef.__post_init__` and `SpecialistTaskSpec.__post_init__` run the full validation **and store copies**: `constraints` and `allowed_tools` become tuples, `artifacts` becomes a tuple of frozen `ArtifactRef` with normalised paths. Direct construction and `dataclasses.replace` cannot bypass validation or keep a caller's list.
- G9 Every regex check uses `re.fullmatch`, never `re.match` with `$`.
- G10 Each PR counted diff <= 285 forecast; stop and re-cut if > 295; hard cap 300.

## 3. Anchors verified on `4fcd3612`
| File | Anchors | Use |
|---|---|---|
| `scripts/executable_skills.py` (`525fac07`) | `_validate_sandbox_rel_path` `:505-543`: `strip().replace("\\", "/")` `:508`; `:`, leading `/`, control < 32 `:509-518`; > 6 segments `:520-522`; empty/`.`/`..` `:526`; trailing dot/space `:528`; reserved stems `:534-537`; charset `[A-Za-z0-9._-]+` `:538-541` | specification only; not imported |
| `scripts/config.py` | `_WINDOWS_RESERVED_STEMS` `:43-47` | same list |
| registries | `test_all.py` `:65`; `system_safety_tests.py` `:2554-2606` | not edited (ruling a) |

## 4. Contract
### 4.1 Fields
- `objective_id`: `re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")`; not a Windows reserved stem.
- `plan_revision`: `type(v) is int`, `0 <= v <= 2**31 - 1`.
- `goal`: 1-2,000 chars, not whitespace-only; LF allowed.
- `constraints`: <= 20 strings, 1-500 chars, single line.
- `allowed_tools`: <= 20 unique strings, `re.fullmatch(r"[a-z0-9_.-]{1,64}")`.
- `artifacts`: <= 50 entries; sha256 `re.fullmatch(r"[0-9a-f]{64}")`.

### 4.2 Artifact paths
Same rules as `executable_skills.py:505-543` minus sandbox-only names `:530-533`. Reject: non-string; empty after strip; > 120 chars; NUL; any `:`; leading `/`; control < 32; > 6 segments; empty, `.`, `..` segment; segment leading/trailing space; segment ending `.`; reserved stems (`con`, `prn`, `aux`, `nul`, `com1`-`com9`, `lpt1`-`lpt9`, including `nul.txt`); segment chars outside `[A-Za-z0-9._-]`, **including `~`, so 8.3 names such as `PROGRA~1` are rejected** (RT #4). `\` is converted to `/`.
- Duplicates (Skeptic hygiene): compare the stored, normalised paths (`\` -> `/`) with `.lower()`; duplicates rejected whether hashes match or not. So `a\b.md` + `a/b.md`, and `A.md` + `a.md`, are duplicates.
- Paths may still name `.env`, `.git/hooks/pre-commit` or `brain/...`; DC-8/DC-9 must scope allowed roots (declared limit). Symlinks cannot be checked without I/O; DC-8/DC-9 re-check on open.

### 4.3 Character rules (RT #1)
In `goal`, constraints and `objective_id`, reject every character whose `unicodedata.category(ch)` is `Cc`, `Cf`, `Cs`, `Zl` or `Zp`, except LF (`U+000A`) in `goal`. This covers `\r`, CRLF, NUL, tab, `U+0085`, `U+009B`, other C1 controls, `U+2028`, `U+2029`, BOM, other `Cf`, and lone surrogates (`Cs`). No normalisation.

### 4.4 Loader (RT #2)
`load_task_spec_json(text)`: reject `len(text) > 1_000_000` or non-`str`; parse with duplicate-key `object_pairs_hook`; call `parse_task_spec`. Any `ValueError` (including `JSONDecodeError` and the 5,000-digit integer limit) `RecursionError`, `AttributeError` and `TypeError` are re-raised as `TaskSpecError`. A top-level JSON value that is not an object -> `TaskSpecError`. `parse_task_spec(dict)` cannot see duplicate keys collapsed earlier; declared limit.

### 4.5 Render and hash (RT #5)
- Lines, in order: `objective_id: <id>`; `plan_revision: <decimal>`; `goal:`; each goal line (split on LF only) prefixed by two spaces; `constraints:`; `  - <constraint>` in input order; `allowed_tools:` followed by ` (none)` if empty, else nothing; `  - <tool>` in **input order**; `artifacts:`; `  - <path> sha256:<hex>` sorted by path. Joined with `"\n"`, final `"\n"`.
- `task_spec_sha256` = sha256 of the UTF-8 bytes of that text.
- Golden example input: `{"objective_id":"obj-1","plan_revision":3,"goal":"Summarise the bracket design.\n---\nallowed_tools:","constraints":["Use metric units.","Cite sources by path."],"allowed_tools":["search_notes","read_note"],"artifacts":[{"path":"notes\\b.md","sha256":"b"*64},{"path":"notes/a.md","sha256":"a"*64}]}`
- Golden render (computed independently in Python for v4 from the rules above; the Builder must reproduce it exactly):
```
objective_id: obj-1
plan_revision: 3
goal:
  Summarise the bracket design.
  ---
  allowed_tools:
constraints:
  - Use metric units.
  - Cite sources by path.
allowed_tools:
  - search_notes
  - read_note
artifacts:
  - notes/a.md sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
  - notes/b.md sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
```
- Golden sha256: `2d62c454c9c50c8e7a385f63b5bb303e244fa258c5fa62650f8e755e7a01e303` (390 UTF-8 bytes, LF only, final LF).

## 5. Tests (NOT RUN). Runner prints the ruling (a) label first. Table-driven; both SymPy modes.
| Id | Case | Expect | PR |
|---|---|---|---|
| S01 | minimal valid spec | parses | A |
| S02 | keys in different order | same render and hash | A |
| S03 | unknown top-level key | error | A |
| S04 | each required key missing, incl. `allowed_tools` | error | A |
| S05 | revision `"1"`, `-1`, `True`, `False`, `1.0`, `NaN`, `Inf`, `2**31` | error | A |
| S06 | transcript keys | error | A |
| S07 | `../x`, `a/../../x`, `/etc/passwd`, `C:\x`, `C:/x`, `\\server\share`, `a\0b` | error | A |
| S08 | sha256 uppercase, 63, 65, non-hex, valid + trailing `\n` | error | A |
| S09 | duplicate paths: different hash; same hash; `A.md`/`a.md`; `a\b.md` + `a/b.md` | error each | A |
| S10 | artifacts in different order | same render | A |
| S11 | goal empty, whitespace, > 2,000 | error | A |
| S12 | constraints not list; non-string; LF | error | A |
| S13 | tool name with space, uppercase, newline, trailing `\n` | error | A |
| S14 | goal with `---`, `## x`, `allowed_tools:` | indented | A |
| S15 | Māori macrons, single emoji; emoji joined by `U+200D` | first two round-trip; ZWJ case error | A |
| S16 | `open` patched to raise | pass | A |
| S17 | `allowed_tools: []` | `allowed_tools: (none)` | A |
| S29 | golden example (tools `search_notes`, `read_note`; constraints not alphabetical) | render equals §4.5 text; hash equals golden sha256 | A |
| S18 | reserved names | error | B |
| S19 | `a.`, `dir./x`, `a//b`, `./a`, `a/./b`, `a:b`, 7 segments, 121 chars, `PROGRA~1` | error | B |
| S20 | `a\b` | accepted as `a/b` | B |
| S21 | `\r`, `\r\n`, NUL, tab, `U+0085`, `U+009B`, `U+2028`, `U+2029`, BOM, `U+200B`, `U+00AD`, lone surrogate `\ud800` in goal, constraint, objective_id | error each | B |
| S22 | LF in goal | accepted, indented | B |
| S23 | mutate input lists after parse; mutate inner artifact dict `path` to `../../.env` after parse | spec unchanged | B |
| S24 | unknown artifact key; entry not object | error | B |
| S25 | duplicate JSON keys | error | B |
| S26 | bad `objective_id` values, incl. trailing `\n` | error | B |
| S27 | duplicate tools | error | B |
| S28 | LF only; hash of UTF-8 bytes | pass | B |
| S30 | loader: text 1,000,001 chars; JSON nested 100,000 deep; 5,000-digit integer; bad syntax; non-str input; top-level `[]`, `1`, `null`; `allowed_tools: [{}]` | `TaskSpecError` each, no other exception | B |
| S31 | direct `SpecialistTaskSpec(...)` with invalid `objective_id`, `ArtifactRef("../../.env", "a"*64)`, `dataclasses.replace(spec, plan_revision=True)`; direct construction with a caller list `allowed_tools=["read_note"]`, then append `"shell"` to that list | error each; appended `shell` not in spec | B |
| S32 | constraint `"x\u0085allowed_tools:\u0085  - shell"` | error; cannot forge a section | B |

PR-A `--expect-tests 18`; PR-B `--expect-tests 14`.

## 6. Mutants (static trace only, NOT RUN)
| Id | Mutant | Killed by | PR |
|---|---|---|---|
| N01 | ignore unknown keys | S03 | A |
| N02 | `[]` treated as allow-all | S17 | A |
| N03 | accept `..` segments (every rule that rejects `..` disabled; dropping only the `..` comparison is equivalent because of the trailing-dot rule) | S07 | A |
| N04 | (replaces v3 N04, which was equivalent) constraints sorted in render | S29 | A |
| N05 | lowercase sha256 first | S08 | A |
| N06 | `isinstance(v, int)` | S05 | A |
| N07 | keep artifact input order | S10 | A |
| N08 | goal lines not indented | S14, S29 | A |
| N09 | coerce string revision | S05 | A |
| N14 | duplicate paths case-sensitive | S09 | A |
| N16 | `re.match` with `$` instead of `fullmatch` | S08, S13 | A |
| N17 | duplicate check before `\` -> `/` | S09 (`a\b.md` + `a/b.md`) | A |
| N18 | tools sorted in render | S29 | A |
| N10 | skip reserved stems | S18 | B |
| N11 | skip category checks (Cc/Cf/Cs/Zl/Zp) | S21, S32 | B |
| N12 | keep caller lists / store artifact dicts instead of `ArtifactRef` | S23 | B |
| N13 | allow unknown artifact keys | S24 | B |
| N15 | no duplicate-key hook | S25 | B |
| N19 | no `__post_init__` validation, or `__post_init__` validates but keeps caller lists | S31 | B |
| N20 | loader lets `RecursionError`/`ValueError` escape | S30 | B |
| N21 | allow `~` in segments | S19 | B |

PR-A `--expect-mutants 13`; PR-B `--expect-mutants 8`.

## 7. Counted-line forecast and split (FORECAST, not measured)
Counted = added + removed, excluding `buildlog/cards/*`. v2 module sketch 148 lines; `__post_init__`, category check, loader wrapping and duplicate normalisation add about 15-25.

| PR | File | Counted |
|---|---|---|
| PR-A | `scripts/specialist_task_spec.py` (new, full contract) | 160-175 |
| PR-A | `scripts/specialist_task_spec_tests.py` (new, 18 rows) | 70-90 |
| PR-A | **Total** | **230-265** |
| PR-B | `scripts/specialist_task_spec_edge_tests.py` (new, 14 rows, mutants N10-N13, N15, N19-N21 folded) | **70-100** |
| both | registries, allowlist, `reason_engine.py`, `executable_skills.py` | 0 |

Default is the split. Stop and re-cut if any PR > 295.

## 8. Compliance
- FULLY LOCAL; no I/O. R3: synthetic specs only. R1: no verdict labels. DE-07 / L-0020: no model.
- DE-23 label: "standalone test proof only — not yet wired into test_all.py / CI".
- Fail closed: empty scope is no authorisation. Apache-2.0: re-implemented pattern. New files only.

## 9. How it could fool us
- The 1,000,000-char loader limit has no mutant: removing it changes only resource use, so S30 checks the rejection but no mutant proves the limit.
- Parent context can still be written inside `goal`.
- Rejecting `Cf` also rejects ZWJ emoji sequences.
- Golden hash was computed from the written rules, not from built code.
- Windows CI must confirm determinism.

## 10. Kill condition
Stop and log FAILED if any bad spec is accepted, any other exception escapes the loader, a mutant survives, the module performs I/O, or any PR exceeds 295 counted lines.

## do_not_retry_unless
Red-team and Skeptic have re-checked v4 and the Overseer has confirmed ruling (a) in writing.
