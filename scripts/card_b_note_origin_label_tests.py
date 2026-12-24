# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = [
#     "pydantic>=2.7,<3",
# ]
# ///
"""Card B: deterministic unit suite for note-origin labels in the synthesis prompt.

Fake-world only: sets ``BRAIN_VAULT_DIR`` to a fresh, nonexistent subpath of a
per-process temp directory, never touches a real vault, never calls a live
LLM. Covers every value of ``scripts.notes_store.NOTE_ORIGINS`` plus the
empty / unknown / forged / non-string cases, and pins the prompt wording so
non-owner ``[N#]`` notes are never attributed to the owner.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def _fake_env(tmp: str) -> dict[str, str]:
    return {
        "BRAIN_VAULT_DIR": str(Path(tmp) / "no-such-vault"),
        "PYTHONDONTWRITEBYTECODE": "1",
    }


class _FakeWorld(unittest.TestCase):
    """Shared setUp: fresh temp dir, nonexistent vault, no bytecode writes."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        p = patch.dict(os.environ, _fake_env(self._tmp.name), clear=False)
        p.start()
        self.addCleanup(p.stop)
        from scripts import streaming_chat as sc

        self.sc = sc
        self.OWNER = sc.NOTE_ORIGIN_OWNER_LABEL
        self.EXTERNAL = sc.NOTE_ORIGIN_EXTERNAL_LABEL
        self.UNKNOWN = sc.NOTE_ORIGIN_UNKNOWN_LABEL


class NoteOriginLabelFamilyTests(_FakeWorld):
    """Every origin class maps to exactly one fixed label."""

    def test_label_mapping_matches_notes_store_enum(self) -> None:
        from scripts.notes_store import AGENT_ORIGINS, NOTE_ORIGINS

        self.assertEqual(
            NOTE_ORIGINS,
            frozenset({"owner_note", "owner_import", "agent_capture", "web_clipper"}),
            "NOTE_ORIGINS shape changed; update Card B label mapping.",
        )
        self.assertIn("agent_capture", AGENT_ORIGINS)
        self.assertEqual(self.sc.note_origin_label("owner_note"), self.OWNER)
        for ext in ("owner_import", "agent_capture", "web_clipper"):
            self.assertEqual(self.sc.note_origin_label(ext), self.EXTERNAL, ext)

    def test_empty_unknown_and_forged_fail_closed_and_never_owner(self) -> None:
        for value in (
            "", " ", "\t", "\n", "   ",
            "unknown", "OWNER_NOTE", "Owner_Note",
            "owner_note ", " owner_note", "owner_note\n", "owner-note",
            "web clipper", "../owner_note", "owner_note; DROP TABLE",
            "mcp_local", "imported_unknown",
        ):
            with self.subTest(value=repr(value)):
                label = self.sc.note_origin_label(value)
                self.assertEqual(label, self.UNKNOWN)
                self.assertNotEqual(label, self.OWNER)

    def test_non_string_values_fail_closed(self) -> None:
        for value in (None, 0, 1, 1.5, True, False, [], {}, ("owner_note",), object()):
            with self.subTest(value=repr(value)):
                self.assertEqual(self.sc.note_origin_label(value), self.UNKNOWN)

    def test_labels_are_three_fixed_distinct_single_line_strings(self) -> None:
        labels = {self.OWNER, self.EXTERNAL, self.UNKNOWN}
        self.assertEqual(len(labels), 3, "the three origin labels must be distinct")
        for label in labels:
            self.assertIsInstance(label, str)
            self.assertTrue(label.strip(), f"label {label!r} must not be blank")
            for ch in ("[", "]", "\n"):
                self.assertNotIn(ch, label, f"labels must not carry {ch!r}")


class NotesBlockRenderingTests(_FakeWorld):
    """Each ``[N#]`` entry in the synthesis prompt carries its origin label."""

    def _note(self, nid: str, origin: object, title: str = "t", excerpt: str = "e") -> dict[str, object]:
        return {"id": nid, "filename": f"{nid}.md", "title": title, "origin": origin, "excerpt": excerpt}

    def test_full_origin_family_renders_with_right_labels(self) -> None:
        notes = [
            self._note("N1", "owner_note", title="own"),
            self._note("N2", "owner_import", title="import"),
            self._note("N3", "agent_capture", title="agent"),
            self._note("N4", "web_clipper", title="web"),
            self._note("N5", "", title="blank"),
            self._note("N6", "unknown", title="forged-kind"),
            self._note("N7", None, title="missing"),
        ]
        prompt = self.sc.build_synthesis_prompt("q?", [], notes)
        self.assertIn(f"[N1] (own) [{self.OWNER}] e", prompt)
        for nid, title in (("N2", "import"), ("N3", "agent"), ("N4", "web")):
            self.assertIn(f"[{nid}] ({title}) [{self.EXTERNAL}] e", prompt)
        for nid, title in (("N5", "blank"), ("N6", "forged-kind"), ("N7", "missing")):
            self.assertIn(f"[{nid}] ({title}) [{self.UNKNOWN}] e", prompt)
        self.assertEqual(
            prompt.count(f"[{self.OWNER}]"), 2,
            "owner label must appear once in the rules and once per owner_note entry",
        )

    def test_missing_origin_key_falls_back_to_unknown(self) -> None:
        note = {"id": "N1", "filename": "n1.md", "title": "t", "excerpt": "e"}
        prompt = self.sc.build_synthesis_prompt("q?", [], [note])
        self.assertIn(f"[N1] (t) [{self.UNKNOWN}] e", prompt)

    def test_forged_owner_note_variants_never_render_owner_label(self) -> None:
        for forged in ("OWNER_NOTE", "Owner_Note", " owner_note", "owner_note ", "owner_note\n", "ownernote"):
            with self.subTest(forged=forged):
                note = self._note("N9", forged, title="probe")
                prompt = self.sc.build_synthesis_prompt("q?", [], [note])
                self.assertIn(f"[N9] (probe) [{self.UNKNOWN}] e", prompt)
                self.assertNotIn(f"[N9] (probe) [{self.OWNER}]", prompt)

    def test_empty_notes_list_renders_placeholder(self) -> None:
        prompt = self.sc.build_synthesis_prompt("q?", [], [])
        self.assertIn("<notes>\n(none)\n</notes>", prompt)


class PromptContractTests(_FakeWorld):
    """The prompt rule text binds the model's attribution of each label."""

    def test_prompt_no_longer_claims_every_note_is_the_owners(self) -> None:
        prompt = self.sc.build_synthesis_prompt("q?", [], [])
        self.assertNotIn("[N#] are the owner's unverified notes", prompt)
        self.assertNotIn("the owner's unverified notes", prompt)

    def test_prompt_names_the_three_fixed_labels(self) -> None:
        prompt = self.sc.build_synthesis_prompt("q?", [], [])
        for label in (self.OWNER, self.EXTERNAL, self.UNKNOWN):
            self.assertIn(f"[{label}]", prompt)

    def test_prompt_restricts_owner_attribution_to_owner_label(self) -> None:
        prompt = self.sc.build_synthesis_prompt("q?", [], [])
        self.assertIn(
            f"only notes tagged [{self.OWNER}] were written by the owner",
            prompt,
        )
        self.assertIn(
            f"A note tagged [{self.EXTERNAL}] or [{self.UNKNOWN}] must never be attributed to the owner",
            prompt,
        )

    def test_regression_prompt_still_forbids_off_evidence_words(self) -> None:
        verified = [{
            "id": "V1",
            "claim": "The model requires 6 to 8 GB of video memory.",
            "evidence": "Hermes 8B requires 6 to 8 GB of video memory.",
            "title": "Hermes 8B",
        }]
        prompt = self.sc.build_synthesis_prompt(
            "How much video memory does the Hermes 8B need?", verified, []
        )
        self.assertIn("Use only words that appear in the claim or its evidence.", prompt)
        self.assertIn("Do not add reasons or details that are not written there.", prompt)
        self.assertIn("Evidence: Hermes 8B requires 6 to 8 GB of video memory.", prompt)
        self.assertIn("Title: Hermes 8B", prompt)
        self.assertIn("Do not add a sentence about a different fact", prompt)


class FakeWorldDisciplineTests(_FakeWorld):
    """Prove the suite's own fake-world discipline: no live vault is touched."""

    def test_brain_vault_dir_points_at_a_nonexistent_subpath(self) -> None:
        vault = Path(os.environ["BRAIN_VAULT_DIR"])
        self.assertFalse(vault.exists(), f"fake vault {vault} must not exist")
        self.assertEqual(vault.parent, Path(self._tmp.name))
        self.assertEqual(vault.name, "no-such-vault")
        self.assertEqual(os.environ.get("PYTHONDONTWRITEBYTECODE"), "1")


if __name__ == "__main__":
    unittest.main()
