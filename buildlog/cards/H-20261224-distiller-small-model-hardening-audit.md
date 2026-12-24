# Hypothesis card: distiller small-model parsing/retry/schema hardening (audit prototype)

- Card id: H-20261224-distiller-small-model-hardening-audit
- Author bot: cursor cloud agent (coordinator-launched audit)
- Area: distiller
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search small-model distiller`, `search distill repair`, `search json` — no prior entries cover the three failure modes below. DE-* not relevant: this touches `scripts/ollama_refinery.py` parsing helpers only, not harness, gates, pins or vault IO.

## 1. Hypothesis (one sentence)

If `_json_object_text` tracks JSON string context, `_rows_from_output` accepts a single top-level atom-shaped object, and `_documents_from_json` routes its input through the same context-aware extractor, then three deterministic small-model output shapes that currently return 0 schema rows (brace-inside-string, single-atom-object, prose-wrapped fenced JSON) will land 1 schema row each, and `scripts/fifth_pass_tests.py` plus `scripts/test_all.py` (zero-cost subset: doctor, system_safety_tests, phase2-4, fifth_pass, reason_engine, speed_restore) show zero regressions.

## 2. Gates (fixed now)

- Hard gates (any failure = FAILED):
  - Three new deterministic unit tests (one per failure mode) pass on this branch and fail on master (`scripts/fifth_pass_tests.py` style, no live LLM, no real vault).
  - `scripts/fifth_pass_tests.py` existing suite still passes (no regression in the distill-repair tests).
  - `scripts/test_all.py --only fifth_pass_tests system_safety_tests phase2_safety_tests phase3_cognitive_tests phase4_product_tests reason_engine_tests speed_restore_tests doctor` passes on this branch (subset restricted to suites that run without ONNX / Chroma / OS-specific tooling; the full `test_all.py` is run too with results reported, but only the subset is a hard gate because many suites require optional dependencies the cloud VM does not have).
- Measure: exact commands shown in report.
- Sample-size note: three new deterministic unit tests, each targeting one failure mode, demonstrate shape-level behaviour change only; they do not measure distiller quality on the sealed held-out set and make no claim about end-to-end recall.

## 3. Smallest change that tests it

Files touched: `scripts/ollama_refinery.py` (three focused helpers), new `scripts/distiller_small_model_hardening_tests.py` (deterministic unit tests, no live LLM, nonexistent `BRAIN_VAULT_DIR`). Expected total counted lines (additions + deletions, excluding this card and ledger): <= 250.

No keyword lists, no corpus strings copied in, no item-specific rules. The three fixes all generalise shape handling:

1. `_json_object_text`: walk string-quote context so `{` and `}` inside a JSON string value do not change the brace-depth counter; backslash still escapes within a string.
2. `_rows_from_output`: when the top-level payload is a `dict` without an `atoms`/`memories` list but has the atom row shape (`title`/`claim`/`evidence` keys, with at least `claim` and `evidence` as strings), treat it as a one-element list.
3. `_documents_from_json`: route its raw input through the same JSON-object extractor used by `_rows_from_output` before `json.loads`, so prose-wrapped fenced JSON reaches the parser.

Each fix ships with a generated family unit test, including a must-not-fire neighbour where applicable (e.g. a top-level dict that lacks `claim` or `evidence` must still be rejected, so FM2's acceptance rule does not swallow garbage).

## 4. How it could fool us

- The fixes could make non-grounded small-model output look like a valid schema row. Mitigation: `_finish_row` and the evidence-anchor guard (`exact_source_span`, `claim_entailed_by_evidence`) still reject rows whose evidence is not a verbatim slice of the source — no bypass of those checks.
- A test that mocks `chat_with_fallback` cannot prove laptop behaviour. Claim is UNVERIFIED until the Measurer reruns on the laptop against a real small model. No measurement claim is made in this card.
- No change to the held-out set, seed, gates, pins or vault. No change to recall floor or harness.

## 5. Kill condition

After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. If the subset of `test_all.py` fails for any reason beyond the three fixed-helper changes, back out the change rather than widen it.
