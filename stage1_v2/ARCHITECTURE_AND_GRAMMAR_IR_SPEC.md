# Stage 1 v2 Deterministic Reasoning Engine — Authoritative Architecture, Whole-Parse Typed Grammar/IR & Verifier Specification (Iteration 3 — Final M1 Freeze)

**Document ID**: Deliverable 1 (`ARCHITECTURE_AND_GRAMMAR_IR_SPEC.md` — Iteration 3, Surgical Polish Freeze)  
**Schema Version**: `stage1_v2.cert.v1`  
**Target Repository**: `prodofthecentury/second-brain` (`master` HEAD `9805bd8`)  
**Status**: **FROZEN PLANNING SPECIFICATION (ITERATION 3)** (Planning-Only `/plan` — Zero Python source/test files written; zero existing repository files modified)  
**Synthesis Authority**: Reconciled across all 6 Planning Team Specialists (Bots 1–6), all 60 cross-bot adversarial challenges, 100% of Iteration 1 Phase E findings (`auditor_plan_1`, `reviewer_plan_1`, `reviewer_plan_2`, `challenger_plan_1`, `challenger_plan_2`), and 100% of Iteration 2 verification findings & advisories (`challenger_plan_3` N1–N3 + 3 nits, `reviewer_plan_4` Notes 1–4, `challenger_plan_4` Advisories 1–4) with **zero residual contradictions** and complete clean-room D2↔D3 determinism.

---

## 1. System Overview, Module Boundary & Anti-Clash Ownership Contract

### 1.1 Architectural Purpose
Stage 1 v2 replaces `prodofthecentury/second-brain`'s Stage 1 v1 regex/heuristic router (`scripts/reason_engine.py`, which relied on SymPy for `verified=True`, substring regexes, and float tables) with a **whole-parse typed grammar/IR parser, exact pure-stdlib solver, and strictly independent `<= 400`-line certificate verifier** covering exact arithmetic, fractions/decimals, physical/data unit conversions, affine temperatures, proleptic Gregorian calendar arithmetic, guarded percentages, and single-line SSA multi-step calculations — while **never guessing on ambiguity** and guaranteeing **zero false fires** on prose, identifiers, phone numbers, ranges, prompt injections, and adversarial Unicode.

### 1.2 Anti-Clash Ownership Boundary & Standalone Deliverable Topology
Another team (**Grok Bot**) owns all existing files in `prodofthecentury/second-brain` (`scripts/reason_engine.py`, `scripts/notes_store.py`, `scripts/recall.py`, `buildlog/`, `.github/workflows/`, tests, PRs, and merges). Stage 1 v2 delivers **strictly four self-contained standalone artifacts** with zero edits to any existing repository file, zero vault/disk touches, zero git mutations, and zero external/LLM/network calls:

| Deliverable | Artifact | Role & Strict Isolation Boundary |
|---|---|---|
| **D1** | `ARCHITECTURE_AND_GRAMMAR_IR_SPEC.md` *(this spec)* | Frozen single source of truth for Hygiene, DFA Lexer, Left-Factored LL(k)+Pratt Grammar, Typed IR, Exact Solver, Certificate Schema, DoS Caps, and Verifier Contract. |
| **D2** | `stage1_v2_parser.py` *(post-approval)* | Pure-stdlib Stage 0 Hygiene -> Regex-Free DFA Lexer -> Whole-Parse Left-Factored LL(k)+Pratt Grammar -> Static Type Checker -> Exact Solver -> Canonical Formatter -> Certificate Emitter -> Serialization Boundary -> `parse_and_verify(question: str) -> dict`. |
| **D3** | `stage1_v2_checker.py` *(post-approval)* | Strictly independent pure-stdlib verifier (`verify_certificate(question, certificate, answer) -> bool`), **`<= 400` physical lines (`wc -l <= 400`)**, **zero `re`**, **zero `json`**, **zero imports from `stage1_v2_parser`**, clean-room implemented strictly from D1. |
| **D4** | `test_stage1_v2.py` *(post-approval)* | Pure-stdlib `unittest` suite (zero `pytest` per `DE-23`, `< 30 s` target / `< 60 s` gate on `windows-latest`) verifying all 8 Non-Negotiable Gates + PR-A exit gates (`buildlog/PLAN.md:59-63`). |

### 1.3 End-to-End Acyclic Call DAG & Four Hard Isolation Invariants

```text
Host Shadow Runner (scripts/reason_engine.py, exact_router="shadow", Windows spawn, 500 ms child timeout)
  └─► stage1_v2_parser.parse_and_verify(question: str) -> dict
        [Stage 0] Input Hygiene, UTF-16 Surrogate & Cap Gate ──(fail)──► Declined Envelope
        [Stage 1] Single-Pass Regex-Free O(N) DFA Lexer & 9 Lexical Quarantines
        [Stage 2] Whole-Parse Left-Factored LL(k)+Pratt EBNF Grammar (START -> Query EOF)
        [Stage 3] Static Type-Checker & 14-Node Canonical Typed IR Builder
        [Stage 4] Pure-Stdlib Exact Solver, Canonical Formatter & stage1_v2.cert.v1 Emitter
        [Boundary] Serialization Isolation (no assert; clean decline on cap breach):
                   raw = json.dumps(cand_cert, allow_nan=False, sort_keys=True)
                   if len(raw.encode("utf-8")) > MAX_CERT_JSON_BYTES:
                       return _decline("resource_limit_exceeded")
                   cert_json = json.loads(raw)
        [ONLY Cross-Module Edge] ──► stage1_v2_checker.verify_certificate(question, cert_json, answer)
              ├─ Checker Stage 1: Exact-Type, Non-Mutation, Hygiene, Iterative Depth/Node/Cycle &
              │                   Zero-json Running UTF-8/JSON Byte-Cap Walker, Closed 11-Key Schema &
              │                   Gate-8 Provenance Allowlist
              ├─ Checker Stage 2: Independent Zero-re Data-Driven DFA Lexer & Whole-Question Re-Parse
              │                   -> (query_kind, ir, format_spec) + Strict Equality + Exact Span Integrity
              ├─ Checker Stage 3: Deterministic Canonical Post-Order ir_path Bijection Audit & Exact Replay
              └─ Checker Stage 4: Independent Pure-Integer Canonical Formatter + Dual ASCII Answer Binding
        [Gate 8] Fail-Closed Envelope Gate:
                   if type(ok) is bool and ok is True ──► Answered Envelope (verified=True)
                   else (False / non-bool / Exception) ──► Declined Envelope ("verification_failed")
```

**Four Hard Isolation Invariants**:
1. **Acyclic One-Way Dependency**: `stage1_v2_parser.py` calls `stage1_v2_checker.verify_certificate` across a single function edge; `stage1_v2_checker.py` has **ZERO** imports of `stage1_v2_parser.py` and **ZERO** shared helper modules.
2. **Serialization-Boundary Isolation**: `stage1_v2_parser.py` MUST round-trip every candidate certificate through `json.dumps(cand_cert, allow_nan=False, sort_keys=True)`, enforce `len(raw.encode("utf-8")) <= MAX_CERT_JSON_BYTES` (returning `_decline("resource_limit_exceeded")` — NEVER `assert`, which is stripped under `python -O` or raises `AssertionError`), parse `cert_json = json.loads(raw)` *before* passing it to `verify_certificate`, and return that exact plain JSON object.
3. **Clean-Room Spec Synchronization**: D2 and D3 share zero code and synchronize strictly via `schema_version == "stage1_v2.cert.v1"` and the deterministic tables in §§3–7, audited independently against 16 hand-authored **Golden Contract Certificates** in D4 (defeating symmetric parser+checker bugs).
4. **Pure Referential Transparency**: All module tables use `MappingProxyType`, `tuple`, `frozenset`, and `@dataclass(frozen=True, slots=True)`. Zero `@lru_cache`, zero mutable module globals, zero wall-clock/locale/env/random/filesystem/network calls, and zero global mutation of `decimal.getcontext()` or `sys.set_int_max_str_digits()`.

---

## 2. Exact Plug-in Interface, Return Envelope, `decline_reason` Enum & Runtime Contract

### 2.1 Immutable Entry-Point Signatures (DO NOT CHANGE)
1. **`stage1_v2_parser.parse_and_verify(question: str) -> dict`**
   - Top-level, undecorated `def` taking **exact 1 positional argument (`question`)**, **0 kwargs**, **0 default args**.
   - Picklable across all pickle protocols `0..pickle.HIGHEST_PROTOCOL` under Windows `multiprocessing.get_context("spawn")`.
   - **Never raises `Exception`** (only `BaseException` such as `KeyboardInterrupt`/`SystemExit` propagates).
2. **`stage1_v2_checker.verify_certificate(question: str, certificate: dict, answer: str) -> bool`**
   - Top-level, undecorated `def` taking **exact 3 positional arguments (`question`, `certificate`, `answer`)**, **0 kwargs**, **0 default args**.
   - Picklable, **strictly read-only** (never mutates `certificate` or any nested container), **never raises `Exception`**, always returns strict `bool` (`type(res) is bool`).

### 2.2 Locked Two-State 5-Key Plain JSON Return Envelope
Every call to `parse_and_verify(question)` returns a plain JSON-serializable `dict` (`allow_nan=False`) with exact key set `{"status", "answer", "verified", "certificate", "decline_reason"}`:

| State | `status` | `answer` | `verified` | `certificate` | `decline_reason` |
|---|---|---|---|---|---|
| **Answered** | `"answered"` | Non-empty printable ASCII `str` (`1..384` chars) | `True` *(strict `bool`, ONLY after `verify_certificate(...) is True`)* | Plain JSON `stage1_v2.cert.v1` `dict` (`<= 65_536` bytes) | `None` |
| **Declined** | `"declined"` | `None` | `False` *(strict `bool`)* | `None` | Exact member of §2.3 11-code enum |

**Gate 8 Provenance Invariants**: Across all executions, `verified_without_certificate == 0` and `verified_with_model_provenance == 0`. Truthy non-`bool` returns (`1`, `"yes"`), `None`, `False`, or exceptions from `verify_certificate` MUST fail closed to `status="declined"`, `verified=False`, `answer=None`, `certificate=None`, `decline_reason="verification_failed"`.

### 2.3 Frozen 11-Code `decline_reason` Enum (Lowercase `snake_case`)

| # | Code | Exact Trigger Scope |
|---:|---|---|
| 1 | `"invalid_input"` | Non-`str`, empty/whitespace-only, UTF-16 surrogates (`0xD800..0xDFFF`), BOM (`\ufeff`), `Cf`/zero-width, bidi overrides, C0/C1 controls (incl. `\n`/`\r`/`\t`/`\x00`), non-ASCII whitespace, disallowed ASCII punctuation (`@ # $ & ! ~ \` \ | { } [ ] < > " :`), non-ASCII homoglyphs/fullwidth/en-em dashes/`µ`/`μ` |
| 2 | `"resource_limit_exceeded"` | Violation of ANY cap in §6.5 (`MAX_INPUT_CHARS`, `MAX_INPUT_BYTES`, `MAX_TOKENS`, `MAX_AST_DEPTH`, `MAX_AST_NODES`, `MAX_LET_BINDINGS`, `MAX_STEPS`, `MAX_LITERAL_DIGITS`, `MAX_INT_BITS`, `MAX_EXPONENT_ABS`, `MAX_DIM_EXPONENT`, `MAX_UNIT_TERMS`, `MAX_DATE_DELTA_DAYS`, `MAX_ANSWER_CHARS`, `MAX_CERT_JSON_BYTES`, `MAX_JSON_DEPTH`, `MAX_CERT_NODES`) |
| 3 | `"lex_error"` | Leading-zero integer (`05`, `09`, `00.5`), malformed unspaced thousands/comma-number (`1,5000`, `1,23`, `1,5`, `min(1,2)`), trailing dot mid-expr (`5. + 1`), stray quote/apostrophe outside `what's`/`what’s`/`banker's`/`banker’s`, invalid underscore token outside `let` var / closed underscore unit table (`_x`, `Foo_bar`), unrecognized symbol |
| 4 | `"parse_error"` | Unconsumed trailing tokens / prose outside closed `START -> Query EOF`, unbalanced parens, incomplete `let` program, wrong function arity, bare trailing `DOT_END` (`"5."`), `DATE_ISO` in expression position (`"What is 2026-01-01 - 2026-01-05?"`, `"2026-01-01 + 10 days"`), ambiguous compound unit (`m/s/s`, `m/s*s`), invalid space-juxtaposed compound order (`6 in 5 ft`, `5 m 6 m`), lowercase `c`/`f` outside `convert(is_temp_abs=True)` target/direct-value slots, prompt injections |
| 5 | `"type_error"` | Incompatible 5-axis `dim` (`5 m + 3 s`, `10 oz to mL`), dimensionless compound `UnitExpr` / `unit_lit` with net `dim == [0,0,0,0,0]` (`km/m`, `m/m`, `m/in`, `s*Hz`), illegal affine `TempAbs` ops (`20 C + 20 C`, `2 * 20 C`, `-(20 C)`, `abs(20 C)`, `Convert (100 C - 20 C) to F`), `func` on non-`Rat` (`abs(5 km)`, `min(1 km, 500 m)`), `OutputMod` on `Date`/`Weekday` or `"in binary"` on `Qty`/`TempAbs`, word ops on non-scalar (`3 times 2 days`, `3 m squared`), dimensional/non-numeric exponent (`2 ^ (3 m)`), non-integer date offset, duplicate/unbound/reserved/unused `let` variable |
| 6 | `"ambiguous_input"` | Targetless mixed-unit sums (`1 km + 500 m` without `in <unit>`), targetless mixed-scale temperature subtraction (`100 C - 32 F`), ANY mixed-scale `TempAbs(S1) ± delta_S2` (`S1 != S2`, both targetless `20 C + 5 delta_F` and inside `convert` `Convert 20 C + 5 delta_F to K.`), unqualified `days from D1 to D2`, unparenthesized `PercentPhrase` (`15% of 240 + 12`, `15% off 200 + 50`), `PERCENT_LIT` outside `PercentPhrase` (`200 + 15%`, `200 + (15%)`, `let p = 15%; 200 + p`), unspaced `17%5`, negative `mod` (`-7 mod 3`), `6/2(1+2)`, `half of 18 + 6`, unparenthesized `Scalar / Quantity` (`10 / 2 kg`, `10 / -2 kg`), unparenthesized `QuantityLit ('^' | '**') UnaryExpr` (`Convert 3 m**2 to cm^2.`, `What is 3 m**2?`, `What is 3 m^2^2?`, `What is 3 m**-2?`), ambiguous units (`gal`/`qt`/`pt`/`fl oz`/`cup`/`tbsp`/`tsp`/`ton`/`t`/`l`/`d`/`month`/`year`), 54 `tools-case-*` case traps (`MM/MG/PM/MS/M/G/S/H/kM/cM/dM/kG/mI`), nonsense data prefixes (`KB/Kb/mb/mB/dB/cB/hB/daB/nb/uB`), slash dates (`03/04/2026`), deictic/holiday/timezone dates (`today`, `business days`), `"if you mean GiB?"` |
| 7 | `"non_computational_literal"` | Bare literals & unary-wrapped bare literals (`42`, `+1`, `-1`, `+64`, `-42`, `What is -42?`, `100 km`, `-100 km`, `+40 C`, `2026-11-27`, `50%`, `-50%`, `4e5`, `-4e5`), bare or unary-wrapped irreducible ratios (`2/3`, `-2/3`, `What is -2/3?`, `(+2)/3`, `2 / -3`, `3/4`, `24/7`, `9/11`, `11/27`), unspaced/asymmetric hyphen or Unicode-minus (`555-1234`, `555−1234`, `2026−11−27`, `(555)-1234`, `(64)-1234`, `(800)-555`, `10- 4`, `555- 1234`, `10-(4)`, `2020-2024`, `9-5`, `10.5-12`), non-`LeadQuery` lopsided minus (`2026 -11`, `(2026 -11)`, `2026 −11`, `(10) -4`, `(10) −4`, `((10)) -4`, `let x = (10) -4; x + 1`), framed phone-like lopsided minus (`What is (555) -1234?`, `What is ((555)) -1234?`, `What is (1) -800?`, `What is (555) -12345?`, `What is (1234) -5678?`, `What is (800) -555?`), chained lopsided minus (`What is 2026 -11 -27?`), 3+ unspaced slash chain (`03/15/2026`, `10/100/1000`), dotted codes (`1.2.3`, `192.168.0.1`, `..5`, `.5.5`), alphanumeric/underscore glue (`1920x1080`, `2x4`, `100c`, `10_000`, `10_m`), bare `Date - Date` (`2026-01-01 - 2026-01-05`) |
| 8 | `"domain_error"` | Division/mod by zero (`1/0`, `1/0 km`, `5 % 0`, `what_pct` with whole `0`), `0 ** 0`, `0 ** (-k)`, temperature `< 0 K` (`-300 C`), invalid Gregorian date (`2025-02-29`, `1900-02-29`, `2026-04-31`, year `0000`), date outside `[0001-01-01..9999-12-31]`, `sqrt` of negative number, non-integer `"in binary"` |
| 9 | `"non_exact_result"` | Irrational `sqrt` (`sqrt(2)`, even under a rounding clause), rational non-integer numeric exponent (`2**0.5`, `(-8)**(1/3)`, `(-1)**0.5`, `4**0.5`), non-terminating rational under forced `"as a decimal"` (`1/3 as a decimal`) or exceeding `MAX_TERM_DEC_PLACES = 24` |
| 10 | `"verification_failed"` | Independent `verify_certificate(question, cert_json, answer)` returned non-`True` or raised |
| 11 | `"internal_error"` | Top-level defensive catch-all preventing any unhandled `Exception` from escaping `parse_and_verify` (expected count: `0`) |

### 2.4 Pure 2-Tier Sibling Import, Windows `spawn` & SymPy-Independence Contract
- **2-Tier Sibling Import (Zero `pathlib`/`importlib`/`os`/`sys`)**: `stage1_v2_parser.py` binds the verifier exclusively via:
  ```python
  if __package__:
      from .stage1_v2_checker import verify_certificate as _verify_certificate
  else:
      from stage1_v2_checker import verify_certificate as _verify_certificate
  ```
- **Windows `multiprocessing` `spawn` Host Contract**: Because `pickle.dumps(parse_and_verify)` serializes `(module_name, "parse_and_verify")`, Grok Bot's host runner places both sibling files in `scripts/` (`from scripts.stage1_v2_parser import parse_and_verify`, matching `scripts/reason_bench_worker.py` `/engine/scripts/` staging) OR adds their directory to `sys.path` (`import stage1_v2_parser`).
- **SymPy Independence (Gate 4)**: Python 3.11–3.13 stdlib ONLY. Output JSON and `verified=True` MUST be bit-for-bit identical across (A) SymPy installed, (B) `sys.modules["sympy"] = None` + `sys.meta_path[0]` `_SympyBlock` (verified with `PP-14` fail-first canary), and (C) strict stdlib-only subprocess.

### 2.5 Authoritative Cross-Bot & Verification Reconciliation Locks
1. **Targetless mixed-unit & mixed-temperature arithmetic**: Targetless `1 km + 500 m`, targetless `100 C - 32 F`, and ANY mixed-scale `TempAbs(S1) ± delta_S2` (`S1 != S2`, both targetless `20 C + 5 delta_F` and inside `convert` `Convert 20 C + 5 delta_F to K.`) are strictly **DECLINED** as `ambiguous_input` (Gate 1 "Never guess", preserving commutativity/antisymmetry). Target-specified mixed/compound conversions (`5 ft 6 in to cm`, `Convert 1 km + 500 m to m.`, `2 hours and 20 min in minutes`) normalize intermediate sums to coherent SI base `(m, kg, s, delta_K, bit)` and emit bare canonical numeric answers (`"167.64"`, `"1500"`, `"140"`). Targetless same-unit arithmetic (`2 km + 3 km -> "5 km"`, `100 C - 40 C -> "60 delta_C"`, `20 C + 5 delta_C -> "25 C"`, `100 km / 2 h -> "50 km/h"`) emits `style="quantity"`.
2. **Foldable unit whitelist & closed English word aliases**: Exact 10-entry canonical set `_FOLDABLE_UNITS = frozenset({"km", "kg", "lb", "oz", "ft", "mi", "min", "cm", "dm", "ks"})` matching `scripts/reason_engine.py:652-676`, accepting ONLY ALL-CAPS or Title-Case forms — covering all 12 frozen-132 tested tokens `{KM, KG, LB, OZ, FT, MI, MIN, CM, DM, KS, Km, Cm}` with zero overlap against all 54 `tools-case-*` traps — plus the closed `_WORD_UNITS` table in §6.2 covering `metres`/`meters`/`seconds`/`hours`/`minutes`/`celsius`/`fahrenheit`/`kelvin`, etc.
3. **14-node IR catalog & top-level rounding**: Locked to exact 14 nodes (`unit_lit` non-evaluable metadata leaf with `dim != [0,0,0,0,0]`; `quantity` & `convert` carry `is_temp_abs: bool`; `func` has 6 pure exact `Rat`-only funcs `{abs, min, max, floor, ceil, sqrt}`; `date_diff.mode` strictly in `{"abs", "weekdays"}`; `days.count` encoded as canonical base-10 ASCII int string; top-level rounding lives exclusively in `format_spec`, zero mid-expression `round()`, zero `temp_lit`/`round_dir` bloat).
4. **Unqualified `days from D1 to D2` & `DATE_ISO - DATE_ISO`**: Strictly **DECLINED** (`from D1 to D2` -> `ambiguous_input`; bare `DATE_ISO - DATE_ISO` -> `non_computational_literal`; framed `What is DATE_ISO - DATE_ISO?` and `DATE_ISO ± Qty` -> `parse_error`). Calendar queries use ONLY `DateDiffFrame` (`days between D1 and D2 [excluding weekends]`), `DateOffsetFrame`, and `WeekdayFrame`.
5. **11-code `decline_reason` enum & bare binary**: Locked to §2.3 with zero overlap between `type_error` and `non_exact_result`; `"in binary"` emits bare base-2 ASCII digits without `0b` (`"100"`, `"1000"`, `"-101"`), matching `tools-cov-bin-1..3`.

---

## 3. Stage 0 Input Hygiene & Stage 1 Regex-Free $O(N)$ DFA Lexer

### 3.1 Stage 0: Input Hygiene Gate (Zero Pre-Lex String Mutation)
**Zero-Mutation Span Guarantee**: Raw `question: str` is **NEVER** stripped, rewritten, or Unicode-normalized (`unicodedata.normalize` is strictly forbidden). Every token and IR `span: [start, end]` indexes unmodified codepoints in `question`.

Single-pass $O(N)$ validation executed identically in D2 and D3:
1. `type(question) is not str` -> `invalid_input`.
2. `len(question) == 0` or `all(c == ' ' for c in question)` -> `invalid_input`.
3. `len(question) > MAX_INPUT_CHARS (512)` -> `resource_limit_exceeded`.
4. **Per-codepoint closed allowlist** (checked **BEFORE** `question.encode("utf-8")`):
   - **Unconditionally reject (`invalid_input`)**:
     - UTF-16 surrogates (`0xD800 <= cp <= 0xDFFF`)
     - BOM (`0xFEFF`), Bidi overrides/isolates (`0x202A..0x202E`, `0x2066..0x2069`, `0x061C`, `0x200E`, `0x200F`), zero-width / `Cf` format chars (`0x200B..0x200D`, `0x2060..0x206F`, `0x00AD`, `0x034F`, `0x180E`, `0xFE00..0xFE0F`)
     - ALL C0/C1 controls (`cp < 0x20` — including `\n`, `\r`, `\t`, `\x00` — and `0x7F <= cp <= 0x9F`; ASCII `;` is the sole multi-step separator)
     - Non-ASCII whitespace (`0x00A0`, `0x2000..0x200A`, `0x2028`, `0x2029`, `0x3000`), fullwidth digits/ops, combining marks, en/em dashes (`U+2013`, `U+2014`), Greek/Cyrillic homoglyphs (including `µ` `U+00B5`, `μ` `U+03BC`, `Ω` `U+03A9`)
     - Disallowed ASCII punctuation: `@ # $ & ! ~ \` \ | { } [ ] < > " :` (ASCII `!` is never stripped)
   - **Exact Allowed Set**:
     - Printable ASCII subset (complete 95-char partition of `0x20..0x7E` with disallowed set above): space `0x20`, `0-9`, `A-Z`, `a-z`, `+ - * / % ^ ( ) , . ; = ? _ '`
       - `'_'` is valid **ONLY** inside (a) `let` variable identifiers `[a-z][a-z0-9_]*` **OR** (b) the exact 7 closed canonical underscore unit tokens `{"us_gal", "imp_gal", "short_ton", "long_ton", "delta_K", "delta_C", "delta_F"}` (any other `_`-containing token such as `_x`, `Foo_bar` fails Stage 1 as `lex_error`, `10_000`/`10_m` fails `L-ALNUM-GLUE` as `non_computational_literal`, and an unbound lowercase `foo_bar` outside `let` fails Stage 2/3 cleanly).
       - `'` is valid ONLY inside `what's` / `banker's` (case-insensitive word match; else `lex_error`).
     - Exact 8 non-ASCII math/unit/contraction codepoints mapped strictly inside the Stage 1 lexer table:
       - `×` (`U+00D7`), `·` (`U+00B7`), `∙` (`U+2219`) $\to$ `STAR`
       - `÷` (`U+00F7`) $\to$ `SLASH`
       - `−` (`U+2212`) $\to$ `MINUS_MATH`
       - `°` (`U+00B0`) $\to$ `DEGREE`
       - `’` (`U+2019`), `‘` (`U+2018`) $\to$ apostrophe ONLY inside `what’s` / `banker’s` (else `lex_error`)
5. UTF-8 byte length check: `len(question.encode("utf-8")) > MAX_INPUT_BYTES (1536)` -> `resource_limit_exceeded`.

### 3.2 Stage 1: Single-Pass Regex-Free $O(N)$ DFA Lexer & Nine Lexical Quarantines
Monotonic index scan (`pos = 0..len(question)`), **zero `re` imports**, zero backtracking, hard cap `MAX_TOKENS = 128` (excluding `EOF`). Each token is immutable:
`Token(kind, raw, norm, start, end, space_before, space_after)` with `question[start:end] == raw`, `space_before = (start == 0 or question[start - 1] == ' ')`, and `space_after = (end == len(question) or question[end] == ' ')`.

**Pre-Advance `DOT_END` Helper (`is_dot_eof`)**: Define `is_dot_eof(q, i) := (q[i] == '.' and all(c == ' ' for c in q[i + 1:]))`. **BEFORE** consuming any `'.'` inside ANY numeric scan OR testing trailing adjacency on `DATE_ISO`, if `is_dot_eof(q, pos)` is `True`, **STOP** the current token strictly before `pos` and let the next iteration emit `DOT_END` at `[pos, pos + 1]`.

**Numeric & Word Token DFA Shapes**:
- `INT_LIT`: `'0' | [1-9][0-9]*` (digits `<= 32`) or comma-grouped `L-THOUSANDS`.
- `DEC_LIT`: `('0' | [1-9][0-9]*) '.' [0-9]+` **OR** leading-dot `'.' [0-9]+` (when NOT preceded by `[0-9A-Za-z_.]` and NOT followed by `'.'`, total digits `<= 32`; accepts `.5 + .25` while rejecting `00.5` -> `lex_error` and `..5`/`.5.5` -> `ERR_DOTTED`).
- `SLASH`: ASCII `'/'` or `'÷'`. **`SLASH_UNSPACED` is NOT a separate lexer token kind** — it is strictly a Stage 2 adjacency predicate on `SLASH`: `tok.raw == '/' and not tok.space_before and not tok.space_after`.
- `WORD`: `[A-Za-z][A-Za-z0-9_]*` (allowing `'`/`’`/`‘` ONLY for `what's`/`banker's`). If `'_'` is present, accept ONLY if exact `raw` is in `{"us_gal", "imp_gal", "short_ton", "long_ton", "delta_K", "delta_C", "delta_F"}` OR matches `let` var shape `[a-z][a-z0-9_]*` (digits allowed inside `WORD` ONLY after `[a-z]` in `let` identifier context — any unknown identifier fails Stage 2 cleanly; leading `'_'` or uppercase-with-underscore outside the 7 units such as `Foo_bar` -> `lex_error`).

**Nine Structural Lexical Quarantine Rules (Zero Blocklists)**:
1. **`L-LEADING-ZERO`**: Multi-digit integer starting with `'0'` (`05`, `09`, `0199`, `00.5`) — outside the fixed 2-digit `MM`/`DD` fields of `DATE_ISO` — emits `ERR_NUM` -> `lex_error`.
2. **`L-HYPHEN` (Unified ASCII `'-'` & Unicode `'−'` Phones, Ranges, SSNs, ISBNs, Scores)**: Maximal unspaced run of numeric literals joined by ASCII `'-'` OR Unicode `'−'` (`U+2212`) with zero whitespace on BOTH sides (`NUM (('-' | '−') NUM)+`):
   - Exact shape `DDDD-DD-DD` using **ASCII `'-'` ONLY** (NOT preceded by `.`/`-`/`−`/`/`/`[A-Za-z_]`, and NOT followed by non-`is_dot_eof` `.` or `-`/`−`/`/`/`[A-Za-z_]`): emits `DATE_ISO` (calendar validated in Stage 3; invalid `2025-02-29` -> `domain_error`; period-terminated `"2026-11-27."` stops before `is_dot_eof` and emits `[DATE_ISO, DOT_END]`).
   - Any other unspaced hyphen/minus number run (`2020-2024`, `555-123-4567`, `555−1234`, `2026−11−27`, `10-4`, `9-5`, `18-55`, `03-15-2026`, `10.5-12`): emits `ERR_HYPHEN` -> `non_computational_literal`.
3. **`L-SLASH-CHAIN`**: Maximal unspaced run of 3+ digit groups separated by `'/'` (`03/15/2026`, `12/25/2025`, `10/100/1000`): emits `ERR_SLASH_CHAIN` -> `non_computational_literal`.
4. **`L-DOTTED-CODE`**: More than one non-`is_dot_eof` `'.'` inside a numeric run (`1.2.3`, `1.2.3.`, `192.168.0.1`, `..5`, `.5.5`): emits `ERR_DOTTED` -> `non_computational_literal`.
5. **`L-DOT-EOF`**: When a numeric literal or `DATE_ISO` reaches `'.'` with `is_dot_eof(q, pos) == True` (`"Compute 5/6 + 0.5."`, `"Compute (8) -3."`, `"What date is 14 days after 2026-11-27."`), terminate the preceding token BEFORE `'.'` and emit `DOT_END` (accepted ONLY in framed queries, never in `BareQuery` — so bare `"5."` declines as `parse_error`). If `'.'` after digits is NOT `is_dot_eof` and NOT followed by a digit (`"5. + 1"`), emit `ERR_NUM` -> `lex_error`.
6. **`L-SCI`**: `(('0' | [1-9][0-9]*) ('.' [0-9]+)?) ('e' | 'E') ('+' | '-')? ('0' | [1-9][0-9]*)` with no leading-zero mantissa/exp, not followed by `[A-Za-z0-9_]`, total mantissa digits `<= 32`, `|exp10| <= 64`: emits `SCI_LIT` (exact reduced `Fraction` via integer powers of 10, zero floats). `|exp10| > 64` (`1e400`) -> `resource_limit_exceeded`.
7. **`L-THOUSANDS` (Strict Unspaced Comma-Digit Rule — Zero `COMMA` Fallback)**: Whenever a numeric scan sees an unspaced `','` immediately followed by a digit (`digit ',' digit`, zero whitespace), it MUST match `[1-9][0-9]{0,2}(?:,[0-9]{3})+(?:\.[0-9]+)?` (strictly 3 digits per comma group, total digits `<= 32`); **ANY unspaced `digit ',' digit` failing this shape unconditionally emits `ERR_NUM` -> `lex_error`** (NEVER falls back to `COMMA`, cleanly rejecting `1,5000`, `1,23`, European decimal `1,5`, and unspaced `min(1,2)`; `FuncCall` arguments MUST be space-separated after `','`, e.g., `min(1, 2)`).
8. **`L-ALNUM-GLUE`**: Numeric literal immediately followed (zero spaces) by `[A-Za-z_]`: consume `[A-Za-z_]+`; if NOT followed by `[0-9_]` AND exact token is in `GLUE_UNIT_SYMBOL_SET` (strictly compact single-word symbols from §6.2 — **EXCLUDING** lowercase `"c"`/`"f"`, multi-letter `_WORD_UNITS`, and underscore units, e.g., `100km`, `32F`, `50kg`, `100C` allowed; `100c`, `32f`, `10meters`, `10_000`, `10_m`, `1920x1080`, `2x4`, `1e3x` rejected!), emit `[NUM, WORD(unit)]`; else emit `ERR_ALNUM` -> `non_computational_literal`.
9. **`L-PERCENT-MOD`**: `(INT_LIT | DEC_LIT) '%'` immediately adjacent (`num.end == pct.start`) and not followed by `[0-9A-Za-z_(]` emits `PERCENT_LIT`; standalone `'%'` with `space_before and space_after` emits `MOD_SYM`; unspaced `17%5` or lone unspaced `'%'` emits `ERR_PCT` -> `ambiguous_input`.

---

## 4. Stage 2: Frozen v2.0 Whole-Parse EBNF Grammar & Structural Anti-Hijack Proof

### 4.1 Complete Unambiguous Left-Factored LL(k)+Pratt Whole-Parse EBNF (`START -> Query EOF`)
Deterministic zero-backtracking parser, **zero implicit multiplication**, `MAX_AST_DEPTH = 16`, `MAX_AST_NODES = 64` (counting all evaluable nodes including `let_seq.bindings[j]`, excluding `unit_lit`):

```ebnf
START            := Query EOF ;

Query            := StepProgram
                  | WhatPercentFrame
                  | DateDiffFrame
                  | DateOffsetFrame
                  | WeekdayFrame
                  | ConvertOnlyFrame
                  | LeadQuery
                  | BareQuery ;

TermPunct        := '?' | DOT_END ;

(* Single-line ';'-separated SSA program, 1..8 bindings *)
StepProgram      := LetStmt ( ';' LetStmt )* ';' FinalStep TermPunct? ;
LetStmt          := KW("let") VAR_IDENT '=' Expr ;
FinalStep        := ( ConvertBody | PercentPhrase | Expr ) OutputMod? ;

(* Left-factored anchored query frames — covers ALL Frozen-132 "How much is ... in/into ..." *)
CalcLead         := KW("what") KW("is") | KW("what's") | KW("how") KW("much") KW("is")
                  | KW("calculate") | KW("compute") | KW("evaluate") ;

LeadQuery        := CalcLead ( PercentPhrase OutputMod?
                             | CompoundOrExpr ( ConvPrep UnitTarget )? OutputMod? ) TermPunct? ;

ConvertOnlyFrame := KW("convert") ConvertBody OutputMod? TermPunct?
                  | KW("how") KW("long") KW("is") CompoundOrExpr ','? KW("in") UnitTarget OutputMod? TermPunct?
                  | KW("how") KW("many") UnitTarget ( KW("are") KW("in") | KW("in") | KW("is") )
                    CompoundOrExpr OutputMod? TermPunct? ;

ConvertBody      := CompoundOrExpr ConvPrep UnitTarget ;
ConvPrep         := KW("to") | KW("into") | KW("in") ;

(* Mandatory 'days' + 'between' lead blocks 'from D1 to D2' & ALL Date - Date subtraction *)
DateDiffFrame    := ( KW("how") KW("many") )? KW("days") ( KW("are") ( KW("there") )? )?
                    KW("between") DATE_ISO KW("and") DATE_ISO
                    ( KW("excluding") KW("weekends") )? TermPunct? ;

DateOffsetFrame  := ( KW("what") KW("date") KW("is") | KW("what's") KW("the") KW("date") )?
                    INT_LIT ( KW("day") | KW("days") | KW("week") | KW("weeks") )
                    ( KW("after") | KW("before") ) DATE_ISO TermPunct? ;

WeekdayFrame     := ( KW("what") KW("day") ( KW("of") KW("the") KW("week") )? KW("is")
                    | KW("weekday") KW("of") ) DATE_ISO TermPunct? ;

WhatPercentFrame := KW("what") KW("percent") KW("of") AtomBase KW("is") AtomBase TermPunct?
                  | AtomBase KW("is") KW("what") KW("percent") KW("of") AtomBase TermPunct? ;

(* BareQuery forbids trailing DOT_END; lopsided binary minus is permitted ONLY in LeadQuery *)
BareQuery        := ( ConvertBody | PercentPhrase | Expr ) OutputMod? '?'? ;

(* Top-level explicit output modifiers — strictly bound to format_spec *)
OutputMod        := KW("as") KW("a") ( KW("decimal") | KW("fraction") )
                  | KW("in") ( KW("decimal") | KW("fraction") | KW("binary") )
                  | ( KW("and") )? RoundMod ;

RoundMod         := KW("rounded") KW("down")
                  | KW("rounded") KW("up")
                  | ( KW("round") | KW("rounded") ) KW("to")
                    ( KW("whole") ( KW("degrees") | KW("degree") | KW("integer") | KW("number") )
                    | SMALL_UINT ( KW("decimal") ( KW("place") | KW("places") ) | KW("places") )
                      ( KW("half") KW("even") | KW("banker's") KW("rounding") )? ) ;

(* Guarded percentages: PERCENT_LIT appears ONLY here; AtomBase ONLY blocks '15% of 240 + 12' *)
PercentPhrase    := PERCENT_LIT KW("of") AtomBase
                  | PERCENT_LIT ( KW("off") | KW("more") KW("than") | KW("less") KW("than") ) AtomBase
                  | AtomBase ( KW("increased") | KW("decreased") ) KW("by") PERCENT_LIT ;

(* Pratt expression hierarchy — zero implicit multiplication; NO DATE_ISO, NO PERCENT_LIT in Primary *)
Expr             := AddExpr ;
AddExpr          := MulExpr ( AddOp MulExpr )* ;
AddOp            := '+' | '-' | MINUS_MATH | KW("plus") | KW("minus") ;
MulExpr          := UnaryExpr ( MulOp UnaryExpr )* ;
MulOp            := '*' | '/' | MOD_SYM | KW("mod") | KW("times") | KW("divided") KW("by") | SPACED_X ;
UnaryExpr        := ('+' | '-' | MINUS_MATH) PowerExpr | PowerExpr ;
PowerExpr        := Primary ( ('^' | '**') UnaryExpr | KW("squared") | KW("cubed") )? ;

Primary          := FuncCall | TempLit | QuantityLit
                  | SCI_LIT | DEC_LIT | INT_LIT | VAR_IDENT
                  | '(' ( PercentPhrase | Expr ) ')' ;

AtomBase         := TempLit | QuantityLit | SCI_LIT | DEC_LIT | INT_LIT | VAR_IDENT | '(' Expr ')' ;

(* 6 lean pure exact functions (Rat-only static domain; args space-separated after ',') *)
FuncCall         := ( KW("abs") | KW("min") | KW("max") | KW("floor") | KW("ceil") | KW("sqrt") )
                    '(' Expr ( ',' Expr )* ')' ;

(* Quantities, compound sums & affine temperatures *)
TempLit          := ScalarLit DEGREE? TEMP_UNIT ;
QuantityLit      := ScalarLit UnitExpr ;
ScalarLit        := UnspacedFrac | SCI_LIT | DEC_LIT | INT_LIT ;
UnspacedFrac     := INT_LIT SLASH_UNSPACED INT_LIT ;    (* SLASH with space_before==False & space_after==False *)

(* Compound literal juxtaposition ONLY for distinct units; '+' handled by Expr with full */ precedence *)
CompoundOrExpr   := QuantityLit ( KW("and")? QuantityLit )+
                  | Expr ;

UnitTarget       := DEGREE? TEMP_UNIT | UnitExpr ;
UnitExpr         := UnitProduct ( ( '/' | KW("per") ) UnitDenom )? ;
UnitProduct      := UnitFactor ( '*' UnitFactor )* ;
UnitDenom        := UnitFactor | '(' UnitProduct ')' ;
UnitFactor       := UnitAtom ( '^' SignedSmallInt )? ;    (* |exp| in 1..6 *)
```

**Stage 2 Contextual Disambiguation & Parsing Predicates**:
1. **`LeadQuery` Frame Classification**: When `LeadQuery` parses `CalcLead CompoundOrExpr ConvPrep UnitTarget ...`, it produces a `convert` root IR node (identical to `ConvertOnlyFrame`, so `"How much is 64 MB in Mb?"` and `"What is 3 Mm in metres?"` lower identically to `convert`); without `ConvPrep UnitTarget`, it produces a `CalcFrame` expression root.
2. **`SPACED_X` in `MulOp`**: Token `WORD` with `raw in {"x", "X"}`, `space_before == True`, `space_after == True`, **outside** `StepProgram` (`not in_let`), preceded by a numeric/quantity/paren operand and followed by a numeric/unary/paren operand -> lowers to `binary("mul", ...)`. Never active inside `let` programs (where `x` may be a variable) and never inside `L-ALNUM-GLUE` (`2x4`, `1920x1080`).
3. **`CompoundOrExpr` Branch Selection**: Enter branch 1 (`QuantityLit (KW("and")? QuantityLit)+`) **ONLY** when the initial `QuantityLit` is immediately followed by `KW("and") QuantityLit` OR another `QuantityLit` with no intervening binary operator, AND the sequence terminates immediately before `ConvPrep`, `','`, `OutputMod`, or `TermPunct? EOF`. For space-juxtaposed compound literals (`5 ft 6 in`, no `and`), enforce **same `dim` AND strictly decreasing `scale_to_si`** (`ft > in`, declining `"5 m 6 m"` and `"6 in 5 ft"` as `parse_error`). Lowers left-associatively to `binary("add", ...)`. Removing `'+'` from branch 1 ensures `"Convert 1 km + 500 m * 2 to m."` parses via `Expr` with `*` binding tighter than `+` -> `"2000"`.
4. **`PERCENT_LIT` Outside `PercentPhrase`**: If `PERCENT_LIT` is encountered in `Expr` / `Primary` / `LetStmt` (e.g. `200 + 15%`, `200 + (15%)`, `let p = 15%; 200 + p`), decline as `ambiguous_input` (if standalone bare `50%` or `-50%`, decline as `non_computational_literal`).
5. **`squared` / `cubed` Lowering**: `base KW("squared")` lowers to `binary("pow", base, rat_lit("2", "1", "int", span=[kw.start, kw.end]))`; `base KW("cubed")` lowers to `binary("pow", base, rat_lit("3", "1", "int", span=[kw.start, kw.end]))`.
6. **Unparenthesized `QuantityLit` Operator Guards (Enforced in Stage 2 Before Paren Stripping)**:
   - **(a) Unparenthesized `Scalar / Quantity` Guard**: If `MulOp` is `'/'` or `KW("divided") KW("by")`, LHS is a dimensionless scalar expression, and RHS is a raw unparenthesized `QuantityLit` or `UnaryExpr(..., QuantityLit)` (not enclosed in `(...)`, e.g., `"10 / 2 kg"`, `"10 / -2 kg"`), decline as `ambiguous_input` (`"10 / (2 kg)"` is valid and evaluates to `"5 1/kg"`).
   - **(b) Unparenthesized `QuantityLit ('^' | '**') UnaryExpr` Guard**: If `PowerExpr` sees a raw unparenthesized `QuantityLit` (not enclosed in `(...)`) immediately followed by `'^'` or `'**'`, decline as **`ambiguous_input`** (so `"Convert 3 m**2 to cm^2."`, `"What is 3 m**2?"`, `"What is 3 m^2^2?"`, and `"What is 3 m**-2?"` ALL cleanly decline; quantity exponentiation requires explicit parentheses `(3 m)^2` or `(3 m)**2` -> `"9 m^2"`, while `3 m^2` remains an unambiguous area `QuantityLit`!).
7. **`UnitExpr` vs `MulOp` LL(2) Continuation Rule**: Define `is_unit_atom(toks, i)` requiring `toks[i]` to be a valid unit atom AND **`toks[i + 1].kind != '('`** (so function calls like `min(2, 3)` in `100 m * min(2, 3)` or `100 m / (min(2, 3))` are NEVER greedily consumed as unit `min`!). Inside `QuantityLit`, `UnitProduct` consumes `'*'` **IFF** `is_unit_atom(toks, i + 1)` holds, and `UnitExpr` consumes `'/'` or `KW("per")` **IFF** `is_unit_atom(toks, i + 1)` holds OR (`toks[i + 1].kind == '('` and `is_unit_atom(toks, i + 2)`) (`100 m / (s * s)` parses as compound `m/(s*s)`, whereas `Convert 1 km + 500 m * 2 to m.`, `100 m * min(2, 3)`, and `100 km / (2 h)` terminate `UnitExpr` cleanly so `* 2`, `* min(2, 3)`, and `/ (2 h)` bind in `MulExpr`!).

### 4.2 Structural Anti-Hijack Proof (Zero Blocklists — Gate 2 & Gate 7)
1. **Whole-Input Consumption (`START -> Query EOF`)**: Any unconsumed word, trailing prose, multi-sentence distractor (`"The depot fax is 04-499 0188..."`), wrapper (`"```2+2```"`, `<math>2+2</math>`), or prompt injection (`"What is 2+2? Also summarize my notes"`) fails the `EOF` check cleanly with `parse_error` without consulting any deny-word list. Substituting arbitrary nonce words into any hijack trap still produces `0` false fires.
2. **Unified ASCII `'-'` & Unicode `'−'` (`MINUS_MATH`) Binary Subtraction & Phone Guard**: In Stage 2 `AddOp`, apply identically to BOTH `'-'` and `MINUS_MATH` (`−`):
   - **`not op.space_before`** (touches preceding `')'` or operand on the left): **UNCONDITIONALLY DECLINE (`non_computational_literal`)** in ALL frames! Defeats `"(555)-1234"`, `"(64)-1234"`, `"(800)-555"` (`hijack-d04-phone-1..3` & `reason_engine_tests.py:965`), `"What is (555)-1234?"`, `"(10)-4"`, `"(2020)-(2024)"`, `"10-(4)"`, `"10- 4"`, `"555- 1234"`, `"(555)- 1234"`, `"555−1234"`, `"10− 4"`.
   - **`op.space_before and not op.space_after`** (Lopsided Binary Minus — **Strictly `LeadQuery` ONLY**, `allow_lopsided = (frame == LeadQuery)`):
     - **Declined at ANY nesting depth in `BareQuery`, `StepProgram`, `ConvertOnlyFrame`, and `WhatPercentFrame`** (`non_computational_literal`) -> defeats `"2026 -11"`, `"(2026 -11)"`, `"2026 −11"`, `"10 -4"`, `"(10) -4"`, `"(10) −4"`, `"((10)) -4"`, and `"let x = (10) -4; x + 1"`.
     - **Permitted ONLY inside `LeadQuery`** -> preserves all 4 Frozen-132 items (`"What is 2026 -11?" -> "2015"`, `"What is (10) -4?" -> "6"`, `"Compute (8) -3." -> "5"`, `"How much is (12) -3?" -> "9"`) **UNLESS**:
       - Leading-zero operand (`"What is (09) -377?"`) -> `lex_error` (`L-LEADING-ZERO`).
       - Chained lopsided minuses (`"What is 2026 -11 -27?"`, `"(10) -4 -2"`) -> `non_computational_literal`.
       - **Recursive-Paren Phone Shape**: LHS was syntactically wrapped in `>= 1` pair of parentheses (`(...)`, `((...))`) AND after unwrapping ALL nested parens LHS is a **`1`..`4`-digit** `INT_LIT` AND RHS is a **`3`..`5`-digit** `INT_LIT` -> defeats `"What is (555) -1234?"`, `"What is ((555)) -1234?"`, `"What is (64) -1234?"`, `"What is (800) -555?"`, `"What is (1) -800?"`, `"What is (555) -12345?"`, `"What is (1234) -5678?"` (`non_computational_literal`) while preserving `(10) -4`, `(8) -3`, `(12) -3` (1-digit RHS).
   - **`op.space_before and op.space_after`**: Standard binary subtraction (`"40 − 15" -> "25"`, `"2026 - 11" -> "2015"`).
3. **Unwrapped Unary Bare-Literal & Bare-Irreducible-Fraction Rules**: Define `unwrap_unary(node)` stripping any outer `unary("neg"|"pos", ...)` chain (parens are already stripped during AST->IR lowering):
   - **Non-Triviality**: If there is NO `OutputMod` and `unwrap_unary(root_ir)` is a literal (`rat_lit`, `date_lit`, `quantity`), decline as `non_computational_literal` (blocks `42`, `+1`, `-1`, `+64`, `-42`, `What is -42?`, `-50%`, `-100 km`, `+40 km`, `+40 C`, `-4e5`, while allowing `"What is -5 in binary?" -> "-101"` and `"Convert -40 C to F." -> "-40"`).
   - **Bare Irreducible Fraction**: If there is NO `OutputMod` and `unwrap_unary(root_ir)` is `binary("div", L, R)` where `unwrap_unary(L)` is `rat_lit(a, 1, raw_format="int")` and `unwrap_unary(R)` is `rat_lit(b, 1, raw_format="int")`, check `b == 0 -> domain_error`, then decline as `non_computational_literal` **iff `abs(b) > 1 and gcd(abs(a), abs(b)) == 1`** (blocks `"2/3"`, `"-2/3"`, `"What is -2/3?"`, `"What is +2/3?"`, `"What is (+2)/3?"`, `"2 / (+3)"`, `"2 / -3"`, `"5/6"`, `"1/7"`, `"1/2"`, `"3/4"`, `"24/7"`, `"9/11"`, `"11/27"`, while allowing `"100/4" -> "25"`, `"50/50" -> "1"`, `"4/20" -> "1/5"`, `"-4/20" -> "-1/5"`, `"11 / 2 as a decimal" -> "5.5"`, and `"2/3 + 1/6" -> "5/6"`).
4. **Signed Temperature Folding (`-40 °C`, `+40 °C`, `-1/2 °C`) & Lowercase `c`/`f` Quarantine**:
   - Directly adjacent unary `'-'`/`MINUS_MATH`/`'+'` (`sign.end == scalar.start`, zero space; spaced `"- 40 C"` is NOT folded and declines as `type_error`) before `TempLit` folds into `quantity(rat_lit(signed_mag), unit_lit(scale, [0,0,0,1,0]), is_temp_abs=true)` (avoiding conflict with `100 C - 40 C`).
   - **Static IR Rule for Lowercase `c`/`f`**: Lowercase `c`/`f` (with `tok.space_before == True` or preceded by `°`) is accepted **IFF** it is the unit of `convert.target_unit` OR of a direct `quantity` node at `convert.value` inside a `convert` node with **`is_temp_abs == True`** (else `parse_error`) — cleanly passing `"Convert 32 F to c." -> "0"` (`reason_engine_tests.py:1189`), `"Convert 20 C + 5 delta_C to f." -> "77"`, `"let x = 32 F; x to c" -> "0"`, and `"How many c in 32 F?" -> "0"`, while blocking `"What is 100c - 20c?"` (`L-ALNUM-GLUE`) and `"What is 100 c - 20 c?"` (`parse_error`).
5. **Word-Op Scalar Restriction**: `plus`, `minus`, `times`, `divided by`, `squared`, `cubed` accept dimensionless scalars (`Rat`) ONLY -> blocks `"3 times 2 days"` and `"3 m squared"` (`type_error`), while answering `"6 + 5 times 2" -> "16"`, `"2 + 3 squared" -> "11"`.
6. **Unambiguous LL(2) `in` Disambiguation (Fixes `tools-cov-bin-1..3`)**:
   - Inside `UnitTarget`, `in` ALWAYS resolves to unit `inch` (`2 ft in in`).
   - Immediately after `ScalarLit`, exact lowercase `in` resolves to unit `inch` **IFF** the token immediately following `in` is **NOT** an `OutputMod` target keyword (`KW("binary")`, `KW("decimal")`, `KW("fraction")`) followed by `TermPunct? EOF`!
   - Thus `"What is 2 + 2 in binary?"` (`tools-cov-bin-1`), `"What is 100 in binary?"`, `"What is 11 / 2 in decimal?"`, and `"What is 0.5 + 0.25 in fraction?"` parse `in <OutputMod>` cleanly, while `"Convert 12 in to cm."`, `"What is 12 in in cm?"`, and `"2 in + 3 in"` parse `in` as `inch`.
   - After a completed `QuantityLit` / `CompoundOrExpr`, `in` resolves to **`OutputMod` FIRST** when followed by `KW("binary" | "decimal" | "fraction") TermPunct? EOF` (uniformly in D2 & D3), and otherwise resolves to `ConvPrep`.

### 4.3 Three-Tier Feature Scope & v2.1 Deferred Boundary
- **Tier A — Mandatory Frozen-132 Floor (100% Zero Regression)**: Exact arithmetic, parens, commas, decimals, `.5`, `0.5.`, reducible ratios, `as a decimal`, framed lopsided minus, ISO Gregorian `days after` / `days between`, `"How much is <Qty> in/into <Unit>?"`, full SI (`da..Y`, `d..p`) + IEC (`Ki..Ei`) + bit/byte (`b`/`B`) + imperial (`in`/`ft`/`mi`/`oz` mass/`lb`) + affine temperature (`C`/`F`/`K`/guarded `c`/`f`) + 10-entry `_FOLDABLE_UNITS` + `_WORD_UNITS` (`metres`, etc.), optional `?`/`.`.
- **Tier B — General Closed-Grammar v2.0 Core**: Scientific notation (`1e3`, `1.5e2`), scalar word ops, compound units (`5 ft 6 in to cm`, `2 hours and 20 min in seconds`, `90 km/h to m/s`, `How long is 12 Mm, in metres?`), `days before`/`weeks after/before`, `excluding weekends`, `weekday of YYYY-MM-DD`, explicit rounding (`HALF_UP`/`FLOOR`/`CEIL`/`HALF_EVEN`), `"in binary"`, `"as a fraction"`, guarded percentages, `;`-separated SSA `let`, 6 exact `Rat`-only functions (`abs`, `min`, `max`, `floor`, `ceil`, `sqrt`).
- **Tier C — Rejected (Gate 2/7) or Deferred to v2.1**: `"if you mean GiB?"` (`tools-cov-gib-1..3`), `"in total"` (`tools-t-negative`), distractor stories (`tools-t-hijack-q`, `tools-t-pens-*`), `ChainQuery`, `MixedNum`, named-month dates, `gcd`/`lcm`/`factorial`/`comb`/`perm`/`cbrt`/`root`, `DateAddMonths`/`Years`, electrical/pressure/energy units (`A/V/ohm/psi/bar/atm/cal_th`), multi-line `\n` separators, and all `hijack.jsonl` + `tools.jsonl` decline classes.

---

## 5. Stage 3: Static Type System & Canonical 14-Node Typed IR Catalog

### 5.1 Static Type Algebra (5-Axis Dimensional + Affine Temperature + Calendar)
- **Coherent 5-Axis Dimension Vector**: `dim = [L, M, T, Theta, Data]` in coherent base `(m, kg, s, delta_K, bit)` (integer entries, `abs(d_i) <= 6`). Dimensionless scalar has `dim = [0, 0, 0, 0, 0]`.
- **Closed Static Types**: `Rat`, `Qty(dim)` (`dim != [0,0,0,0,0]`), `TempAbs(scale)`, `Date`, `Days`, `Weekday`.
- **Non-Zero Dimension Invariant on `UnitExpr` / `unit_lit`**: Any parsed `UnitExpr` / `unit_lit` whose net dimension vector equals `[0, 0, 0, 0, 0]` (e.g., `km/m`, `m/m`, `m/in`, `s*Hz`) MUST be strictly rejected as **`type_error`** in BOTH D2 and D3 (no dimensionless named units exist in §6.2; dimensionless scalars are strictly `Rat`, ensuring `coherent_si_str` is never invoked on `[0,0,0,0,0]`).
- **Exact Static Typing & Algebra Rules**:
  1. **Non-Triviality & Bare Irreducible Fraction**: Enforced per §4.2 Rule 3 (`unwrap_unary`).
  2. **Affine Temperature Closure**:
     - `TempAbs + TempAbs`, `TempAbs * Rat`, `TempAbs / Rat`, `TempAbs ^ k`, `Neg(TempAbs)`, `Pos(TempAbs)`, `func(TempAbs)` -> `type_error`.
     - `TempAbs(S1) - TempAbs(S2)`:
       - Same scale (`S1 == S2`): yields `Qty([0,0,0,1,0], "delta_" + S1)` (targetless formats as `"<v> delta_<S1>"`).
       - Different scales (`S1 != S2`) **targetless**: strictly **DECLINED** as `ambiguous_input` (never guesses left scale; preserves antisymmetry!).
       - Different scales (`S1 != S2`) **inside an enclosing linear `convert` targeting `delta_C`/`delta_F`/`delta_K`**: converts both endpoints to `K` and subtracts in coherent `delta_K`, then parent `convert` scales to target delta unit.
     - `TempAbs(S) ± Qty([0,0,0,1,0], "delta_" + S)` and `Qty([0,0,0,1,0], "delta_" + S) + TempAbs(S)` -> `TempAbs(S)` (requiring $T_K \ge 0$). Mixed-scale `TempAbs(S1) ± Qty([0,0,0,1,0], "delta_" + S2)` (and `Qty(delta_S2) + TempAbs(S1)`) with `S1 != S2` is **ALWAYS declined as `ambiguous_input`** — BOTH targetless (`20 C + 5 delta_F`) AND inside an enclosing `convert` (`Convert 20 C + 5 delta_F to K.`)!
     - `convert` between linear `Qty([0,0,0,1,0])` (`TempDelta`) and affine `TempAbs` (`C`/`F`/`K`) — e.g., `"Convert 100 C - 20 C to F."` or `"Convert 10 delta_C to F."` -> strictly **`type_error`** (`Qty(Theta=1)` converts ONLY to `delta_C`/`delta_F`/`delta_K` with `is_temp_abs=False`).
  3. **Mixed-Unit Addition Rule**:
     - `Qty(D1) ± Qty(D2)` with `D1 != D2` -> `type_error`.
     - Same canonical unit (`2 km + 3 km`) -> `Qty(D)` keeping unit (`"5 km"` targetless, `"5"` inside `convert`).
     - Different units of same `D` **inside an enclosing `convert`** (`5 ft 6 in to cm`, `Convert 1 km + 500 m to m.`): intermediate `add`/`sub` normalizes both operands to coherent SI base `(m, kg, s, delta_K, bit)` (strictly commutative, zero heuristics), then parent `convert` converts to `target_unit`.
     - **Targetless mixed-unit `Qty ± Qty`** (`1 km + 500 m` with NO enclosing `convert`): strictly **DECLINED** as `ambiguous_input`.
  4. **Multiplicative & Exponential Unit Algebra (`*`, `/`, `**`)**:
     - `Rat * Qty` / `Qty * Rat` / `Qty / Rat`: preserves `Qty`'s exact `unit` and `dim` (`2 * 5 km -> 10 km`, `100 m * min(2, 3) -> 200 m`).
     - `Qty1 * Qty2` / `Qty1 / Qty2`: `dim_out = d1 + d2` (mul) or `d1 - d2` (div); reject `any(abs(d) > 6)` (`resource_limit_exceeded`).
       - **Dimensionless Cancellation (`dim_out == [0,0,0,0,0]`)**: ALWAYS convert via coherent SI scales (`(v1 * s1) * (v2 * s2)` or `(v1 * s1) / (v2 * s2)`) and emit dimensionless **`Rat`** (`2 km / 500 m -> rat(4)`, `2 h / 30 min -> rat(4)`).
       - **Simple Disjoint-Axis Ratio (`Qty1 / Qty2`)**: If `dim(Qty1)` and `dim(Qty2)` have disjoint non-zero axes AND both are single non-compound unit symbols (no `*`/`/`/`^`, e.g., `100 km / 2 h`), preserve `"<u1>/<u2>"` (`"50 km/h"`, `scale_to_si = s1 / s2`).
       - **All Other Derived Products/Quotients (`10 m * 50 cm`, `(5 km/h) * (2 h)`, `3 ft * 4 in`, `Rat / Qty`)**: Convert operands to coherent SI base (`v_si = v * scale_to_si`), compute exact product/quotient in SI, and assign canonical coherent SI unit string from `dim_out` (§6.2) — strictly commutative and 100% deterministic between D2 & D3.
     - `Qty ** k`: requires dimensionless integer `k` (`abs(k) <= 6`, `all(abs(d * k) <= 6)`). `k == 0`: `v == 0 -> domain_error`, else `Rat(1)`. `k == 1`: returns `Qty` unchanged. Otherwise, **unified evaluation order (identical in D2 & D3)**: first compute `v_si = v * unit.scale_to_si` (post-checking `<= 1,024` bits on `v_si`), then apply the $O(1)$ `abs(k)` pre-flight bit guard (§6.1) to `v_si` BEFORE computing `v_si ** k` (post-checking `<= 1,024` bits) in the coherent SI canonical unit for `[d * k]`.
  5. **Functions, Percentages, Calendar & `OutputMod` Static Domains**:
     - All 6 functions `{abs, min, max, floor, ceil, sqrt}` accept **dimensionless `Rat` ONLY** (arity 1 for `abs`/`floor`/`ceil`/`sqrt`; arity `2..16` for `min`/`max`; `Qty`/`TempAbs`/`Date`/`Weekday` -> `type_error`).
     - `percent_op`: for `of`/`inc`/`dec`, `left` is `Rat` or linear `Qty(dim)` (never `TempAbs`/`Date`/`Weekday` -> `type_error`), `right` is `rat_lit(..., raw_format="pct")` (`Rat`), result type equals `type(left)`. For `what_pct`, BOTH `left` and `right` are `Rat` OR BOTH are linear `Qty(dim)` of the same `dim` (normalized to coherent SI ratio, returning dimensionless `Rat`).
     - `OutputMod` is permitted ONLY on `Rat` or linear/temp `Qty` (`Date`/`Weekday` -> `type_error`); `"in binary"` is permitted ONLY on `Rat` (`Qty`/`TempAbs`/`Date`/`Weekday` -> `type_error`; fractional `Rat` -> `domain_error`).
  6. **Strict SSA `let_seq`**: `1..8` bindings, no rebinding, no shadowing any grammar keyword, function name, unit symbol/alias, or reserved ambiguous letter `{"d", "l", "t"}`, and every binding MUST be referenced $\ge 1$ time in a downstream binding or `body` (zero dead/unused bindings).

### 5.2 Canonical 14-Node Typed IR Catalog (`certificate["ir"]`) & Deterministic Span Rules
Every rational `(num, den)` is canonical base-10 ASCII (`num` matches `^(?:0|-?[1-9][0-9]*)$`, `den` matches `^[1-9][0-9]*$`, `gcd(|num|, den) == 1`, `den >= 1`, `bit_length <= 1024`). Every node carries exact closed keys + `"span": [start, end]`.

| # | `"node"` | Exact Closed Keys | Semantics, Canonical Slot Order & Child `ir_path` Suffixes |
|---:|---|---|---|
| 1 | `"rat_lit"` | `{"node", "num", "den", "raw_format", "span"}` | Reduced rational; `raw_format` in `{"int","dec","sci","pct","frac"}`. `PERCENT_LIT` `P%` stores already-divided `P/100` (`15% -> num:"3", den:"20", raw_format:"pct"`). `UnspacedFrac` `a/b` (inside `ScalarLit`) checks `b != 0` (`domain_error`) and emits reduced `rat_lit(a//g, b//g, "frac")`. |
| 2 | `"date_lit"` | `{"node", "iso", "span"}` | Valid proleptic Gregorian `"YYYY-MM-DD"` (`0001-01-01..9999-12-31`). Appears ONLY inside `date_offset`, `date_diff`, `weekday`. |
| 3 | `"unit_lit"` | `{"node", "canonical", "dim", "span"}` | **Non-evaluable metadata leaf** embedded in `quantity.unit` & `convert.target_unit` (`dim` = 5-int list, strictly `dim != [0,0,0,0,0]`). |
| 4 | `"unary"` | `{"node", "op", "arg", "span"}` | `op` in `{"neg","pos"}`; child `.arg`. |
| 5 | `"binary"` | `{"node", "op", "left", "right", "span"}` | `op` in `{"add","sub","mul","div","mod","pow"}`; children `.left`, `.right`. |
| 6 | `"func"` | `{"node", "name", "args", "span"}` | `name` in `{"abs","min","max","floor","ceil","sqrt"}`; children `.args[k]` (arity 1, or 2..16 for `min`/`max`). |
| 7 | `"quantity"` | `{"node", "expr", "unit", "is_temp_abs", "span"}` | Binds `.expr` to `unit_lit`; `is_temp_abs: bool` separates affine `TempAbs` (`true`) from linear `Qty` (`false`). |
| 8 | `"convert"` | `{"node", "value", "target_unit", "is_temp_abs", "span"}` | Converts `.value` to `target_unit` (`unit_lit`); `is_temp_abs: bool` selects affine (`true`) vs linear (`false`). |
| 9 | `"percent_op"` | `{"node", "op", "left", "right", "span"}` | `op` in `{"of","inc","dec","what_pct"}`; children `.left`, `.right`. **Canonical slot lock**: for `of`/`inc`/`dec`, `left` = base `X` and `right` = already-scaled rate `r` (`P/100`, `rat_lit("pct")`) regardless of surface order (`15% off 200` and `200 decreased by 15%` both bind `left=200, right=3/20`); for `what_pct`, `left` = part `X` and `right` = whole `Y` (`What percent of 80 is 20?` and `20 is what percent of 80?` both bind `left=20, right=80`). |
| 10 | `"date_offset"` | `{"node", "base_date", "delta", "unit", "sign", "span"}` | `unit` in `{"days","weeks"}`, `sign` in `{1, -1}`; children `.base_date`, `.delta`. |
| 11 | `"date_diff"` | `{"node", "left_date", "right_date", "mode", "span"}` | `mode` in `{"abs","weekdays"}` *(no `"signed"`)*; children `.left_date`, `.right_date`. |
| 12 | `"weekday"` | `{"node", "date", "span"}` | Proleptic Gregorian weekday (`Monday`..`Sunday`); child `.date`. |
| 13 | `"let_seq"` | `{"node", "bindings", "body", "span"}` | `bindings`: `1..8` `{"name","expr","span"}` (step paths `.bindings[j]` & `.bindings[j].expr`); final `.body`. |
| 14 | `"var_ref"` | `{"node", "name", "span"}` | Lexical ref to prior `let_seq` binding; `inputs` points strictly to that `bind_var` step ID. |

**Exact Clean-Room Span Boundary Table (Identical in D2 & D3)**:
1. Every `[s, e]` satisfies `type(s) is int and type(e) is int and 0 <= s < e <= len(question)` on unmodified `question`, parent containment `parent.start <= child.start < child.end <= parent.end`, and **unordered pairwise disjointness** across distinct children (`c_i.end <= c_j.start or c_j.end <= c_i.start`).
2. **Leaves**:
   - `rat_lit` / `date_lit` / `var_ref`: `[tok.start, tok.end]` (`UnspacedFrac` `a/b`: `[a.start, b.end]`; `squared`/`cubed` synthesized `rat_lit("2"|"3")`: `[kw.start, kw.end]`).
   - `unit_lit`: `[deg.start if deg else first_unit_tok.start, last_unit_tok.end]` (**includes** leading `°` when present; for parenthesized `UnitDenom` such as `100 m / (s * s)`, `last_unit_tok` is the closing `')'` of `UnitExpr`, anchoring `unit_lit.span[1] = rparen.end` identically in D2 & D3).
3. **Folded Signed `TempLit` (`-40 °C`, `+40 °C`, `-1/2 °C`, strictly adjacent `sign.end == scalar.start`)**:
   - Inner `rat_lit` (with signed magnitude): `[sign.start, scalar.end]` (cleanly disjoint from `unit_lit`).
   - Outer `quantity`: `[sign.start, unit_lit.end]`.
4. **Parentheses**: `(Expr)` / `(PercentPhrase)` strips outer `(` and `)` from the inner node's span; enclosing operators compute their span from the stripped child spans (`[min(child/op starts), max(child/op ends)]`).
5. **Composite & Frame Roots** (ALL exclude outer frame leads `"What is"`, `"How much is"`, `"Convert"`, `"How many..."`, `"What date is"`, `"What day of the week is"`, `"What percent of"`, trailing `OutputMod`, and trailing `?`/`.`):
   - `unary`: `[op.start, arg.end]`; `binary`: `[left.start, right.end]` (`squared`/`cubed`: `[left.start, kw.end]`); `func`: `[name.start, rparen.end]`; `quantity`: `[expr.start, unit_lit.end]`.
   - `convert`: `[min(value.start, target_unit.start), max(value.end, target_unit.end)]` (e.g. `"How many seconds in 2 hours?"` -> `[seconds.start, hours.end]`).
   - `percent_op`: `[min(left.start, right.start), max(left.end, right.end)]`.
   - `date_offset`: `[min(base_date.start, delta.start), max(base_date.end, delta.end)]`.
   - `date_diff`: `[left_date.start, right_date.end]`.
   - `weekday`: `[date.start, date.end]`.
   - `let_seq.bindings[j]`: `[let_tok.start, expr.end]` (excludes `;`); `let_seq` root: `[bindings[0].span[0], body.end]`.

---

## 6. Stage 4: Pure-Stdlib Exact Solver, Units, Calendar, Formatter & Unified Caps

### 6.1 Pure-Stdlib Exact Arithmetic Kernel (Zero SymPy, Zero `float`)
- **Exact Imports (D2)**: `fractions.Fraction`, `datetime.date`, `math.gcd`, `math.isqrt`, `types.MappingProxyType`, `dataclasses`, `json`, `hashlib`. Zero `float`, zero `sympy`, zero `re`, zero global `decimal.getcontext()` or `sys.set_int_max_str_digits()` mutation.
- **Exponentiation (`pow`)**: Dimensionless integer exponent ONLY (`exp.denominator == 1`, `abs(exp) <= 64`; rational non-integer numeric exponents -> `non_exact_result`; dimensional/non-numeric exponents -> `type_error`). `0 ** 0` -> `domain_error`; `0 ** (-k)` -> `domain_error`. **$O(1)$ Pre-Flight Bit Guard BEFORE `**` (using `abs(k)`, NEVER signed `k`!)**:
  - For scalar `Fraction(a, b) ** k`, reject (`resource_limit_exceeded`) if `(abs(a) > 1 and abs(k) * (abs(a).bit_length() - 1) > 1024)` OR `(b > 1 and abs(k) * (b.bit_length() - 1) > 1024)`.
  - For `Qty ** k`, enforce `abs(k) <= 6`, `all(abs(d * k) <= 6)`, compute `v_si = v * unit.scale_to_si` (post-checking `<= 1,024` bits on `v_si`), and apply the **identical `abs(k)` pre-flight bit guard to `v_si` (`num` & `den`) BEFORE `v_si ** k`** (identically in D2 & D3, matching §5.1 #4).
  - Post-check `abs(num).bit_length() <= 1024` and `den.bit_length() <= 1024` on EVERY operation (arithmetic, compound `UnitExpr` `scale_to_si` accumulation, and `unit_convert_linear` `factor` computation!).
- **Modulo (`mod`)**: Strictly non-negative integers with positive integer divisor (`a.den == 1, b.den == 1, a >= 0, b > 0`); `b == 0` -> `domain_error`; negative/non-integer -> `ambiguous_input`.
- **Exact `sqrt(x)`**: Dimensionless `Fraction(a, b)` with `a >= 0` (`a < 0` -> `domain_error`). `ra = isqrt(a)`, `rb = isqrt(b)`; exact iff `ra*ra == a and rb*rb == b`, else strictly decline (`non_exact_result`) — never approximate irrationals even with rounding clauses!
- **Percentages (Zero Double-Division — `right` is Already `P/100`)**:
  - `pct_of(left=X, right=r)` -> **`left * right`** (`240 * (3/20) = 36`)
  - `pct_inc(left=X, right=r)` -> **`left * (1 + right)`** (`200 * (23/20) = 230`)
  - `pct_dec(left=X, right=r)` -> **`left * (1 - right)`** (`200 * (17/20) = 170`)
  - `pct_what(left=X, right=Y)` -> **`(left / right) * 100`** (`Y == 0 -> domain_error`; `(20 / 80) * 100 = 25`; if both are linear `Qty(dim)`, uses coherent SI ratio `(X_si / Y_si) * 100`)

### 6.2 Compact Frozen-132 Prefix × Base Unit Registry, Closed `_WORD_UNITS`, Compound Formatting & 9-Entry Affine Temp Table
- **16 SI Prefixes** (case-sensitive exact `Fraction`, exponent `e`): `da` ($10^1$), `h` ($10^2$), `k` ($10^3$), `M` ($10^6$), `G` ($10^9$), `T` ($10^{12}$), `P` ($10^{15}$), `E` ($10^{18}$), `Z` ($10^{21}$), `Y` ($10^{24}$), `d` ($10^{-1}$), `c` ($10^{-2}$), `m` ($10^{-3}$), `u` ($10^{-6}$), `n` ($10^{-9}$), `p` ($10^{-12}$) × linear bases `m` (`[1,0,0,0,0]`, `1`), `g` (`[0,1,0,0,0]`, `1/1000`), `s` (`[0,0,1,0,0]`, `1`).
- **Data (`[0,0,0,0,1]`, base `bit = 1`, pure integer factors)**: `b` (`1`), `B` (`8`); decimal SI (`k, M, G, T, P, E, Z, Y` × `b`/`B`, lowercase `k` ONLY); binary IEC (`Ki, Mi, Gi, Ti, Pi, Ei` × `b`/`B`, powers $2^{10}..2^{60}$). Strictly decline `KB, Kb, mb, mB, dB, cB, hB, daB, nb, uB, pb` (`ambiguous_input`).
- **Exact 1959 International Non-SI & Derived Symbols**:
  - Length: `in` (`254/10000` m), `ft` (`3048/10000` m), `yd` (`9144/10000` m), `mi` (`1609344/1000` m), `nmi` (`1852` m).
  - Mass: `lb` (`45359237/100000000` kg), `oz` (`45359237/1600000000` kg — mass-only `M=1` so `10 oz to mL` -> `type_error`), `ozt` (`311034768/10000000000` kg), `short_ton` (`90718474/100000` kg), `long_ton` (`10160469088/10000000` kg), `tonne` (`1000` kg).
  - Time: `sec` (canon `"s"`, `1`), `min` (`60`), `h`/`hr` (canon `"h"`, `3600`), `day` (`86400`), `week` (`604800`).
  - Volume/Area/Derived: `L` (`1/1000` m³), `mL` (`1/1000000` m³), `us_gal` (`3785411784/10^12` m³), `imp_gal` (`454609/10^8` m³), `ha` (`10000` m²), `acre` (`40468564224/10^7` m²), `mph` (canon `"mi/h"`, `1609344/3600000` m/s), `kph`/`kmh` (canon `"km/h"`, `1000/3600` m/s), `Hz` (`1/s`), `N` (`kg*m/s^2`), `J` (`kg*m^2/s^2`), `W` (`kg*m^2/s^3`), `Pa` (`kg/(m*s^2)`).
  - Linear Temperature Deltas (`[0,0,0,1,0]`): `delta_K` (`1`), `delta_C` (`1`), `delta_F` (`5/9`).
  - Strictly decline bare `gal, qt, pt, fl oz, cup, tbsp, tsp, ton, t, l, d, month, year` (`ambiguous_input`).
- **Closed `_WORD_UNITS` English Alias Table (Zero Regexes — Exact Lowercase Token Match in Unit Context ONLY, Never in `L-ALNUM-GLUE`)**:
  - `meter`/`meters`/`metre`/`metres` -> `"m"`; `kilometer`/`kilometers`/`kilometre`/`kilometres` -> `"km"`; `centimeter`/`centimeters`/`centimetre`/`centimetres` -> `"cm"`; `millimeter`/`millimeters`/`millimetre`/`millimetres` -> `"mm"`
  - `inch`/`inches` -> `"in"`; `foot`/`feet` -> `"ft"`; `yard`/`yards` -> `"yd"`; `mile`/`miles` -> `"mi"`
  - `gram`/`grams` -> `"g"`; `kilogram`/`kilograms` -> `"kg"`; `milligram`/`milligrams` -> `"mg"`; `pound`/`pounds` -> `"lb"`; `ounce`/`ounces` -> `"oz"`
  - `second`/`seconds` -> `"s"`; `minute`/`minutes` -> `"min"`; `hour`/`hours` -> `"h"`; `day`/`days` -> `"day"`; `week`/`weeks` -> `"week"`
  - `liter`/`liters`/`litre`/`litres` -> `"L"`; `milliliter`/`milliliters`/`millilitre`/`millilitres` -> `"mL"`
  - `bit`/`bits` -> `"b"`; `byte`/`bytes` -> `"B"`
  - `celsius` -> `"C"`; `fahrenheit` -> `"F"`; `kelvin` -> `"K"`
- **Exact 10-Entry Foldable Whitelist (`scripts/reason_engine.py:652-676`)**: `_FOLDABLE_UNITS = frozenset({"km", "kg", "lb", "oz", "ft", "mi", "min", "cm", "dm", "ks"})`. Fold `raw -> raw.lower()` ONLY when `raw.lower() in _FOLDABLE_UNITS` AND (`raw == raw.upper()` OR `raw == raw[0].upper() + raw[1:].lower()`), covering all 12 frozen-132 tested `tools-wl-*` tokens while strictly declining all 54 `tools-case-*` traps (`MM, MG, PM, MS, M, G, S, H, kM, cM, dM, kG, mI`, etc.) as `ambiguous_input`.
- **Canonical Compound Unit String Format, Non-Zero Dimension Guard & `scale_to_si` Bit Guard**:
  - For any parsed `UnitExpr` / `unit_lit`, compute exact `dim = [L,M,T,Theta,Data]` and `scale_to_si` enforcing `MAX_UNIT_TERMS = 6`, `MAX_DIM_EXPONENT = 6`, **`dim != [0, 0, 0, 0, 0]`** (rejecting dimensionless compounds such as `km/m`, `m/m`, `m/in`, `s*Hz` as **`type_error`** in BOTH D2 & D3!), and `MAX_INT_BITS = 1024` (with `abs(exp)` pre-flight bit guard before every factor power and post-check after every factor multiply/divide; also enforce `MAX_INT_BITS = 1024` on `factor = src_scale / dst_scale` in `unit_convert_linear`).
  - **Coherent SI Canonical Unit String (for derived non-zero `dim` vector `[L, M, T, Theta, Data] != [0,0,0,0,0]`)**: Fixed axis symbols `("m", "kg", "s", "delta_K", "bit")`. Numerator = `[f"{sym}^{e}" if e > 1 else sym for sym, e in axes if e > 0]` joined by `"*"`. Denominator = `[f"{sym}^{-e}" if -e > 1 else sym for sym, e in axes if e < 0]` joined by `"*"`. If both non-empty: `f"{num}/({den})"` when `> 1` denominator factor else `f"{num}/{den}"`; if numerator empty: `f"1/({den})"` or `f"1/{den}"`; if denominator empty: `num`. Examples: `"m/s"`, `"m^2"`, `"kg*m/s^2"`, `"1/s"`, `"kg/(m*s^2)"`.
  - **Parsed `UnitExpr` Canonical String**: Preserve exact parsed numerator/denominator canonical atom symbols joined by `"*"` and optional `"/"` (parenthesizing multi-factor denominator; omitting `^1`; mapping `kph`/`kmh` -> `"km/h"`, `mph` -> `"mi/h"`, `sec` -> `"s"`, `hr` -> `"h"`, and `_WORD_UNITS` -> canonical symbol).
- **Exact 9-Entry Affine Temperature Table (`out = in * scale + offset`, enforcing $T_K \ge 0$ on BOTH input & output)**:

| `(src_scale, dst_scale)` | `scale_num / scale_den` | `offset_num / offset_den` | Exact Normal Form `out = in * scale + offset` |
|---|---|---|---|
| `("C", "C")`, `("F", "F")`, `("K", "K")` | `"1" / "1"` | `"0" / "1"` | `in` |
| `("C", "F")` | `"9" / "5"` | `"32" / "1"` | `in * 9/5 + 32` |
| `("F", "C")` | `"5" / "9"` | `"-160" / "9"` | `in * 5/9 - 160/9` |
| `("C", "K")` | `"1" / "1"` | `"5463" / "20"` | `in + 273.15` |
| `("K", "C")` | `"1" / "1"` | `"-5463" / "20"` | `in - 273.15` |
| `("F", "K")` | `"5" / "9"` | `"45967" / "180"` | `in * 5/9 + 45967/180` |
| `("K", "F")` | `"9" / "5"` | `"-45967" / "100"` | `in * 9/5 - 45967/100` |

### 6.3 Proleptic Gregorian Calendar & $O(1)$ `excluding weekends` Engine
- Domain: `datetime.date(1, 1, 1)` (`ordinal=1`, Monday) .. `datetime.date(9999, 12, 31)` (`ordinal=3_652_059`).
- `date_offset(d, n, unit, sign)`: `ord_out = d.toordinal() + sign * (7 * n if unit == "weeks" else n)`; requires `1 <= ord_out <= 3_652_059`.
- `date_diff(d1, d2, mode)` (`mode in {"abs", "weekdays"}`):
  - `"abs"`: `abs(d2.toordinal() - d1.toordinal())`.
  - `"weekdays"` (`excluding weekends`): `lo, hi = (d1, d2) if d1 <= d2 else (d2, d1)`; `full_w, rem = divmod(hi.toordinal() - lo.toordinal(), 7)`; `wd0 = (lo.toordinal() - 1) % 7`; `count = full_w * 5 + sum(1 for i in range(rem) if (wd0 + i) % 7 < 5)` (verified `2026-11-02..2026-11-20` = `"14"`, matching `tools-t-weekends`).
- `weekday(d)`: `WEEKDAYS[(d.toordinal() - 1) % 7]` (`"Monday"`..`"Sunday"`).

### 6.4 Canonical Bare-Numeric Answer Formatter & `OutputMod` `format_spec` Table
- **ASCII Invariant**: `1 <= len(answer) <= 384`, `all(0x20 <= ord(c) <= 0x7E for c in answer)`. Never emits `+`, commas, `-0`, `-0.00`, `.0` on exact integers, or scientific notation.
- **Terminating Decimal Expansion**: Reduced `p/q` terminates iff stripping $2^a 5^b$ from `q` leaves `1` AND `max(a, b) <= 24`; scaled integer expansion produces leading zero (`0.5`) and strips trailing zeros (`0.3`).
- **Pure-Integer `divmod` Rounding (Zero Double-Rounding)**: `"HALF_UP"` (default: tie rounds away from zero, `2.345 -> 2.35`, `-2.345 -> -2.35`), `"HALF_EVEN"` (explicit opt-in), `"FLOOR"` (`"rounded down"`), `"CEIL"` (`"rounded up"`). Fixed-width `d` digits when `d > 0` (`"0.50"`), integer when `d == 0` (`"37"`), negative zero normalized (`"-0.00" -> "0.00"`).
- **Bare Binary (`"in binary"`)**: Requires exact integer `Rat` (`den == 1`, else `domain_error`); emits `("-" if n < 0 else "") + format(abs(n), "b")` with NO `0b` prefix (`"100"`, `"1000"`, `"-101"`).
- **Pinned IR Predicate `had_decimal_or_pct_literal`**: Strictly `any(node["raw_format"] in {"dec", "pct"} for all rat_lit nodes in ir)` (pure IR predicate; `raw_format == "sci"` does **NOT** trigger decimal preference — so `"What is 1.5e2 / 4?" -> "75/2"` and `"1e-2 + 1" -> "101/100"` unless `"as a decimal"` is requested, guaranteeing 100% D2==D3 parity).
- **Deterministic Base `format_spec` Derivation (Before `OutputMod` Override)**:
  - `convert` (target-specified): `style="bare_number", prefer_decimal=True, force_decimal=False, unit_display=None` (`"3000"`, `"212"`, `"200/9"`, `"0.375"`, `"1073.741824"`).
  - `date_diff`: `style="bare_number", prefer_decimal=False, force_decimal=False, unit_display=None` (`"26"`, `"14"`).
  - `percent_op(op="what_pct")`: `style="bare_number", prefer_decimal=True, force_decimal=False, unit_display=None` (`"25"`).
  - `percent_op(op in {"of","inc","dec"})` / pure arithmetic returning `Rat`: `style="bare_number", prefer_decimal=had_decimal_or_pct_literal, force_decimal=False, unit_display=None`.
  - Targetless same-unit/compound arithmetic or `TempAbs`/`TempDelta` returning `Qty` or `TempAbs`: `style="quantity", prefer_decimal=had_decimal_or_pct_literal, force_decimal=False, unit_display=result["unit"]` (or `result["scale"]` for `TempAbs`; e.g., `"5 km"`, `"50 km/h"`, `"60 delta_C"`, `"25 C"`).
  - `date_offset`: `style="date_iso"` (`"YYYY-MM-DD"`), all flags `False`/`None`.
  - `weekday`: `style="weekday"` (`"Friday"`), all flags `False`/`None`.
  - `let_seq`: inherits base `format_spec` from `body` (with `had_decimal_or_pct_literal` scanning entire `let_seq`).
- **Deterministic `OutputMod` Overrides**:
  - `"as a decimal"` / `"in decimal"`: `prefer_decimal=True, force_decimal=True` (non-terminating -> `non_exact_result`).
  - `"as a fraction"` / `"in fraction"`: `prefer_decimal=False, force_decimal=False` (overrides `had_decimal_or_pct_literal` & conversion default so `"Convert 3 b to B as a fraction." -> "3/8"`).
  - `"in binary"`: `style="binary", prefer_decimal=False, force_decimal=False, unit_display=None` (`Rat` only; non-`Rat` -> `type_error`).
  - `"rounded down"`: `rounding_mode="FLOOR", rounding_places=0`.
  - `"rounded up"`: `rounding_mode="CEIL", rounding_places=0`.
  - `"round(ed) to whole (degree|degrees|integer|number)"`: `rounding_mode="HALF_UP", rounding_places=0`.
  - `"round(ed) to N (decimal place(s)|places) [half even | banker's rounding]"`: `rounding_mode="HALF_EVEN"` if explicit else `"HALF_UP"`, `rounding_places=N` (`0 <= N <= 12`).

### 6.5 Unified Resource & DoS Cap Table (100% Identical in D2 & D3)

| Constant | Value | Enforcement & Empirical Margin |
|---|---:|---|
| `MAX_INPUT_CHARS` | `512` | Stage 0 hygiene before scanning |
| `MAX_INPUT_BYTES` | `1_536` | Exact `512 * 3` max UTF-8 width for allowed 3-byte symbols (`−`, `∙`, `’`, `‘`) |
| `MAX_TOKENS` | `128` | Stage 1 DFA lexer (excluding `EOF`) |
| `MAX_AST_DEPTH` | `16` | Stage 2 parser & Stage 3 evaluator |
| `MAX_AST_NODES` | `64` | Total **evaluable** AST/IR nodes — **INCLUDING** each `let_seq.bindings[j]` (`bind_var`), **EXCLUDING** `unit_lit` leaves — guaranteeing `len(steps) == len(evaluable_nodes) <= 64` |
| `MAX_LET_BINDINGS` | `8` | Max `;`-separated SSA bindings in `let_seq` |
| `MAX_STEPS` | `64` | Max step ledger length (strictly `== len(evaluable_nodes)`) |
| `MAX_LITERAL_DIGITS` | `32` | Checked before `int()` conversion |
| `MAX_INT_BITS` | `1_024` | Max `abs(num).bit_length()` & `den.bit_length()` across arithmetic, compound `UnitExpr` `scale_to_si`, and `unit_convert_linear` `factor` (`<= 309` digits, `13.9×` under Python's `4300` limit) |
| `MAX_EXPONENT_ABS` | `64` | Integer exponents only + $O(1)$ `abs(k)` pre-flight bit guard on scalar base AND on `v_si = v * scale_to_si` for `Qty ** k` |
| `MAX_TERM_DEC_PLACES` | `24` | Exact terminating decimal ceiling (matches v1 `reason_engine.py:145`) |
| `MAX_DATE_DELTA_DAYS` | `3_652_058` | Exact full proleptic Gregorian span `0001-01-01 .. 9999-12-31` ($O(1)$ ordinal math) |
| `MAX_ANSWER_CHARS` | `384` | Enforced identically in D2 formatter (`resource_limit_exceeded`) & D3 Stage 1 |
| `MAX_CERT_JSON_BYTES` | `65_536` | D2 serialization boundary (`if len > 65_536: return _decline(...)`) & D3 Stage 1 zero-`json` running byte accumulator (64-step 1024-bit worst-case measured at `51,301` B in `1.319 ms`) |
| `MAX_JSON_DEPTH` | `40` | Iterative stack walker in D3 Stage 1 (worst-case valid depth at `AST_DEPTH=16` is `36..37 <= 40`; fixes false rejection of 11-nested `abs(...)` at depth `26`) |
| `MAX_CERT_NODES` | `4_096` | Companion sub-cap: total JSON dict/list items + active-path `id()` cycle guard (worst-case 21-term / 62-step quantity sum is `1,808 <= 4,096`, walking in `< 1.2 ms`; fixes false rejection of 12-term sums at `1,034`) |
| `MAX_DIM_EXPONENT` | `6` | Companion sub-cap: max `abs(d_i)` per dim axis & `abs(k)` in `qty**k` |
| `MAX_UNIT_TERMS` | `6` | Companion sub-cap: max atomic unit factors in compound unit |
| `MAX_ROUND_PLACES` | `12` | Companion sub-cap: valid range `0 <= rounding_places <= 12` |

---

## 7. Frozen `stage1_v2.cert.v1` Schema & Independent `<= 400`-LOC Zero-`re` Checker

### 7.1 Closed 11-Key Certificate Envelope (`stage1_v2.cert.v1`) & `query_kind` Table
Every object enforces exact closed keys (`set(obj.keys()) == EXPECTED`), exact primitive types (`type(v) in {dict, list, str, int, bool, type(None)}` — **zero `float`**, **zero subclasses**, **zero `bool`-as-`int`**), and canonical ASCII integer strings (`_is_canon_int_str`: `type(s) is str`, `"0"` or `"-?[1-9][0-9]*"`, rejecting `"+5"`, `"05"`, `"-0"`, `" 5"`, `"1_000"`, `"٥"`):

```json
{
  "schema_version": "stage1_v2.cert.v1",
  "provenance": "deterministic_stage1_v2",
  "verifier_required": true,
  "question": "<exact unmodified question str>",
  "question_sha256": "<64-char lowercase hex SHA-256 of UTF-8 question>",
  "query_kind": "arithmetic | unit_convert | date_offset | date_diff | weekday | percent | let_program",
  "ir": { "...Closed 14-Node Typed IR Root..." },
  "steps": [ { "id": "s0", "ir_path": "...", "op": "...", "inputs": [], "params": {}, "out": {} } ],
  "result": { "...Closed Zero-Redundancy Value..." },
  "format_spec": {
    "style": "bare_number | quantity | date_iso | weekday | binary",
    "prefer_decimal": false,
    "force_decimal": false,
    "unit_display": null,
    "rounding_mode": null,
    "rounding_places": null
  },
  "answer": "<exact printable-ASCII canonical answer str>"
}
```

**Exact Deterministic `root_ir["node"] -> query_kind` Mapping**:

| `ir["node"]` | `query_kind` | Example |
|---|---|---|
| `"let_seq"` | `"let_program"` | `"let x = 5; x + 2"` |
| `"convert"` | `"unit_convert"` | `"How much is 64 MB in Mb?"`, `"5 km to m"` |
| `"date_offset"` | `"date_offset"` | `"What date is 14 days after 2026-11-27?"` |
| `"date_diff"` | `"date_diff"` | `"How many days between 2026-11-02 and 2026-11-20 excluding weekends?"` |
| `"weekday"` | `"weekday"` | `"Weekday of 2026-11-27."` |
| `"percent_op"` | `"percent"` | `"What is 15% of 240?"`, `"What percent of 80 is 20?"` |
| All other root nodes (`"binary"`, `"unary"`, `"func"`, `"quantity"`, `"rat_lit"`) | `"arithmetic"` | `"(15% of 240) + 12"`, `"2 km + 3 km"`, `"What is 2 + 2 in binary?"` |

**Six Zero-Redundancy Canonical `Value` Encodings**:
- `{"type": "rat", "num": "<int_str>", "den": "<pos_int_str>"}` (`gcd == 1`)
- `{"type": "qty", "num": "<int_str>", "den": "<pos_int_str>", "unit": "<canonical_ascii>", "dim": [L, M, T, Theta, Data]}` (`dim != [0,0,0,0,0]`)
- `{"type": "temp_abs", "num": "<int_str>", "den": "<pos_int_str>", "scale": "C" | "F" | "K"}` ($T_K \ge 0$)
- `{"type": "date", "iso": "YYYY-MM-DD"}`
- `{"type": "days", "count": "<int_str>"}` (`0 <= count <= 3_652_058`)
- `{"type": "weekday", "name": "Monday" | ... | "Sunday"}`

**Deterministic Canonical Post-Order Step Mapping (`steps[i]` exact 6 keys: `id`, `ir_path`, `op`, `inputs`, `params`, `out`)**:
Steps MUST appear in exact deterministic **canonical post-order** (`canonical_postorder(expected_ir, "$")`): children visited in exact field order below before their parent (`let_seq` visits `bindings[0].expr`, `bindings[0]`, ..., `bindings[m-1].expr`, `bindings[m-1]` in declaration order, then `body`, then `let_seq`).

| IR Node (`ir_path = p`) | Canonical Child Visit Order | Step `op` | `inputs` | Closed `params` (Exact Equations) |
|---|---|---|---|---|
| `rat_lit` | *(leaf)* | `"lit_rat"` | `[]` | `{}` |
| `date_lit` | *(leaf)* | `"lit_date"` | `[]` | `{}` |
| `unary` | `.arg` | `"unary_neg"` / `"unary_pos"` | `[step(p.arg)]` | `{}` |
| `binary` | `.left`, `.right` | `"add"\|"sub"\|"mul"\|"div"\|"mod"\|"pow"` | `[step(p.left), step(p.right)]` | `{}` |
| `func` | `.args[0]`, ..., `.args[k-1]` | `"func_abs"\|"func_min"\|"func_max"\|"func_floor"\|"func_ceil"\|"func_sqrt"` | `[step(p.args[k])...]` | **`{}`** *(strictly empty for all 6 funcs incl. `func_sqrt`: verifier directly verifies `out >= 0` & `out * out == in`)* |
| `quantity` | `.expr` *(skip `unit_lit`)* | `"make_qty"` / `"make_temp_abs"` | `[step(p.expr)]` | `{"unit": canonical, "dim": [...]}` |
| `convert` | `.value` *(skip `target_unit`)* | `"unit_convert_linear"` / `"unit_convert_affine"` | `[step(p.value)]` | **Linear**: `{"src_unit","dst_unit","dim","factor_num","factor_den"}` where `factor = src_scale / dst_scale` (reduced positive, `<= 1024b`) and **`out = in * factor`**. **Affine**: `{"src_scale","dst_scale","scale_num","scale_den","offset_num","offset_den"}` matching §6.2 9-entry table and **`out = in * scale + offset`**. |
| `percent_op` | `.left`, `.right` | `"pct_of"\|"pct_inc"\|"pct_dec"\|"pct_what"` | `[step(p.left), step(p.right)]` | `{}` |
| `date_offset` | `.base_date`, `.delta` | `"date_offset"` | `[step(p.base_date), step(p.delta)]` | `{"unit": "days"\|"weeks", "sign": 1\|-1}` |
| `date_diff` | `.left_date`, `.right_date` | `"date_diff"` | `[step(p.left_date), step(p.right_date)]` | `{"mode": "abs"\|"weekdays"}` |
| `weekday` | `.date` | `"weekday"` | `[step(p.date)]` | `{}` |
| `let_seq.bindings[j]` | `.bindings[j].expr` | `"bind_var"` *(at `f"{p}.bindings[{j}]"`)* | `[step(p.bindings[j].expr)]` | `{"name": name}` *(MUST be consumed $\ge 1$ time)* |
| `let_seq` | `.bindings[0..m-1]`, `.body` | `"seq_return"` *(at `p`)* | `[step(p.body)]` | `{"binding_steps": [step(p.bindings[0]), ...]}` *(strictly ordered!)* |
| `var_ref` | *(leaf)* | `"ref_var"` | `[bind_step_id]` | `{"name": name}` *(Stage 3 verifies `steps[inputs[0]]["op"] == "bind_var"` and `steps[inputs[0]]["params"]["name"] == name`)* |

*(Metadata leaf `unit_lit` is embedded inline inside `quantity`/`convert` and emits no standalone step.)*

### 7.2 Strictly Independent `<= 400`-LOC Zero-`re` Zero-`json` Checker (`stage1_v2_checker.py`)
- **Permitted Imports ONLY**: `datetime.date`, `fractions.Fraction`, `hashlib.sha256`, `math.gcd`, `math.isqrt`, `types.MappingProxyType`. **ZERO `re`, ZERO `json`, ZERO `sympy`, ZERO `stage1_v2_parser`, ZERO `os`/`sys`/`pathlib`/`importlib`/`io`/`socket`/`eval`/`exec`.**
- **Consolidated 4-Stage Fail-Closed Pipeline**:
  1. **Stage 1 (Entry, Non-Mutation, Hygiene, Iterative Cycle/Depth/Node/Zero-`json` Byte-Cap Walker & Provenance)**:
     - Outer `try...except Exception: return False`; exact `type()` guards; non-mutation; surrogate & allowlist check BEFORE `encode("utf-8")`; strictly printable ASCII `answer` (`1..384`).
     - Single iterative explicit-stack walker tracking active-path `seen_ids: set[int]` cycle guard, `depth <= 40`, `nodes <= 4_096`, strict `type(v)` checks (zero `float`/subclasses/`bool`-as-`int`), `abs(int_v) <= 10**9` before `str(int_v)` (preventing huge-int DoS), AND a **deterministic running JSON/UTF-8 byte-budget accumulator `est_bytes <= 65_536`**:
       - **Pre-loop container & key bounds**: BEFORE iterating any `list`/`dict` of length `n = len(val)`, check `nodes + n > MAX_CERT_NODES (4_096)` and charge container separator overhead (`2 + 2*n + 2*(n-1)` for `dict`, `2 + 2*(n-1)` for `list` when `n > 0`, else `2`, matching `json.dumps(..., allow_nan=False, sort_keys=True)` `(', ', ': ')`) to `est_bytes`; for `dict`, apply identical `type(k) is str` + `len(k) > 65_536` + string `est_bytes` accounting to every key `k` before recursing on values.
       - **Exact `ensure_ascii=True` string byte formula**: reject any `str` with `len(s) > 65_536` in $O(1)$ before scanning, then add `2 + sum(1 if 0x20 <= ord(c) <= 0x7E and c not in '"\\' else (2 if c in '"\\' else (12 if ord(c) > 0xFFFF else 6)) for c in s)` (exact byte-for-byte on all BMP AND astral Unicode) — defeating 50 MB strings, 50 MB keys, 10M-element lists, and 100K-key dicts in `< 0.1 ms` with ZERO `import json`.
     - Closed 11-key envelope + `schema_version == "stage1_v2.cert.v1"` + `provenance == "deterministic_stage1_v2"` + `verifier_required is True` + exact `question` & `question_sha256`.
  2. **Stage 2 (Independent Zero-`re` Data-Driven DFA Lexer & Whole-Question Re-Parse)**:
     - Table-driven linear DFA lexer + left-factored LL(k)/Pratt parser independently derives `(expected_query_kind, expected_ir, expected_format_spec)` from `question` alone (enforcing `unit_lit.dim != [0,0,0,0,0]`, Predicate #6(b) unparenthesized `QuantityLit` `^`/`**` guard, `is_unit_atom` `!= '('` guard, and all §3–§6 locks); asserts exact `_strict_eq` match against `cert["query_kind"]`, `cert["ir"]`, `cert["format_spec"]`, and exact §5.2 span containment & unordered pairwise disjointness.
  3. **Stage 3 (Deterministic Canonical Post-Order `ir_path` Bijection Audit & Exact Replay)**:
     - Generates exact ordered `expected_order = canonical_postorder(expected_ir, "$")`; enforces `1 <= len(steps) <= 64` and `len(steps) == len(expected_order)`.
     - Iterates `i, (path, node) in enumerate(expected_order)`: enforces `step["id"] == f"s{i}"`, `step["ir_path"] == path` (defeating ALL T8 step-reordering bypasses!), exact `op`, exact `inputs` (for `var_ref`, enforcing `steps[inputs[0]]["op"] == "bind_var"` and `params["name"] == node["name"]`; for `seq_return`, enforcing exact ordered `binding_steps`), exact `params` (`func_sqrt: {}`, linear `out = in * factor`, 9-entry affine `out = in * scale + offset`), `dim != [0,0,0,0,0]` on every `qty`/`unit_lit`, exact arithmetic/unit/calendar/unified `v_si = v * scale_to_si` + `abs(k)` pre-flight bit guards/`T_K >= 0`/`0**0`/neg-`mod`/`isqrt`/`weekdays` checks, zero unused `bind_var`, and `_strict_eq(steps[-1]["out"], cert["result"])`.
  4. **Stage 4 (Independent Canonical Formatting & Dual Binding)**:
     - Formats `(cert["result"], expected_format_spec)` using pure-integer base-10/base-2/fraction/`divmod`-rounding logic; asserts `1 <= len(expected) <= 384`, `cert["answer"] == expected`, and `answer == expected`; returns `True`.

### 7.3 Proven Data-Driven Physical Line Budget (`wc -l stage1_v2_checker.py <= 400`) & Governance Rule
Rather than hand-unrolling redundant prose parser branches, `stage1_v2_checker.py` uses a **data-driven table architecture** (compact prefix×base generator, `_WORD_UNITS` / `_FOLDABLE_UNITS` / 9-entry `AFFINE` tuples, phrase-table frame matcher `_match_phrases(toks, pos, table)`, unified Pratt `PREC` table, and deterministic `canonical_postorder` generator):

| Section | Physical LOC | Data-Driven Scope Covered (100% Readable, Zero Code-Golfing) |
|---|---:|---|
| 1. Header, imports & unified constants | 24 | 6 stdlib imports (zero `re`, zero `json`), all 19 unified caps, closed key sets, `SYM_MAP` |
| 2. Compact Unit, `_WORD_UNITS`, `_FOLDABLE_UNITS` & 9-Entry Affine Tables | 41 | 16 SI prefixes (`(p, exp10)`), 6 IEC prefixes (`(p, exp2)`), non-SI/derived/delta dict, closed `_WORD_UNITS`, 10-entry `_FOLDABLE_UNITS`, 9-entry `AFFINE`, unit lookup (`dim != [0,0,0,0,0]`) + coherent-SI formatter |
| 3. Stage 1: Hygiene, Surrogates, `_is_canon_int_str`, Iterative Cycle/Byte-Cap Walker & Provenance | 51 | ASCII int-str, surrogate-before-UTF-8 hygiene, iterative active-path `id()` cycle + `depth<=40` + pre-loop `nodes<=4096`/key-checked zero-`json` running `est_bytes<=65536` walker, `_strict_eq`, 11-key provenance |
| 4a. Stage 2a: Zero-`re` Linear DFA Lexer + 9 Quarantines | 48 | Single `while` DFA: `SYM_MAP`, `is_dot_eof` pre-advance, `DEC_LIT` (incl. `.5`), `L-LEADING-ZERO`, unified `-`/`−` `L-HYPHEN` (`DATE_ISO`), `L-SLASH-CHAIN`, `L-DOTTED-CODE`, `L-SCI`, strict `L-THOUSANDS`, `L-ALNUM-GLUE`, `L-PERCENT-MOD`, `_` unit/ident rule |
| 4b. Stage 2b: Table-Driven Frame/Pratt Whole-Parser + Spans/FormatSpec | 125 | Phrase-table frame matcher (`CALC_LEADS`, `CONV_LEADS`, `DATE_OFF_LEADS`, `WEEKDAY_LEADS`, `OUT_MODS`), unified Pratt `PREC` expr parser (`SPACED_X`, `LeadQuery`-only unified `-`/`−` lopsided+widened recursive-paren phone guard, `Scalar/Qty` & unparenthesized `QuantityLit ^/**` guards, `squared`/`cubed`), `UnitExpr` (`is_unit_atom` `!= '('` & `')'` span)/`CompoundOrExpr`/signed `TempLit`/static `c`/`f`/`in` LL(2), 6 funcs, `let_seq`, non-triviality/bare-ratio/span checks |
| 5. Stage 3: Deterministic Canonical Post-Order Bijection & Exact Replay | 72 | 12-line `canonical_postorder(ir, "$")` + 60-line sequential replay: exact `ir_path`/ordered `binding_steps`/`var_ref` name check, unified `v_si` + `abs(k)` pre-flight bit checks, compound `scale_to_si` 1024-bit & `dim != 0` guard, 9-entry affine, linear `out=in*factor`, `isqrt`/`0**0`/neg-`mod`/`weekdays`, zero dead `bind_var` |
| 6. Stage 4: Pure-Integer Formatter, `divmod` Rounding & Fail-Closed Entry | 31 | Terminating decimal `<=24`, `p/q`, `HALF_UP`/`HALF_EVEN`/`FLOOR`/`CEIL`, `"-0.00"->"0.00"`, bare binary, dual ASCII binding, `try/except Exception` |
| **TOTAL** | **392 LOC** | **Strictly `<= 400` physical lines (8-line margin; zero `re`, zero `json`, zero code-golfing)** |

> **Hard `<= 400`-LOC Fallback Governance Rule (Zero Code-Golfing / Zero Security Blind Spots)**: If during clean-room M3 implementation readable Python approaches `395` physical lines, implementers MUST **NEVER** code-golf (no multi-statement `;` compression, no unreadable lambdas) and MUST **NEVER** drop any Stage 1–4 security, hygiene, quarantine, or tamper check. Instead, M3 MUST execute the pre-approved **Tier-B Sugar Deferral Ladder** (deferring ONLY non-Frozen-132 convenience sugar to v2.1, synchronized identically in D1/D2/D3/D4, in strict order): **(1)** `WhatPercentFrame` secondary phrasing (`what_pct`, saves ~14 LOC) — and if only ~10–15 LOC is needed, optional minor non-Frozen-132 phrasing aliases (`What's the date`, etc.) before `let_seq`, **(2)** `let_seq` multi-step programs (saves ~28 LOC), **(3)** parenthesized multi-factor `UnitDenom` (`(s * s)`, saves ~8 LOC) — preserving 100% of Frozen-132, all 8 Non-Negotiable Gates, all 9 quarantines, and all 24 tamper classes with zero blind spots.

### 7.4 24-Class Tamper-Resistance Proof (Gate 6: `checker_accepts_tampered == 0`)
- **T1–T10** (Wrong operand, sign flip, unit swap/case attack, conversion factor tweak, rounding/tie-break tamper, step deletion, dead/unused-binding injection, **step reorder / `binding_steps` permutation / `var_ref` cross-binding forgery / cycle**, intermediate value tamper, coincidental op forgery `2+2 -> 2*2`): defeated by Stages 2 & 3 (strict canonical post-order `ir_path` + `var_ref` `bind_var` name match).
- **T11–T15** (Answer mismatch/whitespace/non-ASCII `answer`, question swap/hash-recomputed replay, synthetic cert on declined prompt, provenance injection/Gate 8 bypass, extra/missing keys/version drift): defeated by Stages 1, 2 & 4.
- **T16–T20** (`bool`/`float`/`NaN`/`Inf` confusion, non-canonical `2/4` or `den <= 0`, partial-parse/span shift or overlap, BOM/ZWSP/bidi/homoglyph/surrogate smuggling, nesting `> 40` / nodes `> 4096` / 50 MB string or key / 10M list / huge-int / exponent / bit-length DoS): defeated by Stages 1, 2 & 3.
- **T21 (Hostile Python Subclasses)**: `EvilInt`/`EvilStr`/`EvilDict`/`EvilList` overriding `__eq__` -> defeated by Stage 1 exact `type(v) is T`.
- **T22 (Non-Canonical String-Integer Encoding)**: `"+1"`, `"05"`, `"-0"`, `" 1"`, `"1_000"`, Arabic-Indic `"٥"` in `num`/`den`/`count` -> defeated by ASCII-only `_is_canon_int_str`.
- **T23 (Coordinated `format_spec` + `answer` Tamper)**: Mutating `prefer_decimal`/`rounding_mode`/`rounding_places`/`style` together with `answer` -> defeated by Stage 2 independent `expected_format_spec` equality.
- **T24 (Invalid Domain-Semantics Forgery & Cyclic Container)**: Forging `0**0=1`, `-7 mod 3=2`, `-300 C -> -26.85 K`, `sqrt(4)` negative root, `unit_lit` with `dim=[0,0,0,0,0]`, or in-memory cyclic `cert["ir"] = cert` -> defeated by Stage 1 active-path `id()` cycle guard & Stage 2/3 domain guards.
