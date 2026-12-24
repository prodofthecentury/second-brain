# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Small-model distiller hardening: brace-in-string, single-object JSON, prose-wrapped fenced JSON.

These tests exercise `scripts.ollama_refinery` helpers that parse small-model
output into atom rows. Each test targets one concrete failure mode seen in
`hermes3:3b`-class output on the Windows laptop. Every call uses mocked
`chat_with_fallback` and a nonexistent `BRAIN_VAULT_DIR`, so no real vault is
touched and no live LLM is invoked.
"""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch


_FAKE_VAULT = Path(__file__).resolve().parents[1] / ".runtmp" / "fake-vault-nonexistent-hardening"


def _fake_env() -> dict[str, str]:
    return {
        "BRAIN_VAULT_DIR": str(_FAKE_VAULT),
        "PYTHONDONTWRITEBYTECODE": "1",
    }


class JsonObjectTextStringContextTests(unittest.TestCase):
    """FM1: literal ``{``/``}`` inside a JSON string value must not truncate extraction."""

    def test_brace_inside_a_string_value_does_not_truncate_the_extraction(self) -> None:
        from scripts.ollama_refinery import _json_object_text, _rows_from_output

        payload = (
            '{"atoms":[{"title":"Brace token","claim":"The closing brace character '
            'ends a JSON object.","evidence":"the } character ends an object",'
            '"why":"Formatting.","memory_type":"semantic"}]}'
        )
        extracted = _json_object_text(payload)
        self.assertEqual(extracted, payload)
        rows, problems = _rows_from_output(payload)
        self.assertEqual(problems, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Brace token")

    def test_escaped_quote_inside_a_string_value_is_still_extracted(self) -> None:
        """Must-not-fire neighbour: backslash-escaped quotes stay inside the string."""
        from scripts.ollama_refinery import _json_object_text, _rows_from_output

        payload = (
            '{"atoms":[{"title":"quote \\"inside\\" title","claim":"The escaped '
            'quote is preserved in the parsed atom.","evidence":"escaped quote '
            'is preserved","why":"Encoding.","memory_type":"semantic"}]}'
        )
        self.assertEqual(_json_object_text(payload), payload)
        rows, problems = _rows_from_output(payload)
        self.assertEqual(problems, [])
        self.assertEqual(len(rows), 1)
        self.assertIn('"inside"', rows[0]["title"])

    def test_draft_memory_atoms_lands_the_schema_path_despite_brace_in_string(self) -> None:
        from scripts.ollama_refinery import LAST_DISTILL_PATHS, draft_memory_atoms

        source = (
            "The pour-over ratio is one gram of coffee to sixteen grams of water."
        )
        recorded = (
            '{"atoms":[{"title":"Pour-over ratio","claim":"The pour-over ratio is '
            'one gram of coffee to sixteen grams of water.","evidence":"The '
            'pour-over ratio is one gram of coffee to sixteen grams of water.",'
            '"why":"The brewing } ratio.","memory_type":"semantic"}]}'
        )
        with patch.dict(os.environ, _fake_env(), clear=False):
            with patch(
                "scripts.ollama_refinery.chat_with_fallback",
                return_value={"message": {"content": recorded}},
            ):
                drafted = draft_memory_atoms(source, "0-raw/coffee.md", "House rules")
        self.assertEqual(len(drafted), 1)
        self.assertIn(source, drafted[0])
        self.assertIn("schema", LAST_DISTILL_PATHS)
        self.assertNotIn("salvaged", LAST_DISTILL_PATHS)


class SingleObjectAtomPayloadTests(unittest.TestCase):
    """FM2: a top-level dict without ``atoms``/``memories`` but with the atom row shape."""

    def test_single_top_level_object_is_accepted_as_one_row(self) -> None:
        from scripts.ollama_refinery import _rows_from_output

        payload = (
            '{"title":"Pour-over ratio","claim":"The pour-over ratio is one '
            'gram of coffee to sixteen grams of water.","evidence":"The '
            'pour-over ratio is one gram of coffee to sixteen grams of '
            'water.","why":"Brewing.","memory_type":"semantic"}'
        )
        rows, problems = _rows_from_output(payload)
        self.assertEqual(problems, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Pour-over ratio")

    def test_bare_dict_without_claim_or_evidence_is_still_rejected(self) -> None:
        """Must-not-fire neighbour: the single-object branch is shape-gated."""
        from scripts.ollama_refinery import _rows_from_output

        for bogus in (
            '{"title":"only a title","why":"stuff"}',
            '{"claim":"has only a claim","why":"no evidence"}',
            '{"evidence":"has only evidence","why":"no claim"}',
            '{"nested":{"claim":"deep","evidence":"deep"}}',
        ):
            rows, problems = _rows_from_output(bogus)
            self.assertEqual(rows, [], msg=bogus)
            self.assertEqual(problems, ["JSON has no atoms array"], msg=bogus)

    def test_draft_memory_atoms_lands_the_schema_path_from_single_object(self) -> None:
        from scripts.ollama_refinery import LAST_DISTILL_PATHS, draft_memory_atoms

        source = "Daily backups run at 02:00 from the vault."
        recorded = (
            '{"title":"Daily backups","claim":"Daily backups run at 02:00 from '
            'the vault.","evidence":"Daily backups run at 02:00 from the '
            'vault.","why":"Operations.","memory_type":"semantic"}'
        )
        with patch.dict(os.environ, _fake_env(), clear=False):
            with patch(
                "scripts.ollama_refinery.chat_with_fallback",
                return_value={"message": {"content": recorded}},
            ):
                drafted = draft_memory_atoms(source, "0-raw/backups.md", "House rules")
        self.assertEqual(len(drafted), 1)
        self.assertIn(source, drafted[0])
        self.assertIn("schema", LAST_DISTILL_PATHS)
        self.assertNotIn("salvaged", LAST_DISTILL_PATHS)


class ProseWrappedFencedJsonTests(unittest.TestCase):
    """FM3: ``_documents_from_json`` must find JSON that follows prose or a language-tagged fence."""

    def test_documents_from_json_recovers_prose_wrapped_fence(self) -> None:
        from scripts.ollama_refinery import _documents_from_json

        wrapped = (
            "Here is the JSON you asked for, hope this helps:\n"
            "```json\n"
            '{"atoms":[{"title":"Pour-over ratio","claim":"The pour-over ratio '
            'is one gram of coffee to sixteen grams of water.","evidence":"The '
            'pour-over ratio is one gram of coffee to sixteen grams of '
            'water.","why":"Brewing.","memory_type":"semantic"}]}\n'
            "```\n"
            "Hope this helps!\n"
        )
        docs = _documents_from_json(wrapped, "0-raw/coffee.md", "2026-12-24")
        self.assertEqual(len(docs), 1)
        self.assertIn("## Claim\nThe pour-over ratio", docs[0])

    def test_documents_from_json_recovers_single_object_shape(self) -> None:
        """FM2 is honoured by the inner helper too, to keep the two parsers consistent."""
        from scripts.ollama_refinery import _documents_from_json

        single = (
            '{"title":"Daily backups","claim":"Daily backups run at 02:00 from '
            'the vault.","evidence":"Daily backups run at 02:00 from the '
            'vault.","why":"Ops.","memory_type":"semantic"}'
        )
        docs = _documents_from_json(single, "0-raw/backups.md", "2026-12-24")
        self.assertEqual(len(docs), 1)
        self.assertIn("## Claim\nDaily backups run at 02:00 from the vault.", docs[0])


if __name__ == "__main__":
    unittest.main()
