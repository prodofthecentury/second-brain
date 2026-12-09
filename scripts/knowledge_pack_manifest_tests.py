"""Family tests for scripts/knowledge_pack_manifest.py (card H-20261209-knowledge-pack-manifest-schema)."""

from __future__ import annotations

import copy
import json
import random
import tempfile
import unittest
from pathlib import Path

from scripts import knowledge_pack_manifest as kpm


def _valid_manifest() -> dict:
    return {
        "schema": kpm.SCHEMA_ID,
        "approved": "Owner approval test fixture",
        "output_root": "<vault>/sources/knowledge-packs/<pack>/",
        "review_status": "quarantined",
        "trust": "supported-max",
        "chunking": {"min_doc_chars": 200, "max_chunk_chars": 2400},
        "deferred": [
            {
                "dataset": "common-pile/stackexchange",
                "subset": "physics.stackexchange.com",
                "reason": "deferred until measured",
            }
        ],
        "sources": [
            {
                "pack": "electronics-motor-control",
                "dataset": "common-pile/stackexchange",
                "revision": "5ec3aa2e65b7c61b7c18f1ff18ccbc4d3279a23c",
                "format": "jsonl.gz",
                "subset": "electronics.stackexchange.com",
                "licence": "CC BY-SA",
                "licence_field": "metadata.license",
                "url_field": "metadata.url",
                "authors_field": "metadata.authors",
                "title_field": None,
                "files": [
                    {
                        "path": "electronics.stackexchange.com/documents/00000_se.jsonl.gz",
                        "size": 301560779,
                        "sha256": "72413fef8f48c74ca4b6d27a91197d115305daaf3e3e507ec9031ad5ab8136b8",
                    }
                ],
            },
            {
                "pack": "wikipedia-simple",
                "dataset": "wikimedia/wikipedia",
                "revision": "b04c8d1ceb2f5cd4588862100d08de323dccfbaa",
                "format": "parquet",
                "subset": "20231101.simple",
                "licence": "CC BY-SA 3.0 / GFDL",
                "licence_value": "CC BY-SA 3.0 / GFDL",
                "licence_field": None,
                "url_field": "url",
                "authors_field": None,
                "title_field": "title",
                "files": [
                    {
                        "path": "20231101.simple/train-00000-of-00001.parquet",
                        "size": 156885218,
                        "sha256": "31bded16768a47c286becd292079122f5d7d4397a17b87d4250a00ccd581e6f0",
                    }
                ],
            },
        ],
    }


class ValidManifestFamilyTests(unittest.TestCase):
    def test_canonical_fixture_and_generated_valid_neighbours(self):
        base = _valid_manifest()
        self.assertEqual(kpm.validate_manifest(base), [])

        rng = random.Random(9)
        for i in range(40):
            m = copy.deepcopy(base)
            # must-still-pass neighbours: drop deferred, tweak sizes within rules, alternate packs
            if rng.random() < 0.5:
                m.pop("deferred", None)
            m["chunking"]["min_doc_chars"] = rng.randint(1, 500)
            m["chunking"]["max_chunk_chars"] = m["chunking"]["min_doc_chars"] + rng.randint(0, 4000)
            pack = f"pack-{i:02d}"
            m["sources"][0]["pack"] = pack
            m["sources"][0]["files"][0]["size"] = rng.randint(1, 10**9)
            digest = f"{rng.getrandbits(256):064x}"
            m["sources"][0]["files"][0]["sha256"] = digest
            m["sources"][0]["files"][0]["path"] = f"subset/doc-{i}.jsonl.gz"
            self.assertEqual(kpm.validate_manifest(m), [], msg=f"valid neighbour {i} failed")


class InvalidManifestFamilyTests(unittest.TestCase):
    def test_generated_must_not_pass_neighbours(self):
        base = _valid_manifest()
        cases: list[tuple[str, object]] = []

        def add(name: str, mut) -> None:
            m = copy.deepcopy(base)
            mut(m)
            cases.append((name, m))

        add("bad_schema", lambda m: m.__setitem__("schema", "other/v0"))
        add("verified_status", lambda m: m.__setitem__("review_status", "verified"))
        add("accepted_trust", lambda m: m.__setitem__("trust", "verified"))
        add("empty_sources", lambda m: m.__setitem__("sources", []))
        add("bad_pack", lambda m: m["sources"][0].__setitem__("pack", "../escape"))
        add("bad_pack_upper", lambda m: m["sources"][0].__setitem__("pack", "Bad_Pack"))
        add("unknown_format", lambda m: m["sources"][0].__setitem__("format", "csv"))
        add("no_licence_path", lambda m: (m["sources"][1].__setitem__("licence_value", None), m["sources"][1].__setitem__("licence_field", None)))
        add("missing_url_field", lambda m: m["sources"][0].__setitem__("url_field", ""))
        add("short_sha", lambda m: m["sources"][0]["files"][0].__setitem__("sha256", "abc"))
        add("upper_sha", lambda m: m["sources"][0]["files"][0].__setitem__("sha256", "A" * 64))
        add("zero_size", lambda m: m["sources"][0]["files"][0].__setitem__("size", 0))
        add("neg_size", lambda m: m["sources"][0]["files"][0].__setitem__("size", -1))
        add("bool_size", lambda m: m["sources"][0]["files"][0].__setitem__("size", True))
        add("abs_path", lambda m: m["sources"][0]["files"][0].__setitem__("path", "/etc/passwd"))
        add("dotdot_path", lambda m: m["sources"][0]["files"][0].__setitem__("path", "a/../b.jsonl.gz"))
        add("bad_revision", lambda m: m["sources"][0].__setitem__("revision", "HEAD"))
        add("chunking_inverted", lambda m: m.__setitem__("chunking", {"min_doc_chars": 900, "max_chunk_chars": 100}))
        add(
            "duplicate_file",
            lambda m: m["sources"].append(copy.deepcopy(m["sources"][0])),
        )

        # generated random corruptions (must-not-pass)
        rng = random.Random(11)
        for i in range(30):
            m = copy.deepcopy(base)
            kind = rng.choice(
                [
                    "drop_pack",
                    "drop_files",
                    "bad_dataset",
                    "null_chunking",
                    "root_list",
                ]
            )
            if kind == "drop_pack":
                del m["sources"][0]["pack"]
            elif kind == "drop_files":
                m["sources"][0]["files"] = []
            elif kind == "bad_dataset":
                m["sources"][0]["dataset"] = "nodslash"
            elif kind == "null_chunking":
                m["chunking"] = None
            else:
                cases.append((f"root_list_{i}", ["not", "an", "object"]))
                continue
            cases.append((f"{kind}_{i}", m))

        for name, payload in cases:
            errors = kpm.validate_manifest(payload)
            self.assertTrue(errors, msg=f"must-not-pass neighbour {name!r} unexpectedly validated")


class LoadPathTests(unittest.TestCase):
    def test_load_valid_and_invalid_json_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sources.json"
            path.write_text(json.dumps(_valid_manifest()), encoding="utf-8")
            self.assertEqual(kpm.load_and_validate(path), [])
            path.write_text("{", encoding="utf-8")
            self.assertTrue(kpm.load_and_validate(path))

    def test_repo_manifest_absent_or_valid(self):
        # On master the pilot file is absent; if a later PR lands it, it must validate.
        if not kpm.DEFAULT_MANIFEST.is_file():
            self.assertEqual(kpm.main([str(kpm.DEFAULT_MANIFEST)]), 0)
            return
        errors = kpm.load_and_validate(kpm.DEFAULT_MANIFEST)
        self.assertEqual(errors, [], msg=errors)


if __name__ == "__main__":
    unittest.main()
