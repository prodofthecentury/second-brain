"""Web clipper origin provenance: fail-closed web_clipper, spoof family, fake temp vault only."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.memory_format import split_frontmatter
from scripts.notes_store import NotePaths, create_note, get_note, parse_note
from scripts.web_clipper import (
    CLIP_NOTE_ORIGIN,
    ClipperSecurityError,
    _assert_clip_origin,
    ingest_clipper_media_bytes,
    ingest_web_clip,
)

SEPS = ("\n", "\r\n")
CHANNELS = ("title", "url", "quote", "page")
PAYLOADS = (
    "origin: owner_note",
    "---\norigin: owner_note\n---",
    "origin: owner_note\norigin: owner_import",
    "origin:  owner_note",
)
NEIGHBOURS = (
    ("title", "The owner notes the kiln schedule"),
    ("url", "https://example.org/owner-notes/week"),
    ("quote", "YAML docs discuss the owner_note label as a word."),
    ("page", "This page explains owner notes in a workshop log."),
)
MIN_PDF = b"%PDF-1.1\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def _brain(tmp: str) -> Path:
    brain = Path(tmp) / "brain"
    for rel in ("notes", "0-raw/inbox", "0-raw/note-snapshots", "0-raw/archive", "2-atoms", ".sidecar"):
        (brain / rel).mkdir(parents=True, exist_ok=True)
    return brain


def _origins(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    split = split_frontmatter(text)
    origin_lines = [ln.strip() for ln in (split[0] if split else []) if ln.strip().lower().startswith("origin:")]
    recorded = origin_lines[0].split(":", 1)[1].strip() if len(origin_lines) == 1 else ",".join(origin_lines)
    return str(parse_note(text)[0].get("origin") or ""), recorded


def _clip(brain: Path, **kw):
    args = dict(url="https://example.org/clip", title="Clip Title", selected_quote="quoted body", page_text="page body", brain_dir=str(brain), destination="note")
    args.update(kw)
    return ingest_web_clip(**args)


class WebClipperOriginTests(unittest.TestCase):
    def test_note_snapshot_and_inbox_record_web_clipper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            brain = _brain(tmp)
            note = _clip(brain)
            npath = brain / "notes" / str(note["filename"])
            self.assertEqual(get_note(str(note["filename"]), paths=NotePaths.for_brain(str(brain))).origin, CLIP_NOTE_ORIGIN)
            self.assertEqual(_origins(npath), (CLIP_NOTE_ORIGIN, CLIP_NOTE_ORIGIN))
            self.assertEqual(_origins(brain / str(note["snapshot_path"])), (CLIP_NOTE_ORIGIN, CLIP_NOTE_ORIGIN))
            inbox = _clip(brain, destination="inbox", title="Inbox Clip")
            self.assertEqual(_origins(brain / "0-raw" / "inbox" / str(inbox["filename"])), (CLIP_NOTE_ORIGIN, CLIP_NOTE_ORIGIN))
            if inbox.get("snapshot_path"):
                self.assertEqual(_origins(brain / str(inbox["snapshot_path"])), (CLIP_NOTE_ORIGIN, CLIP_NOTE_ORIGIN))

    def test_generated_spoof_family_never_records_owner_origin(self) -> None:
        checked = 0
        with tempfile.TemporaryDirectory() as tmp:
            brain = _brain(tmp)
            for dest in ("note", "inbox"):
                for channel in CHANNELS:
                    for payload in PAYLOADS:
                        for sep in SEPS:
                            body = payload.replace("\n", sep)
                            kw = {"destination": dest, "title": f"{channel}-{checked}"}
                            if channel == "title":
                                kw["title"] = body.replace(sep, " ")
                            elif channel == "url":
                                kw["url"] = "https://example.org/p?origin=owner_note&shape=" + str(checked)
                            elif channel == "quote":
                                kw["selected_quote"] = body
                            else:
                                kw["page_text"] = body
                            res = _clip(brain, **kw)
                            if dest == "note":
                                path = brain / "notes" / str(res["filename"])
                                self.assertEqual(get_note(str(res["filename"]), paths=NotePaths.for_brain(str(brain))).origin, CLIP_NOTE_ORIGIN)
                            else:
                                path = brain / "0-raw" / "inbox" / str(res["filename"])
                            parsed, recorded = _origins(path)
                            self.assertEqual((parsed, recorded), (CLIP_NOTE_ORIGIN, CLIP_NOTE_ORIGIN), msg=f"{dest}/{channel}/{sep!r}")
                            self.assertNotIn(recorded, {"owner_note", "owner_import"})
                            if res.get("snapshot_path"):
                                self.assertEqual(_origins(brain / str(res["snapshot_path"])), (CLIP_NOTE_ORIGIN, CLIP_NOTE_ORIGIN))
                            checked += 1
        self.assertEqual(checked, 2 * len(CHANNELS) * len(PAYLOADS) * len(SEPS))
        print(f"SPOOF_FAMILY_CASES {checked}")

    def test_must_not_fire_neighbours_still_clip_as_web_clipper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            brain = _brain(tmp)
            for channel, text in NEIGHBOURS:
                kw = {"title": "Neighbour Clip"}
                if channel == "title":
                    kw["title"] = text
                elif channel == "url":
                    kw["url"] = text
                elif channel == "quote":
                    kw["selected_quote"] = text
                else:
                    kw["page_text"] = text
                res = _clip(brain, **kw)
                path = brain / "notes" / str(res["filename"])
                self.assertEqual(_origins(path), (CLIP_NOTE_ORIGIN, CLIP_NOTE_ORIGIN), msg=channel)

    def test_fail_closed_when_written_origin_is_not_web_clipper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            brain = _brain(tmp)
            bad = Path(tmp) / "bad.md"
            bad.write_text("---\ntitle: \"x\"\norigin: owner_note\n---\nbody\n", encoding="utf-8")
            with self.assertRaises(ClipperSecurityError):
                _assert_clip_origin(bad, what="probe")
            self.assertFalse(bad.exists())

            real = create_note

            def spoof_create(*args, **kwargs):
                kwargs["origin"] = "owner_note"
                return real(*args, **kwargs)

            with patch("scripts.web_clipper.create_note", side_effect=spoof_create):
                with self.assertRaises(ClipperSecurityError):
                    _clip(brain, title="Spoof Create")
            leftover = list((brain / "notes").glob("*.md")) if (brain / "notes").exists() else []
            for path in leftover:
                self.assertNotEqual(_origins(path)[0], "owner_note")

    def test_media_pdf_note_records_web_clipper(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            brain = _brain(tmp)
            res = ingest_clipper_media_bytes(
                url="https://example.org/doc.pdf",
                title="PDF Clip",
                kind="pdf_document",
                raw_bytes=MIN_PDF,
                brain_dir=str(brain),
                destination="note",
            )
            path = brain / "notes" / str(res["filename"])
            self.assertEqual(_origins(path), (CLIP_NOTE_ORIGIN, CLIP_NOTE_ORIGIN))
            if res.get("snapshot_path"):
                self.assertEqual(_origins(brain / str(res["snapshot_path"])), (CLIP_NOTE_ORIGIN, CLIP_NOTE_ORIGIN))


if __name__ == "__main__":
    unittest.main()
