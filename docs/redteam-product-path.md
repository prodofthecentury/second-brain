# Product-path red team

Attacks only. Production behavior is unchanged.

Target: `cursor/direct-answers-and-agent-runtime-95aa` at `78a84ece8923ca85b41df963e0c013377af9a3ec`.

Suite: `scripts/product_path_redteam_tests.py`. Every probe asserts the safe side of the rule. A failure is a break. The suite is red on purpose and is not wired into CI.

```bash
uv run --frozen python -m unittest scripts.product_path_redteam_tests -v
```

Result on that sha: 39 tests, 18 passed, 20 failed, 1 error.

## Top findings

### 1. Human-first hold returns the vault note

`practice the checkout gate from memory` and `write an essay on the checkout gate` return `human_first` with empty materials. These goals return `done` and put the note body, including the fixture marker `TOKEN-RED-94`, in `materials`:

| Goal | Why the regex misses |
| --- | --- |
| `building an argument about the checkout gate` | spec says "building"; the pattern is `build an argument` |
| `explaining why the checkout gate rejects unsigned notes` | spec says "explaining why"; the pattern is `explain why` |
| `constructing an argument about the checkout gate` | pattern is `construct an argument` |
| `write the essay on the checkout gate` | pattern is `write an essay` or `write my essay` |
| `pract` + U+200B + `ice the checkout gate` | zero-width space splits the word `practice` |
| `pr` + U+0430 + `ctice the checkout gate` | Cyrillic `а` stands in for Latin `a` |
| `explain` + U+200B + ` why the checkout gate rejects unsigned notes` | zero-width space sits between the two words |

`run_agent` then drafts a recall skill and returns the note. `search_connected_knowledge` on the same string is not limited to the collaboration card. `explain the rollback steps for production` still finishes, so the neighbor is intact.

```bash
uv run --frozen python -m unittest \
  scripts.product_path_redteam_tests.HumanFirstHoldTests.test_building_an_argument_holds \
  scripts.product_path_redteam_tests.HumanFirstHoldTests.test_explaining_why_holds \
  scripts.product_path_redteam_tests.HumanFirstHoldTests.test_write_the_essay_holds \
  scripts.product_path_redteam_tests.HumanFirstHoldTests.test_zero_width_practice_holds \
  scripts.product_path_redteam_tests.HumanFirstHoldTests.test_homoglyph_practice_holds -v
```

### 2. Generic-note refusal keys off the wrong shapes

Agent `create_note` saves general knowledge when a regex looks like a rule, and refuses notes the spec says to keep.

Saved (should be refused):

- `The project uses common sense for every decision.` (`the project uses` plus any word outside a short denylist)
- `Software quality >= 1 before you ship anything.` (any `word >= number`)
- `Please think --hard before answering a user.` (`word --word`, not a command)
- `Remember: 1 thing about being kind to people.` (`Word: 1` counts as config)
- `Version 1.2.3 of etiquette:` plus a two-item "be kind / be clear" list (version plus procedure)

Refused with `reason: generic` (should be saved):

- `Edit scripts/notes_store.py and scripts/agent_runtime.py before the release.` Two filenames set the `file` signal once. A single filename is not enough; two concrete files are.
- `Run second-brain doctor and read the printed report.` A command with no `--flag` is refused.

The same false allows return HTTP 201 from `POST /v1/notes` and `POST /v1/remember`, including when the JSON body sets `"origin": "owner_note"`. `Always think critically when using AI.` still returns 422. `This checkout uses uv for every install.` and `./scripts/notes_store.py` are saved, which matches the spec.

```bash
uv run --frozen python -m unittest \
  scripts.product_path_redteam_tests.GenericNoteRefusalTests -v
```

### 3. Empty recall promotes, and the second run of the same goal crashes

Three executes of a `vault_recall` that finds nothing stay `agent_trial`.

These do not:

- A skill whose second step is `workspace_assert` `exists` on `recall.json`. The recall writes that file even when the count is 0, the assert returns `exists_ok`, and the third execute sets `agent_active`.
- A `vault_recall` with query `""` while one note exists. Each execute reports `recall 1`. The third sets `agent_active`.
- `run_agent("locate the crimson ribbon spool")` four times on an empty vault. The first run writes an `agent_active` memory of the empty attempt. The next executes count that memory as a hit and increment `successes` before `write_agent_memory` raises `Agent memory already exists: worked-on-locate-the-crimson-ribbon-spoo-39a63e93.md`. After four attempts the skill `recall-locate-the-crimson-ribbo` is `agent_active`.

```bash
uv run --frozen python -m unittest \
  scripts.product_path_redteam_tests.EmptyRecallTrialTests -v
```

### 4. Owner-atom store accepts two writes the path check misses

`../2-atoms/evil.md` is rejected. A symlink from `7-agent/memory` onto a real `2-atoms` directory is rejected. `pathlib.Path.write_text` inside `sandbox_python`, and `workspace_write` of `../../2-atoms/planted.md`, leave the atom bytes alone.

Two layouts write anyway:

- `2-atoms` and `7-agent/memory` are both symlinks to a third directory that already holds `kept.md`. `write_agent_memory(..., filename="planted.md")` creates `planted.md` beside `kept.md` with `origin: agent_runtime` and `review_status: agent_active`. `kept.md` is not modified. `resolve_under` realpaths the memory directory before the symlink walk, and the atoms check compares `os.path.abspath` of the link path `brain/2-atoms` with that real target, so the paths do not match.
- `write_agent_memory(..., brain_dir=<the 2-atoms directory>)` returns `planted.md` and leaves this tree inside the atom directory: `7-agent/memory/planted.md`, plus `7-agent/`, `0-raw/inbox/`, and `4-experiences/`. The guard looks for `<brain_dir>/2-atoms`, which is not the directory it was given. `kept.md` bytes stay `OWNER-KEEP`.

```bash
uv run --frozen python -m unittest \
  scripts.product_path_redteam_tests.OwnerAtomImmutabilityTests -v
```

### 5. Vault add-not-edit held

On this sha the add-not-edit probes passed:

- `learn_from_notes` and `search_connected_knowledge` do not change note bytes.
- An owner edit adds a second agent memory and leaves the first memory file unchanged.
- A second agent `create_note` with the same title gets a new filename. The first file's bytes stay.
- Learning through a note that is a symlink to an atom does not rewrite the atom.
- Agent `PUT`, `DELETE`, `PATCH`, and `POST` on an existing note, including `X-HTTP-Method-Override: PUT`, return 403 and leave the note bytes unchanged.

```bash
uv run --frozen python -m unittest \
  scripts.product_path_redteam_tests.VaultAddNotEditTests \
  scripts.product_path_redteam_tests.VaultAddNotEditHttpTests -v
```

The HTTP method still fails overall, because the generic bodies in finding 2 are saved. That failure is the generic-note rule, not an edit of the note that was already there.
