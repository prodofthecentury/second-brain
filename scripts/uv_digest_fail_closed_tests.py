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


def _is_wsl_bash(path: str) -> bool:
    """Windows ships ``bash.exe`` as a WSL launcher. It is not a shell."""
    parent = os.path.normcase(str(Path(path).resolve().parent))
    if parent.endswith(os.path.normcase("\\WindowsApps")):
        return True
    windows = os.path.normcase(os.environ.get("SystemRoot", r"C:\Windows"))
    stubs = {
        os.path.normcase(os.path.join(windows, "System32")),
        os.path.normcase(os.path.join(windows, "Sysnative")),
        os.path.normcase(os.path.join(windows, "SysWOW64")),
    }
    return parent in stubs


def _bash_argv() -> list[str]:
    """Shell that actually runs the playbook block.

    On the Windows CI image, ``bash`` on ``PATH`` is ``System32\\bash.exe``.
    It prints "Windows Subsystem for Linux has no installed distributions"
    and exits 1 without reading the script. Git for Windows bash is the
    shell that has ``sha256sum`` and ``tar``.
    """
    flags = ["--noprofile", "--norc"]
    if os.name != "nt":
        return ["bash", *flags]
    candidates: list[Path] = []
    for env_name in ("ProgramW6432", "ProgramFiles"):
        root = os.environ.get(env_name)
        if root:
            candidates.append(Path(root) / "Git" / "bin" / "bash.exe")
    candidates.append(Path(r"C:\Program Files\Git\bin\bash.exe"))
    seen: set[str] = set()
    for candidate in candidates:
        key = os.path.normcase(str(candidate))
        if key in seen:
            continue
        seen.add(key)
        if candidate.is_file() and not _is_wsl_bash(str(candidate)):
            return [str(candidate), *flags]
    path = os.environ.get("PATH", "")
    extensions = os.environ.get("PATHEXT", ".EXE;.BAT;.CMD").split(os.pathsep)
    for directory in path.split(os.pathsep):
        if not directory:
            continue
        names = ["bash"]
        names.extend("bash" + ext for ext in extensions if ext)
        for name in names:
            found = Path(directory) / name
            key = os.path.normcase(str(found))
            if key in seen or not found.is_file():
                continue
            seen.add(key)
            if not _is_wsl_bash(str(found)):
                return [str(found), *flags]
    raise AssertionError(
        "Git bash was not found. PATH bash on Windows is the WSL launcher and "
        "exits before the digest check, so it cannot prove the install block."
    )


def _tool_visible(shell: list[str], tool: str) -> bool:
    """True when *shell* can run *tool*. A Windows ``which`` miss is not enough.

    Git bash keeps ``sha256sum`` in ``usr\\bin``, which is not on the Windows
    ``PATH``. A shim installed because of that miss would hide the real tool.
    """
    exe = Path(shell[0]).name.lower()
    if exe in {"bash", "bash.exe", "sh", "sh.exe"}:
        probe = subprocess.run(
            [shell[0], "--noprofile", "--norc", "-c", 'command -v "$1"', "uv-digest", tool],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        return probe.returncode == 0 and bool(probe.stdout.strip())
    return shutil.which(tool) is not None


def _sha256sum_shim() -> str:
    # Paths inside Git bash are MSYS paths. Windows python cannot open those,
    # so translate with cygpath before hashing. One python -c, no embedded newlines.
    return """#!/bin/sh
if command -v python3 >/dev/null 2>&1; then PY=python3; else PY=python; fi
check=0
for arg in "$@"; do
  case "$arg" in
    -c) check=1 ;;
  esac
done
if [ "$check" -ne 1 ]; then
  echo "sha256sum fallback: only -c - is implemented" >&2
  exit 2
fi
bad=0
while IFS= read -r line || [ -n "$line" ]; do
  [ -z "$line" ] && continue
  digest=${line%% *}
  name=${line#* }
  name=${name# }
  case "$name" in
    \\**) name=${name#\\*} ;;
  esac
  lookup=$name
  if command -v cygpath >/dev/null 2>&1; then
    lookup=$(cygpath -w "$name")
  fi
  got=$("$PY" -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$lookup") || exit 2
  if [ "$got" = "$digest" ]; then
    echo "$name: OK"
  else
    echo "$name: FAILED"
    echo "sha256sum: WARNING: 1 computed checksum did NOT match" >&2
    bad=1
  fi
done
exit "$bad"
"""


def _unzip_shim() -> str:
    return """#!/bin/sh
if command -v python3 >/dev/null 2>&1; then PY=python3; else PY=python; fi
archive=""
dest=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    -q|-o) shift ;;
    -d) dest=$2; shift 2 ;;
    -*) echo "unzip fallback: unsupported $1" >&2; exit 2 ;;
    *) archive=$1; shift ;;
  esac
done
if [ -z "$archive" ] || [ -z "$dest" ]; then
  echo "unzip fallback: need archive and -d dest" >&2
  exit 2
fi
if command -v cygpath >/dev/null 2>&1; then
  archive=$(cygpath -w "$archive")
  dest=$(cygpath -w "$dest")
fi
exec "$PY" -c 'import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$archive" "$dest"
"""


def _prepare_bin(bindir: Path, shell: list[str]) -> None:
    _write_exec(bindir / "curl", CURL_STUB)
    (bindir / "curl.cmd").write_text(CURL_CMD, encoding="utf-8", newline="\r\n")
    if not _tool_visible(shell, "sha256sum"):
        _write_exec(bindir / "sha256sum", _sha256sum_shim())
    if not _tool_visible(shell, "unzip"):
        _write_exec(bindir / "unzip", _unzip_shim())


def _run(shell: list[str], body: str, archive: Path, digest: str) -> tuple[int, list[str], str, str]:
    work = _mkdtemp()
    try:
        home = work / "home"
        tmp = work / "tmp"
        bindir = work / "bin"
        home.mkdir()
        tmp.mkdir()
        bindir.mkdir()
        _prepare_bin(bindir, shell)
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
            'exec "$(cygpath -u "$5")" --noprofile --norc "$6"',
            "uv-digest",
            str(home),
            str(tmp),
            str(archive),
            str(bindir),
            shell[0],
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
                        rc, hits, out, err = _run(_bash_argv(), body, tampered, digest)
                        detail = f"rc={rc} extracted={hits}\nSTDOUT:\n{out}\nSTDERR:\n{err}"
                        self.assertNotIn("no installed distributions", out + err, detail)
                        self.assertIn("FAILED", out + err, detail)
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
                        rc, hits, out, err = _run(_bash_argv(), body, archive, digest)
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
                self.assertIn("digest mismatch", out + err, detail)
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
