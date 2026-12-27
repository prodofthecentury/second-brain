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
        # On master the pilot file is absent (G-C: live check skipped); if a later PR lands it, it must validate.
        if not kpm.DEFAULT_MANIFEST.is_file():
            self.skipTest(f"{kpm.DEFAULT_MANIFEST} absent")
        errors = kpm.load_and_validate(kpm.DEFAULT_MANIFEST)
        self.assertEqual(errors, [], msg=errors)


class CliFailClosedTests(unittest.TestCase):
    def _quiet_main(self, argv: list[str]) -> int:
        import contextlib
        import io

        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            return kpm.main(argv)

    def test_missing_path_and_directory_exit_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertNotEqual(self._quiet_main([str(Path(tmp) / "missing.json")]), 0)
            self.assertNotEqual(self._quiet_main([tmp]), 0)
            sub = Path(tmp) / "sources.json"
            sub.mkdir()
            self.assertNotEqual(self._quiet_main([str(sub)]), 0)

    def test_valid_file_exits_zero_and_invalid_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sources.json"
            path.write_text(json.dumps(_valid_manifest()), encoding="utf-8")
            self.assertEqual(self._quiet_main([str(path)]), 0)
            path.write_text("{}", encoding="utf-8")
            self.assertNotEqual(self._quiet_main([str(path)]), 0)


BAD_NAME_FAMILY = (
    "C:/x",
    "C:\\x",
    "C:/",
    "C:\\",
    "c:",
    "\\\\server\\share",
    "\\\\server\\share\\x",
    "//server/share",
    "//server/share/x",
    "../../x",
    "../x",
    "org/../x",
    "org/..",
    "./x",
    "org/.",
    "/org/name",
    "org/name/",
    "org//name",
    "org\\name",
    "org/na\\me",
    "org/name\x00",
)


class DatasetNameFamilyTests(unittest.TestCase):
    MUST_NOT_FIRE = (
        "sub/name",
        "org/a..b",
        "a..b/name",
        "x.y/name",
        "org/x.y",
        "common-pile/stackexchange",
        "common-pile/libretexts_filtered",
        "wikimedia/wikipedia",
        "A-b/c_d.e",
    )

    def _with_dataset(self, value: str, where: str) -> dict:
        m = _valid_manifest()
        if where == "source":
            m["sources"][0]["dataset"] = value
        else:
            m["deferred"][0]["dataset"] = value
        return m

    def test_absolute_drive_unc_and_traversal_rejected(self):
        for where in ("source", "deferred"):
            for bad in BAD_NAME_FAMILY:
                errors = kpm.validate_manifest(self._with_dataset(bad, where))
                self.assertTrue(errors, msg=f"{where} dataset {bad!r} unexpectedly validated")

    def test_generated_bad_dataset_variants_rejected(self):
        rng = random.Random(23)
        segs = ["org", "name", "a.b", "a..b", "x-y"]
        for i in range(60):
            a, b = rng.choice(segs), rng.choice(segs)
            kind = i % 6
            if kind == 0:
                bad = f"{a}/../{b}"
            elif kind == 1:
                bad = f"{rng.choice('CDZ')}:/{a}/{b}"
            elif kind == 2:
                bad = f"\\\\{a}\\{b}"
            elif kind == 3:
                bad = f"//{a}/{b}"
            elif kind == 4:
                bad = f"{a}\\{b}"
            else:
                bad = f"/{a}/{b}"
            for where in ("source", "deferred"):
                errors = kpm.validate_manifest(self._with_dataset(bad, where))
                self.assertTrue(errors, msg=f"generated {where} dataset {bad!r} unexpectedly validated")

    def test_plain_relative_names_still_pass(self):
        for where in ("source", "deferred"):
            for good in self.MUST_NOT_FIRE:
                self.assertEqual(kpm.validate_manifest(self._with_dataset(good, where)), [], msg=f"{where} {good!r}")


class FilePathFamilyTests(unittest.TestCase):
    MUST_NOT_FIRE = (
        "a..b/c.jsonl.gz",
        "x.y/z.parquet",
        "sub/name/file.json.gz",
        "libretexts-0000.json.gz",
        "electronics.stackexchange.com/documents/00000_se.jsonl.gz",
    )

    def _with_path(self, value: str) -> dict:
        m = _valid_manifest()
        m["sources"][0]["files"][0]["path"] = value
        return m

    def test_absolute_drive_unc_and_traversal_rejected(self):
        for bad in BAD_NAME_FAMILY + ("a\\..\\b.gz", "..\\b.gz", "C:file.gz"):
            self.assertTrue(kpm.validate_manifest(self._with_path(bad)), msg=f"file path {bad!r} unexpectedly validated")

    def test_plain_relative_paths_still_pass(self):
        for good in self.MUST_NOT_FIRE:
            self.assertEqual(kpm.validate_manifest(self._with_path(good)), [], msg=good)


class PerSourceQuarantineTests(unittest.TestCase):
    def test_per_source_trust_and_review_status_must_match_quarantine_pins(self):
        bad_values = ("verified", "accepted", "supported", "likely", "", None, 1, ["quarantined"], "Quarantined", "supported-max ")
        for key in ("trust", "review_status"):
            for bad in bad_values:
                m = _valid_manifest()
                m["sources"][1][key] = bad
                self.assertTrue(kpm.validate_manifest(m), msg=f"per-source {key}={bad!r} unexpectedly validated")

    def test_per_source_pins_absent_or_matching_still_pass(self):
        m = _valid_manifest()
        self.assertEqual(kpm.validate_manifest(m), [])
        m["sources"][0]["trust"] = "supported-max"
        m["sources"][0]["review_status"] = "quarantined"
        self.assertEqual(kpm.validate_manifest(m), [])


class DuplicateKeyTests(unittest.TestCase):
    def _load_text(self, text: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sources.json"
            path.write_text(text, encoding="utf-8")
            return kpm.load_and_validate(path)

    def _inject_duplicate(self, obj_path: tuple, key: str, first_value: object) -> str:
        """Serialise the valid manifest with `key` repeated in the object at obj_path; the later value is the valid one."""
        m = _valid_manifest()
        target = m
        for step in obj_path:
            target = target[step]
        marker = "__dup_marker__"
        items = list(target.items())
        target.clear()
        target[marker] = None
        target.update(items)
        text = json.dumps(m)
        return text.replace(f'"{marker}": null', f"{json.dumps(key)}: {json.dumps(first_value)}")

    def test_duplicate_keys_rejected_at_any_depth(self):
        cases = [
            ((), "trust", "verified"),
            ((), "review_status", "verified"),
            ((), "schema", "other/v0"),
            (("chunking",), "min_doc_chars", 0),
            (("sources", 0), "trust", "verified"),
            (("sources", 0), "dataset", "../../x"),
            (("sources", 0, "files", 0), "sha256", "abc"),
            (("deferred", 0), "reason", ""),
        ]
        for obj_path, key, first in cases:
            text = self._inject_duplicate(obj_path, key, first)
            errors = self._load_text(text)
            self.assertTrue(errors, msg=f"duplicate {key!r} at {obj_path} unexpectedly validated")

    def test_duplicate_with_identical_value_rejected(self):
        text = self._inject_duplicate((), "trust", "supported-max")
        self.assertTrue(self._load_text(text))

    def test_same_key_in_sibling_objects_is_not_a_duplicate(self):
        m = _valid_manifest()
        m["sources"][0]["files"].append(
            {"path": "other/doc.jsonl.gz", "size": 5, "sha256": "b" * 64}
        )
        self.assertEqual(self._load_text(json.dumps(m)), [])


if __name__ == "__main__":
    unittest.main()
