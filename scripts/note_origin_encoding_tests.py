"""Note-origin CRLF and UTF-8 BOM preservation tests. Fake temp vaults only."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_BOOT = tempfile.mkdtemp(prefix="note-enc-boot-")
os.environ["BRAIN_VAULT_DIR"] = str(Path(_BOOT).resolve())

from scripts.notes_store import (  # noqa: E402
    NOTE_ORIGINS,
    NotePaths,
    create_note,
    get_note,
    parse_note,
    read_recorded_origin,
    update_note,
)

BOM = b"\xef\xbb\xbf"
ORIGINS = tuple(sorted(NOTE_ORIGINS))
NEWLINES = (("lf", "\n"), ("crlf", "\r\n"))


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _note_bytes(*, origin: str, title: str, body: str, newline: str, bom: bool) -> bytes:
    text = newline.join(
        [
            "---",
            f'title: "{title}"',
            "type: note",
            f"origin: {origin}",
            "created: 2026-01-01T00:00:00+00:00",
            "updated: 2026-01-01T00:00:00+00:00",
            "tags: []",
            "---",
            "",
            body,
            "",
        ]
    )
    raw = text.encode("utf-8")
    return (BOM + raw) if bom else raw


class EncodingCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="note-enc-")
        self.addCleanup(self._tmp.cleanup)
        self.brain = Path(self._tmp.name).resolve() / "brain"
        for name in ("notes", ".sidecar", "2-atoms", "0-raw/inbox"):
            (self.brain / name).mkdir(parents=True, exist_ok=True)
        self.paths = NotePaths.for_brain(str(self.brain.resolve()))
        self._env = patch.dict(os.environ, {"BRAIN_VAULT_DIR": str(self.brain.resolve())})
        self._env.start()
        self.addCleanup(self._env.stop)

    def _write(self, filename: str, data: bytes) -> Path:
        self.assertNotIn(":", filename)
        path = (Path(self.paths.notes_dir).resolve() / filename)
        path.write_bytes(data)
        return path


class NoteOriginEncodingTests(EncodingCase):
    def test_generated_family_preserves_bom_and_newlines_on_update(self):
        n = 0
        for bom in (False, True):
            for nl_name, newline in NEWLINES:
                for origin in ORIGINS:
                    n += 1
                    title = f"Kiln {origin} {nl_name}"
                    body = "Body stays exact after the owner edits this note."
                    filename = f"kiln-{origin.replace('_', '-')}-{nl_name}-{'bom' if bom else 'nobom'}.md"
                    original = _note_bytes(origin=origin, title=title, body=body, newline=newline, bom=bom)
                    path = self._write(filename, original)
                    rec = get_note(filename, paths=self.paths)
                    self.assertEqual(rec.origin, origin, filename)
                    self.assertEqual(rec.title, title, filename)
                    updated = update_note(
                        filename,
                        body + " Extra sentence for the update.",
                        expected_sha256=rec.sha256,
                        paths=self.paths,
                    )
                    self.assertEqual(updated["status"], "saved", filename)
                    after = path.read_bytes()
                    self.assertEqual(after.startswith(BOM), bom, filename)
                    if newline == "\r\n":
                        self.assertIn(b"\r\n", after, filename)
                        self.assertNotIn(b"\n", after.replace(b"\r\n", b""), filename)
                    else:
                        self.assertNotIn(b"\r\n", after, filename)
                    decoded = after.decode("utf-8-sig")
                    meta, _ = parse_note(decoded, filename)
                    self.assertEqual(meta.get("origin"), origin, filename)
                    self.assertEqual(meta.get("title"), title, filename)
                    self.assertEqual(read_recorded_origin(decoded), origin, filename)
                    bak = Path(self.paths.notes_dir).resolve() / ".history" / f"{filename}.{_sha(original)[:16]}.bak"
                    self.assertEqual(bak.read_bytes(), original, filename)
        self.assertEqual(n, 16)

    def test_parse_and_reader_see_origin_through_bom_and_crlf(self):
        for bom in (False, True):
            for nl_name, newline in NEWLINES:
                text = _note_bytes(
                    origin="agent_capture",
                    title="Kiln",
                    body="Kiln fires Tuesday evenings every week.",
                    newline=newline,
                    bom=bom,
                ).decode("utf-8")
                with self.subTest(bom=bom, nl=nl_name):
                    meta, _ = parse_note(text, "kiln.md")
                    self.assertEqual(meta.get("origin"), "agent_capture")
                    self.assertEqual(meta.get("title"), "Kiln")
                    self.assertEqual(read_recorded_origin(text), "agent_capture")

    def test_must_not_fire_lf_create_and_body_bom(self):
        created = create_note("Fresh note", "Plain owner body for a new note.", paths=self.paths)
        fresh = (Path(self.paths.notes_dir).resolve() / created["filename"]).read_bytes()
        self.assertFalse(fresh.startswith(BOM))
        self.assertNotIn(b"\r\n", fresh)

        lf = _note_bytes(origin="owner_note", title="LF note", body="LF body text here.", newline="\n", bom=False)
        path = self._write("lf-plain.md", lf)
        rec = get_note("lf-plain.md", paths=self.paths)
        update_note("lf-plain.md", "LF body text here. Updated.", expected_sha256=rec.sha256, paths=self.paths)
        after = path.read_bytes()
        self.assertFalse(after.startswith(BOM))
        self.assertNotIn(b"\r\n", after)

        body_bom = _note_bytes(
            origin="owner_import",
            title="Body BOM",
            body="Visible body \ufeff with an interior BOM mark.",
            newline="\n",
            bom=False,
        )
        path = self._write("body-bom.md", body_bom)
        rec = get_note("body-bom.md", paths=self.paths)
        self.assertEqual(rec.origin, "owner_import")
        update_note("body-bom.md", rec.body or "", expected_sha256=rec.sha256, paths=self.paths)
        after = path.read_bytes()
        self.assertFalse(after.startswith(BOM))
        self.assertEqual(
            read_recorded_origin("---\norigin: \ufeffowner_note\n---\nBody text here for the neighbour.\n"),
            "unknown",
        )


if __name__ == "__main__":
    unittest.main()
