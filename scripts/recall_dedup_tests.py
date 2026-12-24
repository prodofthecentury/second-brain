"""Deterministic fake-world unit tests for the content-hash dedupe path in
`assemble_bounded_working_context` (card H-20261224-working-context-content-hash-dedupe).

Never touches a real vault: all paths point to a fresh `tempfile.TemporaryDirectory`
sub-directory that does not exist on disk. No chromadb / ollama / onnxruntime import.
Run: `PYTHONDONTWRITEBYTECODE=1 BRAIN_VAULT_DIR=<fresh-tempdir> python3 -m unittest scripts.recall_dedup_tests -v`.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
from pathlib import Path


def _result(filename: str, content: str, score: float = 0.5):
    from scripts.recall import RecallResult

    return RecallResult(
        filename=filename,
        content=content,
        source="rrf_hybrid",
        score=score,
        similarity=score,
        review_status="accepted",
        memory_type="semantic",
        confidence=0.5,
        importance=0.5,
    )


class WorkingContextContentHashDedupeTests(unittest.TestCase):
    """Byte-exact dedupe never uses cosine or Jaccard (DE-08); it only drops identical bytes."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="sb-recall-dedup-")
        self._fake_brain = Path(self._tmp.name) / "fake-brain-does-not-exist"
        self._atoms_dir = str(self._fake_brain / "2-atoms")
        self._chroma_path = str(self._fake_brain / ".chroma")
        self.assertFalse(self._fake_brain.exists(), "fake vault must not exist on disk")
        self._prev_env = os.environ.get("BRAIN_VAULT_DIR")
        os.environ["BRAIN_VAULT_DIR"] = str(self._fake_brain)

    def tearDown(self) -> None:
        if self._prev_env is None:
            os.environ.pop("BRAIN_VAULT_DIR", None)
        else:
            os.environ["BRAIN_VAULT_DIR"] = self._prev_env
        self._tmp.cleanup()

    def _assemble(self, results):
        from scripts.recall import assemble_bounded_working_context

        return assemble_bounded_working_context(
            results,
            max_chars=6000,
            max_atoms=6,
            atoms_dir=self._atoms_dir,
            chroma_path=self._chroma_path,
        )

    def test_identical_bytes_different_filenames_dedupe_to_first(self):
        same = "## Claim\nMem0 reports LOCOMO scores verbatim.\n\n## Evidence\n> verbatim span.\n"
        bundle = self._assemble([
            _result("pack-snapshot.md", same, score=0.9),
            _result("atom-derived.md", same, score=0.8),
            _result("different-note.md", "## Claim\nDistinct content.\n", score=0.7),
        ])
        self.assertEqual(bundle.included_atom_ids, ("pack-snapshot.md", "different-note.md"))
        self.assertEqual(bundle.deferred_atom_ids, ("atom-derived.md",))
        self.assertEqual(len(bundle.source_sha256_map), 2)
        self.assertNotIn("atom-derived.md", bundle.source_sha256_map)
        expected_sha = hashlib.sha256(same.encode("utf-8")).hexdigest()
        self.assertEqual(bundle.source_sha256_map["pack-snapshot.md"], expected_sha)
        self.assertEqual(len(bundle.source_sha256_map["pack-snapshot.md"]), 64)

    def test_distinct_content_all_included_and_budget_respected(self):
        a = "## Claim\nAlpha content.\n"
        b = "## Claim\nBeta content.\n"
        c = "## Claim\nGamma content.\n"
        bundle = self._assemble([_result("a.md", a), _result("b.md", b), _result("c.md", c)])
        self.assertEqual(bundle.included_atom_ids, ("a.md", "b.md", "c.md"))
        self.assertEqual(bundle.deferred_atom_ids, ())
        self.assertEqual(len(bundle.source_sha256_map), 3)
        self.assertLessEqual(bundle.used_chars, bundle.budget_chars)

    def test_filename_dedupe_still_wins_over_content_hash(self):
        a = "## Claim\nFirst version.\n"
        bundle = self._assemble([
            _result("same.md", a),
            _result("same.md", "## Claim\nSecond version under same filename.\n"),
        ])
        self.assertEqual(bundle.included_atom_ids, ("same.md",))
        self.assertEqual(bundle.deferred_atom_ids, ())
        self.assertEqual(bundle.source_sha256_map["same.md"], hashlib.sha256(a.encode("utf-8")).hexdigest())

    def test_content_hash_dedupe_does_not_consume_budget(self):
        body = "## Claim\n" + ("x" * 500)
        fits_three_copies = 3 * len(body) + 2 * 2
        bundle = self._assemble([
            _result("dup-a.md", body),
            _result("dup-b.md", body),
            _result("dup-c.md", body),
            _result("fresh.md", "## Claim\nFresh content never seen before in this batch.\n"),
        ])
        self.assertEqual(bundle.included_atom_ids, ("dup-a.md", "fresh.md"))
        self.assertEqual(bundle.deferred_atom_ids, ("dup-b.md", "dup-c.md"))
        self.assertLess(bundle.used_chars, fits_three_copies)

    def test_deterministic_across_repeated_calls(self):
        same = "## Claim\nRepeatable.\n"
        other = "## Claim\nOther.\n"
        inputs = [
            _result("first.md", same),
            _result("second.md", same),
            _result("third.md", other),
        ]
        bundles = [self._assemble(inputs) for _ in range(5)]
        for b in bundles[1:]:
            self.assertEqual(b.included_atom_ids, bundles[0].included_atom_ids)
            self.assertEqual(b.deferred_atom_ids, bundles[0].deferred_atom_ids)
            self.assertEqual(b.source_sha256_map, bundles[0].source_sha256_map)
            self.assertEqual(b.used_chars, bundles[0].used_chars)

    def test_whitespace_difference_is_not_deduped(self):
        """Byte-exact only: trailing newline difference must NOT collapse the two atoms.
        A fuzzy whitespace-normalising dedupe would be DE-08 territory and is explicitly refused."""
        bundle = self._assemble([
            _result("tight.md", "## Claim\nMinor whitespace.\n"),
            _result("loose.md", "## Claim\nMinor whitespace.\n\n"),
        ])
        self.assertEqual(bundle.included_atom_ids, ("tight.md", "loose.md"))
        self.assertEqual(bundle.deferred_atom_ids, ())
        self.assertEqual(len(bundle.source_sha256_map), 2)

    def test_budget_deferral_still_reported_even_without_duplicates(self):
        body = "## Claim\n" + ("y" * 400)
        bundle = self._assemble([
            _result("one.md", body),
            _result("two.md", body.replace("y", "z")),
            _result("three.md", body.replace("y", "w")),
        ])
        from scripts.recall import assemble_bounded_working_context

        tight = assemble_bounded_working_context(
            [_result("a.md", body), _result("b.md", body.replace("y", "z"))],
            max_chars=len(body) + 20,
            max_atoms=5,
            atoms_dir=self._atoms_dir,
            chroma_path=self._chroma_path,
        )
        self.assertEqual(tight.included_atom_ids, ("a.md",))
        self.assertEqual(tight.deferred_atom_ids, ("b.md",))
        self.assertLessEqual(tight.used_chars, tight.budget_chars)
        self.assertEqual(bundle.included_atom_ids, ("one.md", "two.md", "three.md"))


if __name__ == "__main__":
    unittest.main()
