# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Fail-closed uv install blocks in the test-all playbook.

Stdlib unittest only. CI runs this via test_all.py suite id
``uv_digest_fail_closed``. No network: curl is a local stub, and the
work directory comes from ``mktemp -d``.
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import stat
import subprocess
import tarfile
import unittest
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAYBOOK = ROOT / "buildlog" / "playbooks" / "test-all-needs-uv-on-path.md"

REQUIRED_ASSETS = {
    "uv-x86_64-unknown-linux-gnu.tar.gz",
    "uv-aarch64-unknown-linux-gnu.tar.gz",
    "uv-aarch64-apple-darwin.tar.gz",
    "uv-x86_64-apple-darwin.tar.gz",
    "uv-x86_64-pc-windows-msvc.zip",
}
UV_NAMES = {"uv", "uvx", "uv.exe", "uvx.exe"}
FENCE_RE = re.compile(r"^```([A-Za-z0-9_+-]*)\n(.*?)^```", re.M | re.S)
ROW_RE = re.compile(
    r"^\| (?P<platform>[^|\n]+?) \| (?P<asset>uv-\S+) \| (?P<digest>[0-9a-f]{64}) \|",
    re.M,
)
CHAIN_RE = re.compile(r"sha256sum\s+-c\s+-\s+&&\s+(tar|unzip)\b")
PS_HASH_RE = re.compile(
    r"(?s)Get-FileHash.*?if\s*\([^)]*-ne[^)]*\)\s*\{\s*throw\b.*\}.*?Expand-Archive"
)

UV_SH = "#!/bin/sh\necho uv 0.13.13\nexit 0\n"
UVX_SH = "#!/bin/sh\necho uvx 0.13.13\nexit 0\n"

CURL_STUB = """#!/bin/sh
out=""
i=1
while [ "$i" -le "$#" ]; do
  eval "a=\\${$i}"
  case "$a" in
    -fsSLo|-o|--output)
      i=$((i+1))
      eval "out=\\${$i}"
      ;;
  esac
  i=$((i+1))
done
if [ -z "$out" ]; then
  echo "curl stub: no output path" >&2
  exit 2
fi
cp "$UV_FAKE_ARCHIVE" "$out"
"""

CURL_CMD = r"""@echo off
setlocal EnableExtensions
set "OUT="
:loop
if "%~1"=="" goto done
if /I "%~1"=="-fsSLo" (
  set "OUT=%~2"
  shift
  shift
  goto loop
)
if /I "%~1"=="-o" (
  set "OUT=%~2"
  shift
  shift
  goto loop
)
shift
goto loop
:done
if "%OUT%"=="" exit /b 2
copy /Y "%UV_FAKE_ARCHIVE%" "%OUT%" >nul
exit /b 0
"""


@dataclass(frozen=True)
class Platform:
    platform: str
    asset: str
    digest: str

    @property
    def stem(self) -> str:
        if self.asset.endswith(".tar.gz"):
            return self.asset[: -len(".tar.gz")]
        if self.asset.endswith(".zip"):
            return self.asset[: -len(".zip")]
        return self.asset


@dataclass(frozen=True)
class Fence:
    lang: str
    body: str


def platforms(text: str) -> list[Platform]:
    return [Platform(**m.groupdict()) for m in ROW_RE.finditer(text)]


def fences(text: str) -> list[Fence]:
    return [Fence(lang.lower(), body) for lang, body in FENCE_RE.findall(text)]


def bash_blocks(text: str, stem: str) -> list[str]:
    return [
        block.body
        for block in fences(text)
        if block.lang in {"bash", "sh"} and stem in block.body and "sha256sum" in block.body
    ]


def powershell_blocks(text: str, stem: str) -> list[str]:
    return [
        block.body
        for block in fences(text)
        if block.lang in {"powershell", "pwsh", "ps1"} and stem in block.body
    ]


def _mkdtemp() -> Path:
    """Directory from ``mktemp -d``.

    Git for Windows prints an MSYS path such as ``/tmp/tmp.XXXX``. Python on
    Windows cannot see that path, so translate it with ``cygpath -w`` when the
    printed path is not already a directory.
    """
    raw = subprocess.check_output(["mktemp", "-d"], text=True).strip()
    path = Path(raw)
    if path.is_dir():
        return path
    if shutil.which("cygpath"):
        converted = subprocess.check_output(["cygpath", "-w", raw], text=True).strip()
        path = Path(converted)
        if path.is_dir():
            return path
    raise RuntimeError(f"mktemp -d did not create a directory: {raw!r}")


def _write_exec(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def _archive(asset: str, dest: Path) -> None:
    stem = asset[: -len(".tar.gz")] if asset.endswith(".tar.gz") else asset[: -len(".zip")]
    uv = UV_SH.encode()
    uvx = UVX_SH.encode()
    if asset.endswith(".tar.gz"):
        with tarfile.open(dest, "w:gz") as tf:
            for name, data in ((f"{stem}/uv", uv), (f"{stem}/uvx", uvx)):
                info = tarfile.TarInfo(name)
                info.size = len(data)
                info.mode = 0o755
                info.mtime = 0
                tf.addfile(info, io.BytesIO(data))
        return
    with zipfile.ZipFile(dest, "w") as zf:
        for name, data in (
            ("uv", uv),
            ("uvx", uvx),
            ("uv.exe", uv),
            (f"{stem}/uv", uv),
            (f"{stem}/uvx", uvx),
        ):
            info = zipfile.ZipInfo(name)
            info.external_attr = 0o100755 << 16
            info.create_system = 3
            info.date_time = (2026, 12, 10, 0, 0, 0)
            zf.writestr(info, data)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tamper(src: Path, dest: Path) -> None:
    dest.write_bytes(src.read_bytes() + b"x")


def _pin_digest(body: str, digest: str) -> str:
    replaced, count = re.subn(r"\b[0-9a-f]{64}\b", digest, body)
    if count < 1:
        raise AssertionError("install block has no 64-hex digest to pin")
    return replaced


def _uv_files(home: Path) -> list[str]:
    if not home.exists():
        return []
    found = [str(path.relative_to(home)) for path in home.rglob("*") if path.is_file() and path.name in UV_NAMES]
    return sorted(found)


def _python_command_shim(kind: str) -> str:
    if kind == "sha256sum":
        program = r"""
import hashlib, sys
def check(lines):
    bad = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        digest, name = line.split(None, 1)
        if name.startswith("*"):
            name = name[1:]
        got = hashlib.sha256(open(name, "rb").read()).hexdigest()
        if got != digest.lower():
            print(f"{name}: FAILED")
            print("sha256sum: WARNING: 1 computed checksum did NOT match", file=sys.stderr)
            bad = 1
        else:
            print(f"{name}: OK")
    return bad
argv = sys.argv[1:]
if "-c" in argv and "-" in argv:
    raise SystemExit(check(sys.stdin.read().splitlines()))
print("sha256sum fallback: only -c - is implemented", file=sys.stderr)
raise SystemExit(2)
"""
    elif kind == "unzip":
        program = r"""
import sys, zipfile
args = sys.argv[1:]
archive = None
dest = None
i = 0
while i < len(args):
    a = args[i]
    if a in ("-q", "-o"):
        i += 1
        continue
    if a == "-d":
        i += 1
        dest = args[i]
    elif a.startswith("-"):
        print("unzip fallback: unsupported " + a, file=sys.stderr)
        raise SystemExit(2)
    else:
        archive = a
    i += 1
if not archive or not dest:
    print("unzip fallback: need archive and -d dest", file=sys.stderr)
    raise SystemExit(2)
with zipfile.ZipFile(archive) as zf:
    zf.extractall(dest)
"""
    else:
        raise AssertionError(kind)
    return (
        "#!/bin/sh\n"
        "if command -v python3 >/dev/null 2>&1; then PY=python3; else PY=python; fi\n"
        f'exec "$PY" -c {program!r} "$@"\n'
    )


def _prepare_bin(bindir: Path) -> None:
    _write_exec(bindir / "curl", CURL_STUB)
    (bindir / "curl.cmd").write_text(CURL_CMD, encoding="utf-8", newline="\r\n")
    if shutil.which("sha256sum") is None:
        _write_exec(bindir / "sha256sum", _python_command_shim("sha256sum"))
    if shutil.which("unzip") is None:
        _write_exec(bindir / "unzip", _python_command_shim("unzip"))


def _run(shell: list[str], body: str, archive: Path, digest: str) -> tuple[int, list[str], str, str]:
    work = _mkdtemp()
    try:
        home = work / "home"
        tmp = work / "tmp"
        bindir = work / "bin"
        home.mkdir()
        tmp.mkdir()
        bindir.mkdir()
        _prepare_bin(bindir)
        exe_name = Path(shell[0]).name.lower()
        suffix = ".ps1" if exe_name in {"powershell", "pwsh", "powershell.exe", "pwsh.exe"} else ".sh"
        script = work / f"block{suffix}"
        script.write_text(_pin_digest(body, digest), encoding="utf-8", newline="\n")
        env = os.environ.copy()
        env["HOME"] = str(home)
        env["TMPDIR"] = str(tmp)
        env["UV_FAKE_ARCHIVE"] = str(archive)
        env["PATH"] = str(bindir) + os.pathsep + env.get("PATH", "")
        command = _command(shell, script, home, tmp, archive, bindir)
        proc = subprocess.run(
            command,
            cwd=work,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        detail_out = proc.stdout
        detail_err = proc.stderr
        return proc.returncode, _uv_files(home), detail_out, detail_err
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _powershell_exe() -> str | None:
    return shutil.which("pwsh") or shutil.which("powershell")


def _command(
    shell: list[str],
    script: Path,
    home: Path,
    tmp: Path,
    archive: Path,
    bindir: Path,
) -> list[str]:
    """Build the process argv.

    On Windows, Git bash does not treat a backslash HOME as a directory.
    Pass the Windows paths as arguments and let bash turn them into POSIX
    paths with cygpath. PowerShell keeps the Windows paths.
    """
    exe = Path(shell[0]).name.lower()
    if os.name == "nt" and exe in {"bash", "bash.exe", "sh", "sh.exe"}:
        return [
            shell[0],
            "--noprofile",
            "--norc",
            "-c",
            'export HOME="$(cygpath -u "$1")"; '
            'export TMPDIR="$(cygpath -u "$2")"; '
            'export UV_FAKE_ARCHIVE="$(cygpath -u "$3")"; '
            'export PATH="$(cygpath -u "$4"):$PATH"; '
            'exec bash --noprofile --norc "$5"',
            "uv-digest",
            str(home),
            str(tmp),
            str(archive),
            str(bindir),
            str(script),
        ]
    return [*shell, str(script)]


class UvDigestFailClosedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = PLAYBOOK.read_text(encoding="utf-8")
        cls.rows = platforms(cls.text)
        assets = {row.asset for row in cls.rows}
        missing = REQUIRED_ASSETS - assets
        if missing:
            raise AssertionError(f"playbook table lost required assets: {sorted(missing)}")

    def test_tampered_archive_exits_nonzero_and_does_not_extract(self) -> None:
        for row in self.rows:
            with self.subTest(platform=row.platform, asset=row.asset):
                blocks = bash_blocks(self.text, row.stem)
                self.assertTrue(blocks, f"{row.platform} has no bash install block for {row.stem}")
                archive = self._good_archive(row.asset)
                try:
                    tampered = archive.with_name("tampered-" + archive.name)
                    _tamper(archive, tampered)
                    digest = _sha256(archive)
                    for body in blocks:
                        rc, hits, out, err = _run(["bash", "--noprofile", "--norc"], body, tampered, digest)
                        detail = f"rc={rc} extracted={hits}\nSTDOUT:\n{out}\nSTDERR:\n{err}"
                        self.assertTrue(rc != 0 and hits == [], detail)
                finally:
                    shutil.rmtree(archive.parent, ignore_errors=True)

    def test_correct_digest_extracts(self) -> None:
        blocks_run = 0
        for row in self.rows:
            blocks = bash_blocks(self.text, row.stem)
            for body in blocks:
                blocks_run += 1
                with self.subTest(platform=row.platform, asset=row.asset):
                    archive = self._good_archive(row.asset)
                    try:
                        digest = _sha256(archive)
                        rc, hits, out, err = _run(["bash", "--noprofile", "--norc"], body, archive, digest)
                        detail = f"rc={rc} extracted={hits}\nSTDOUT:\n{out}\nSTDERR:\n{err}"
                        self.assertTrue(hits, detail)
                    finally:
                        shutil.rmtree(archive.parent, ignore_errors=True)
        self.assertGreater(blocks_run, 0, "no bash install block to use as the positive control")

    def test_bash_blocks_start_with_pipefail_and_chain_extract(self) -> None:
        seen = 0
        for row in self.rows:
            for body in bash_blocks(self.text, row.stem):
                seen += 1
                lines = [line.strip() for line in body.splitlines() if line.strip()]
                self.assertTrue(lines, row.platform)
                self.assertEqual(lines[0], "set -euo pipefail", row.platform)
                self.assertTrue(any(CHAIN_RE.search(line) for line in lines), body)
        self.assertGreaterEqual(seen, len(REQUIRED_ASSETS))

    def test_windows_powershell_throws_before_expand(self) -> None:
        windows = [row for row in self.rows if row.asset.endswith(".zip")]
        self.assertEqual(len(windows), 1)
        row = windows[0]
        blocks = powershell_blocks(self.text, row.stem)
        self.assertTrue(blocks, "Windows asset has no PowerShell install block")
        exe = _powershell_exe()
        for body in blocks:
            self.assertIn("$ErrorActionPreference = 'Stop'", body)
            self.assertNotRegex(body, r"(?i)\bcatch\b")
            self.assertRegex(body, PS_HASH_RE)
            hash_at = body.index("Get-FileHash")
            throw_at = body.index("throw", hash_at)
            expand_at = body.index("Expand-Archive")
            self.assertLess(hash_at, throw_at)
            self.assertLess(throw_at, expand_at)
            if exe is None:
                continue
            archive = self._good_archive(row.asset)
            try:
                tampered = archive.with_name("tampered-" + archive.name)
                _tamper(archive, tampered)
                good_digest = _sha256(archive)
                rc, hits, out, err = _run(
                    [exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"],
                    body,
                    tampered,
                    good_digest,
                )
                detail = f"rc={rc} extracted={hits}\nSTDOUT:\n{out}\nSTDERR:\n{err}"
                self.assertTrue(rc != 0 and hits == [], detail)
                rc_ok, hits_ok, out_ok, err_ok = _run(
                    [exe, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"],
                    body,
                    archive,
                    good_digest,
                )
                detail_ok = f"rc={rc_ok} extracted={hits_ok}\nSTDOUT:\n{out_ok}\nSTDERR:\n{err_ok}"
                self.assertTrue(hits_ok, detail_ok)
            finally:
                shutil.rmtree(archive.parent, ignore_errors=True)

    def _good_archive(self, asset: str) -> Path:
        work = _mkdtemp()
        name = "good.zip" if asset.endswith(".zip") else "good.tar.gz"
        path = work / name
        _archive(asset, path)
        return path


if __name__ == "__main__":
    unittest.main()
