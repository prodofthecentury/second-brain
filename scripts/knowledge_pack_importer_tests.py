"""Offline tests for scripts/knowledge_pack_importer.py (card H-20261203-knowledge-pack-pilot, gates G1-G6)."""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import knowledge_pack_importer as kpi  # noqa: E402

LIC = "Creative Commons - Attribution Share-Alike - https://creativecommons.org/licenses/by-sa/3.0/"


def _docs(n: int, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    words = ["volt", "weld", "torque", "cell", "frame", "bolt", "phase", "amp", "steel", "../x", "é", "\t"]
    out = []
    for i in range(n):
        paras = ["".join(rng.choice(words) + rng.choice([" ", "", "\n"]) for _ in range(rng.randint(5, 400))) for _ in range(rng.randint(1, 8))]
        out.append({"id": f"{i}/../../evil" if i == 3 else str(i), "text": "\n\n".join(paras) + rng.choice(["", "  ", "\n"]),
                    "metadata": {"license": LIC, "url": f"https://example.stackexchange.com/questions/{i}", "authors": ["Ann", "https://x/u/1"]}})
    return out


def _fixture(docs: list[dict]):
    blob = gzip.compress("".join(json.dumps(d) + "\n" for d in docs).encode("utf-8"))
    entry = {"path": "example.stackexchange.com/documents/00000_se.jsonl.gz", "size": len(blob), "sha256": hashlib.sha256(blob).hexdigest()}
    src = {"pack": "test-pack", "dataset": "org/data", "revision": "abc123", "format": "jsonl.gz", "subset": "example.stackexchange.com",
           "licence_field": "metadata.license", "url_field": "metadata.url", "authors_field": "metadata.authors", "title_field": None, "files": [entry]}
    manifest = {"chunking": {"min_doc_chars": 200, "max_chunk_chars": 600}, "sources": [src]}
    return manifest, (lambda url: io.BytesIO(blob))


class ChunkSpanFamilyTests(unittest.TestCase):
    def test_spans_cover_text_exactly_and_respect_max(self):
        rng = random.Random(1)
        for _ in range(300):  # generated family, including no-whitespace and separator-only texts
            alphabet = rng.choice(["ab \n", "x", "\n", " ", "a\n\nb", "é ü\n"])
            text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 3000)))
            mx = rng.randint(2, 900)
            spans = kpi.chunk_spans(text, mx)
            self.assertEqual("".join(text[a:b] for a, b in spans), text)
            self.assertTrue(all(0 < b - a <= mx for a, b in spans))
            self.assertTrue(all(spans[i][1] == spans[i + 1][0] for i in range(len(spans) - 1)))


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = Path(self.tmp.name) / "vault-copy"
        self.vault.mkdir()
        self.cache = Path(self.tmp.name) / "cache"
        self.docs = _docs(40)
        self.docs.append({"id": "short", "text": "too short", "metadata": {"license": LIC, "url": "https://e/q/1"}})
        self.docs.append({"id": "nolic", "text": "y " * 300, "metadata": {"url": "https://e/q/2"}})
        self.docs.append({"id": "nourl", "text": "z " * 300, "metadata": {"license": LIC}})
        self.manifest, self.fetch = _fixture(self.docs)

    def tearDown(self):
        self.tmp.cleanup()

    def run_import(self, **kw):
        return kpi.import_sources(self.manifest, self.vault, cache_dir=self.cache, fetch=self.fetch, **kw)

    def all_files(self):
        return [p for p in self.vault.rglob("*") if p.is_file()]

    def test_verbatim_provenance_quarantine_and_containment(self):
        stats = self.run_import()
        root = self.vault / "sources" / "knowledge-packs" / "test-pack"
        files = self.all_files()
        self.assertTrue(stats["sha256_verified"])
        self.assertEqual((stats["skipped_short"], stats["skipped_no_licence"], stats["skipped_no_url"]), (1, 1, 1))
        self.assertEqual(stats["written"], len(files))
        self.assertEqual(stats["roundtrip_bad"], 0)
        by_id = {str(d["id"]): d["text"] for d in self.docs}
        rebuilt: dict[str, list] = {}
        for f in files:
            self.assertEqual(os.path.commonpath([f.resolve(), root.resolve()]), str(root.resolve()))  # G4
            raw = f.read_bytes().decode("utf-8")
            meta = {ln.split(": ", 1)[0]: json.loads(ln.split(": ", 1)[1]) for ln in raw.split("\n---\n", 1)[0].splitlines()[1:]}
            body = kpi.read_chunk_body(f.read_bytes())
            src = by_id[meta["doc_id"]]
            self.assertEqual(src[meta["char_start"]:meta["char_end"]], body)  # G1
            for k in ("license", "url", "dataset", "revision", "file", "doc_id"):  # G2
                self.assertTrue(meta[k])
            self.assertEqual((meta["review_status"], meta["trust"]), ("quarantined", "supported-max"))  # G5
            self.assertNotIn("verified", meta["review_status"])
            self.assertEqual(meta["authors"], ["Ann"])
            rebuilt.setdefault(meta["doc_id"], []).append((meta["char_start"], body))
        for doc_id, parts in rebuilt.items():
            self.assertEqual("".join(b for _, b in sorted(parts)), by_id[doc_id])

    def test_second_run_writes_nothing_new(self):  # G6
        first = self.run_import()
        second = self.run_import()
        self.assertEqual(second["written"], 0)
        self.assertEqual(second["existing"], first["written"])

    def test_sha256_mismatch_fails_closed(self):  # G3
        self.manifest["sources"][0]["files"][0]["sha256"] = "0" * 64
        with self.assertRaises(kpi.PackImportError):
            self.run_import()
        self.assertEqual(self.all_files(), [])

    def test_sample_mode_is_labelled_unverified(self):
        stats = self.run_import(sample=5)
        self.assertFalse(stats["sha256_verified"])
        self.assertEqual(stats["docs"], 5)

    def test_dry_run_writes_nothing(self):
        stats = self.run_import(dry_run=True)
        self.assertEqual((stats["written"], self.all_files()), (0, []))

    def test_symlinked_pack_path_refused(self):
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        (self.vault / "sources").mkdir()
        try:
            os.symlink(outside, self.vault / "sources" / "knowledge-packs", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        with self.assertRaises(kpi.PackImportError):
            self.run_import()
        self.assertEqual(list(outside.rglob("*")), [])

    def test_bad_pack_name_refused(self):
        self.manifest["sources"][0]["pack"] = "../escape"
        with self.assertRaises(kpi.PackImportError):
            self.run_import()


if __name__ == "__main__":
    unittest.main()
