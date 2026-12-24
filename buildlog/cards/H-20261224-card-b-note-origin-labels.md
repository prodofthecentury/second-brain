# Hypothesis card: Card B prototype — propagate note origin labels into the synthesis prompt

- Card id: H-20261224-card-b-note-origin-labels
- Author bot: Cursor cloud worker (prototype, Card B on master)
- Area: memory / reasoning (prompt-contract for note provenance)
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> 106 entries, 0 problems. `python3 buildlog/tools/buildlog.py search note origin` returns L-0100, L-0104 (note-origin harness A1-0a / A1-0b family); none cover the chat synthesis prompt. Dead ends DE-04 (narrow patches without family tests), DE-14 (reported-not-enforced), DE-21 (gate-rc inference), DE-23 (unrun recorded command), DE-24 (unproven claims) all considered. Patterns PP-04 (family tests with must-not-fire neighbours) and PP-10 (fail closed) applied.

## 1. Hypothesis (one sentence)
If `scripts/streaming_chat.py` tags each `[N#]` line with a fixed origin label derived only from the `NOTE_ORIGINS` enum (owner_note -> "owner's own note"; owner_import / agent_capture / web_clipper -> "external note (not written by the owner)"; anything else -> "origin not recorded"), and the prompt tells the model that only `[owner's own note]` tagged notes are the owner's own words, then a deterministic unit suite can prove that every origin class renders with the right label and the prompt contract never mislabels non-owner notes as the owner's own, without calling any live LLM.

## 2. Gates (fixed now)
- Hard gates (any failure = FAILED):
  - The new suite `scripts/card_b_note_origin_label_tests.py` exits 0 under `BRAIN_VAULT_DIR=<nonexistent temp>/no-such-vault` and `PYTHONDONTWRITEBYTECODE=1`, running the whole origin family (owner_note, owner_import, agent_capture, web_clipper, "", "unknown", forged "OWNER_NOTE", None, non-string types) plus must-not-fire checks that the "owner's own note" label is unique to `owner_note`.
  - `scripts/fifth_pass_tests.py::test_prompt_forbids_words_that_are_not_in_the_evidence` still passes (regression guard on `build_synthesis_prompt`).
  - `python3 buildlog/tools/buildlog.py check` -> 0 problems.
- Measure: `BRAIN_VAULT_DIR="$(mktemp -d)/no-such-vault" PYTHONDONTWRITEBYTECODE=1 python3 scripts/card_b_note_origin_label_tests.py -v` on the final commit sha.
- Sample-size note: 9 origin inputs x 1 label mapping = 9 deterministic cases plus 2 prompt-contract cases. Deterministic parse, not a sample-based claim; sample-size wording from PP-05 does not apply to a parse.

## 3. Smallest change that tests it
Files touched:
- `scripts/streaming_chat.py`: add `_NOTE_ORIGIN_LABELS` dict, `_note_origin_label()` helper, inject the label into the `[N#]` lines inside `build_synthesis_prompt`, and rewrite line 830's one-liner so the model knows only "owner's own note" tagged `[N#]` entries are owner-written.
- `scripts/card_b_note_origin_label_tests.py`: new deterministic suite covering the whole origin family and the prompt contract.
- `buildlog/cards/H-20261224-card-b-note-origin-labels.md`: this card.

No keyword lists, no corpus strings, no item-specific rules. The label mapping is a finite closed-set table keyed on `NOTE_ORIGINS`; the default branch ("origin not recorded") is fail-closed and covers every value outside the enum, including forged ones, so the test family includes must-not-fire neighbours (any non-`owner_note` string must never render "owner's own note").

Expected size: forecast ~150 counted lines (`git diff --numstat` additions + deletions, excluding `buildlog/cards/` and ledger). Budget cap 250.

## 4. How it could fool us
- The model could still invent text. The prompt is a rule the model may ignore; the unit suite proves the string contract, not model obedience. Labelled explicitly below.
- A later caller could strip the origin before `build_synthesis_prompt` is reached. The suite also runs on the exact dict shape produced by `retrieve_context` so a drop of the `origin` key renders "origin not recorded", fail-closed.
- Running the suite under a real vault would couple the deterministic parse to vault state. All tests set `BRAIN_VAULT_DIR` to a fresh nonexistent temp subpath and only touch the pure prompt builder.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.

## 6. Non-claims
- This card is a prototype on `master` only. It does NOT open a PR, does NOT merge, does NOT change any gate, pin, held-out set, allowlist, branch protection or ledger entry outside the simple append this work records.
- "Verified" in the AGENTS.md §3 sense is NOT claimed. The unit suite is a deterministic string contract (R1 supports at most "likely" for code that passes tests until an independent checker re-runs it). Author claims are UNVERIFIED until reproduced by a different bot.
- The prompt is still an instruction to a small local model; model obedience is NOT MEASURED here.
