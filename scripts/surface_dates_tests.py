#!/usr/bin/env python3
"""Unit tests for scripts/surface_dates.py. Fake temp vaults only."""
from __future__ import annotations

import os, random, subprocess, sys, tempfile, unittest
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "surface_dates.py"
AS_OF = "2026-12-26"


def _env(home: Path) -> dict[str, str]:
    env = os.environ.copy()
    env.update({"HOME": str(home), "USERPROFILE": str(home), "LOCALAPPDATA": str(home), "XDG_DATA_HOME": str(home)})
    env.pop("BRAIN_VAULT_DIR", None)
    env.pop("BRAIN_DIR", None)
    return env


class SurfaceDatesTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.home, self.vault = root / "home", root / "copy"
        self.home.mkdir()
        (self.vault / "notes").mkdir(parents=True)
        (self.vault / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
        self.env = _env(self.home)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, name: str, data: bytes) -> Path:
        path = self.vault / "notes" / name
        path.write_bytes(data)
        return path

    def run_scan(self, *extra: str) -> subprocess.CompletedProcess[str]:
        cmd = [sys.executable, str(SCRIPT), "--vault-copy", str(self.vault), *extra]
        return subprocess.run(cmd, cwd=REPO, env=self.env, capture_output=True, text=True, check=False)

    def rows(self, proc: subprocess.CompletedProcess[str]) -> list[tuple[str, str, int, str]]:
        return [(d, r, int(o), s) for d, r, o, s in (line.split("\t") for line in proc.stdout.splitlines())]

    def test_valid_date_on_or_after_as_of_is_shown_byte_equal(self) -> None:
        path = self.write("a.md", b"meet on 2026-12-27 please\n")
        proc = self.run_scan("--as-of", AS_OF)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        day, rel, offset, span = self.rows(proc)[0]
        self.assertEqual((day, rel, span), ("2026-12-27", "notes/a.md", "2026-12-27"))
        self.assertEqual(path.read_bytes()[offset:offset + 10], b"2026-12-27")

    def test_invalid_calendar_dates_are_not_extracted(self) -> None:
        self.write("bad.md", b"2026-02-30 2026-13-01 2026-00-10 2025-02-29\n")
        proc = self.run_scan("--as-of", "2025-01-01")
        self.assertEqual((proc.returncode, proc.stdout), (0, ""))

    def test_leap_day_extracted_non_leap_rejected(self) -> None:
        self.write("leap.md", b"2024-02-29 and 2025-02-29\n")
        self.assertEqual([r[0] for r in self.rows(self.run_scan("--as-of", "2024-02-29"))], ["2024-02-29"])

    def test_leading_digit_boundary_does_not_fire(self) -> None:
        self.write("lead.md", b"id 12026-12-26\n")
        self.assertEqual(self.run_scan("--as-of", AS_OF).stdout, "")

    def test_trailing_digit_boundary_does_not_fire(self) -> None:
        self.write("trail.md", b"id 2026-12-261\n")
        self.assertEqual(self.run_scan("--as-of", AS_OF).stdout, "")

    def test_non_digit_neighbours_do_fire(self) -> None:
        self.write("ok.md", b"x2026-12-26x\n")
        self.assertEqual([r[3] for r in self.rows(self.run_scan("--as-of", AS_OF))], ["2026-12-26"])

    def test_missing_as_of_is_refused(self) -> None:
        self.write("a.md", b"2026-12-26\n")
        proc = self.run_scan()
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, "")

    def test_timezone_and_datetime_as_of_are_refused(self) -> None:
        self.write("a.md", b"2026-12-26\n")
        for raw in ("2026-12-26T00:00:00", "2026-12-26T00:00:00+13:00", "2026-12-26Z", "2026-12-26+13:00"):
            proc = self.run_scan("--as-of", raw)
            self.assertNotEqual(proc.returncode, 0, raw)
            self.assertIn("Refusing --as-of", proc.stderr)

    def test_invalid_as_of_calendar_is_refused(self) -> None:
        proc = self.run_scan("--as-of", "2026-02-30")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Refusing --as-of", proc.stderr)

    def test_compact_as_of_is_refused(self) -> None:
        self.assertNotEqual(self.run_scan("--as-of", "20261226").returncode, 0)

    def test_as_of_equal_includes_day_before_excludes(self) -> None:
        self.write("eq.md", b"2026-12-26\n2026-12-25\n")
        self.assertEqual([r[0] for r in self.rows(self.run_scan("--as-of", AS_OF))], ["2026-12-26"])

    def test_scanner_source_has_no_date_today(self) -> None:
        src = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("date.today(", src)
        self.assertIn("(?<!\\d)", src)
        self.assertIn("fromisoformat", src)

    def test_unmarked_vault_is_refused(self) -> None:
        (self.vault / ".sb-vault-copy").unlink()
        proc = self.run_scan("--as-of", AS_OF)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(".sb-vault-copy", proc.stderr)

    def test_scan_is_read_only(self) -> None:
        path = self.write("a.md", b"due 2026-12-28\n")
        before = path.read_bytes()
        listing = sorted(p.relative_to(self.vault).as_posix() for p in self.vault.rglob("*"))
        self.assertEqual(self.run_scan("--as-of", AS_OF).returncode, 0)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(sorted(p.relative_to(self.vault).as_posix() for p in self.vault.rglob("*")), listing)

    def test_crlf_line_slice_is_byte_equal(self) -> None:
        path = self.write("crlf.md", b"due 2026-12-28\r\nnext\r\n")
        offset = self.rows(self.run_scan("--as-of", AS_OF))[0][2]
        self.assertEqual(path.read_bytes()[offset:offset + 10], b"2026-12-28")

    def test_two_dates_on_one_line_keep_offsets(self) -> None:
        path = self.write("two.md", b"from 2026-12-27 to 2026-12-28\n")
        rows = self.rows(self.run_scan("--as-of", AS_OF))
        self.assertEqual([r[0] for r in rows], ["2026-12-27", "2026-12-28"])
        for day, _rel, offset, span in rows:
            self.assertEqual(path.read_bytes()[offset:offset + 10], span.encode("ascii"))
            self.assertEqual(span, day)

    def test_compact_note_date_without_hyphens_does_not_fire(self) -> None:
        self.write("compact.md", b"20261226\n")
        self.assertEqual(self.run_scan("--as-of", AS_OF).stdout, "")

    def test_generated_family_valid_and_boundary_neighbours(self) -> None:
        rng, as_of, fire, nofire = random.Random(20261226), date(2026, 1, 1), [], []
        for _ in range(12):
            iso = (as_of + timedelta(days=rng.randint(0, 360))).isoformat()
            fire.append(iso)
            nofire.extend(("1" + iso, iso + "1", iso[:8] + "32"))
        path = self.write("family.md", (" ".join(fire + nofire) + "\n").encode("ascii"))
        proc = self.run_scan("--as-of", as_of.isoformat())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        shown = [r[3] for r in self.rows(proc)]
        self.assertEqual(sorted(shown), sorted(fire))
        raw = path.read_bytes()
        for _d, _r, offset, span in self.rows(proc):
            self.assertEqual(raw[offset:offset + 10], span.encode("ascii"))
        for bad in nofire:
            self.assertNotIn(bad, shown)


if __name__ == "__main__":
    unittest.main()
