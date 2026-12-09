# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Fail-closed uv install block. Table-driven. No network."""
from __future__ import annotations

import hashlib, io, os, re, shutil, stat, subprocess, sys, tarfile, unittest, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAYBOOK = Path(os.environ.get("UV_DIGEST_PLAYBOOK", ROOT / "buildlog/playbooks/test-all-needs-uv-on-path.md"))
PINS = {
    "uv-x86_64-unknown-linux-gnu.tar.gz": "f5721ccf97321af0b405ca7d615a830a332848e3dfb293bcd93e95c829ab37a9",
    "uv-aarch64-unknown-linux-gnu.tar.gz": "0fde2c32458c8679c6abfd391a99a3c313527d777859ac2331aa9882bff0aa9e",
    "uv-aarch64-apple-darwin.tar.gz": "9e859ab62a9ad9a37ad8f33bb6982fd1529f1d6cd166355b77eb30fec703a5e5",
    "uv-x86_64-apple-darwin.tar.gz": "3d03adbdd9f943190a6cc21042396d084f5389a2f2fdeea947616ed8f39d90f5",
    "uv-x86_64-pc-windows-msvc.zip": "b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a",
}
ROW = re.compile(r"^\| (?P<platform>[^|\n]+?) \| (?P<asset>uv-\S+) \| (?P<digest>[0-9a-f]{64}) \|", re.M)
FENCE = re.compile(r"^```([A-Za-z0-9_+-]*)\n(.*?)^```", re.M | re.S)
UV_NAMES = {"uv", "uvx", "uv.exe", "uvx.exe"}
CURL = """#!/bin/sh
out=""
i=1
while [ "$i" -le "$#" ]; do
  eval "a=\\${$i}"
  case "$a" in -fsSLo|-o|--output) i=$((i+1)); eval "out=\\${$i}" ;; esac
  i=$((i+1))
done
[ -n "$out" ] || exit 2
cp "$UV_FAKE_ARCHIVE" "$out"
"""
CURL_CMD = """@echo off\r\nsetlocal EnableExtensions\r\nset \"OUT=\"\r\n:loop\r\nif \"%~1\"==\"\" goto done\r\nif /I \"%~1\"==\"-fsSLo\" (set \"OUT=%~2\" & shift & shift & goto loop)\r\nif /I \"%~1\"==\"-o\" (set \"OUT=%~2\" & shift & shift & goto loop)\r\nshift\r\ngoto loop\r\n:done\r\nif \"%OUT%\"==\"\" exit /b 2\r\ncopy /Y \"%UV_FAKE_ARCHIVE%\" \"%OUT%\" >nul\r\nexit /b 0\r\n"""
UNZIP = """#!/bin/sh
if command -v python3 >/dev/null 2>&1; then PY=python3; else PY=python; fi
a=""; d=""
while [ "$#" -gt 0 ]; do
  case "$1" in -q|-o) shift ;; -d) d=$2; shift 2 ;; *) a=$1; shift ;; esac
done
[ -n "$a" ] && [ -n "$d" ] || exit 2
if command -v cygpath >/dev/null 2>&1; then a=$(cygpath -w "$a"); d=$(cygpath -w "$d"); fi
exec "$PY" -c 'import os,sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); z.extractall(sys.argv[2]); [os.chmod(os.path.join(sys.argv[2], i.filename), (i.external_attr>>16)&0o7777) for i in z.infolist() if (i.external_attr>>16)&0o7777]' "$a" "$d"
"""


def rows(text):
    return [m.groupdict() for m in ROW.finditer(text)]


def fences(text, kind):
    return [body for lang, body in FENCE.findall(text) if lang.lower() in kind]


def bash_block(text):
    blocks = [b for b in fences(text, {"bash", "sh"}) if "sha256sum" in b and "UV_ASSET" in b]
    if len(blocks) != 1:
        raise AssertionError(f"expected one bash install block, found {len(blocks)}")
    return blocks[0]


def ps_block(text):
    blocks = fences(text, {"powershell", "pwsh", "ps1"})
    if len(blocks) != 1:
        raise AssertionError("expected one PowerShell install block")
    return blocks[0]


def _exe(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def _uv(mode: str) -> str:
    ver = "9.9.9" if mode == "bad-version" else "0.13.13"
    return f"""#!/bin/sh
printf '%s\\n' "$*" >> "$UV_INVOCATION_LOG"
case "$1" in sync|run) exit 0 ;; esac
echo "uv {ver}"
exit 0
"""


def _archive(asset: str, dest: Path, uv: str) -> None:
    stem = asset[: -len(".tar.gz")] if asset.endswith(".tar.gz") else asset[: -len(".zip")]
    data = uv.encode()
    other = b"#!/bin/sh\necho uvx\nexit 0\n"
    if asset.endswith(".tar.gz"):
        with tarfile.open(dest, "w:gz") as tf:
            for name, blob in ((f"{stem}/uv", data), (f"{stem}/uvx", other)):
                info = tarfile.TarInfo(name)
                info.size, info.mode, info.mtime = len(blob), 0o755, 0
                tf.addfile(info, io.BytesIO(blob))
        return
    with zipfile.ZipFile(dest, "w") as zf:
        for name in ("uv", "uv.exe", f"{stem}/uv"):
            info = zipfile.ZipInfo(name)
            info.external_attr, info.create_system = 0o100755 << 16, 3
            info.date_time = (2026, 12, 10, 0, 0, 0)
            zf.writestr(info, data)


def _mkdtemp() -> Path:
    raw = subprocess.check_output(["mktemp", "-d"], text=True).strip()
    path = Path(raw)
    if path.is_dir():
        return path
    if shutil.which("cygpath"):
        path = Path(subprocess.check_output(["cygpath", "-w", raw], text=True).strip())
        if path.is_dir():
            return path
    raise RuntimeError(raw)


def _bash():
    flags = ["--noprofile", "--norc"]
    if os.name != "nt":
        return [shutil.which("bash") or "bash", *flags]
    for root in filter(None, (os.environ.get("ProgramW6432"), os.environ.get("ProgramFiles"), r"C:\Program Files")):
        cand = Path(root) / "Git" / "bin" / "bash.exe"
        if cand.is_file() and "windowsapps" not in str(cand).lower() and "system32" not in str(cand).lower():
            return [str(cand), *flags]
    raise AssertionError("Git bash was not found")


def _link(dest: Path, name: str, shell: list[str]) -> None:
    src = shutil.which(name)
    if not src and os.name == "nt":
        probe = subprocess.run([shell[0], "--noprofile", "--norc", "-c", 'command -v "$1"', "x", name], capture_output=True, text=True)
        src = probe.stdout.strip()
        if src.startswith("/") and shutil.which("cygpath"):
            src = subprocess.check_output(["cygpath", "-w", src], text=True).strip()
    if not src:
        raise AssertionError(f"tool {name} is not on PATH")
    try:
        os.symlink(src, dest)
    except OSError:
        shutil.copy2(src, dest)
        dest.chmod(dest.stat().st_mode | stat.S_IEXEC)


def _argv(shell, script, home, tmp, archive, bindir, asset, log, inherit=True):
    exe = Path(shell[0]).name.lower()
    if os.name == "nt" and exe.startswith("bash"):
        # Git bash keeps sha256sum on its own PATH. A closed PATH is what hides it.
        extra = ':$PATH' if inherit else ''
        return [shell[0], "--noprofile", "--norc", "-c",
                'export HOME="$(cygpath -u "$1")"; export TMPDIR="$(cygpath -u "$2")"; '
                'export UV_FAKE_ARCHIVE="$(cygpath -u "$3")"; export UV_ASSET="$4"; '
                'export UV_INVOCATION_LOG="$(cygpath -u "$5")"; export PATH="$(cygpath -u "$6")' + extra + '"; '
                'exec "$(cygpath -u "$8")" --noprofile --norc "$7"',
                "uv", str(home), str(tmp), str(archive), asset, str(log), str(bindir), str(script), shell[0]]
    if exe.startswith("pwsh") or exe.startswith("powershell"):
        return [shell[0], "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
    return [*shell, str(script)]


def run_case(body, asset, archive, *, hashers, rewrite, fixture, mode, plant, shell=None):
    """Run one block. hashers: system, shasum, or none. No Python sha256sum shim."""
    shell = shell or _bash()
    work = _mkdtemp()
    try:
        home, tmp, bindir = work / "home", work / "tmp", work / "bin"
        for p in (home, tmp, bindir):
            p.mkdir()
        (home / ".bashrc").write_text("# home\n", encoding="utf-8")
        (home / ".cache" / "uv").mkdir(parents=True)
        log = work / "uv.log"
        log.write_text("", encoding="utf-8")
        uv = _uv(mode)
        if plant:
            local = home / ".local" / "bin"
            local.mkdir(parents=True)
            _exe(local / "uv", uv)
            _exe(bindir / "uv", uv)
        _exe(bindir / "curl", CURL)
        (bindir / "curl.cmd").write_text(CURL_CMD, encoding="utf-8", newline="")
        # Git bash on windows-latest has no unzip. The zip asset needs the shim.
        # A tar.gz case must not require unzip, and a Python sha256sum shim is never used.
        needs_unzip = "unzip " in body and "windows-msvc" in asset
        if hashers == "system":
            path = str(bindir) + os.pathsep + os.environ.get("PATH", "")
            if needs_unzip and not shutil.which("unzip"):
                _exe(bindir / "unzip", UNZIP)
        else:
            for name in ("mktemp", "mkdir", "rm", "cp", "tar", "gzip", "cut", "cat", "tr"):
                if not (bindir / name).exists():
                    _link(bindir / name, name, shell)
            if needs_unzip and not shutil.which("unzip"):
                _exe(bindir / "unzip", UNZIP)
            elif needs_unzip:
                _link(bindir / "unzip", "unzip", shell)
            if hashers == "shasum":
                _link(bindir / "shasum", "shasum", shell)
            if (bindir / "sha256sum").exists():
                raise AssertionError("sha256sum must not be planted for this case")
            path = str(bindir)
        script_body = body
        if rewrite:
            if rewrite not in body:
                raise AssertionError("block is missing this platform pin")
            script_body = body.replace(rewrite, fixture)
        suffix = ".ps1" if "powershell" in Path(shell[0]).name.lower() or "pwsh" in Path(shell[0]).name.lower() else ".sh"
        script = work / f"block{suffix}"
        script.write_text(script_body, encoding="utf-8", newline="\n")
        env = os.environ.copy()
        env.update(HOME=str(home), TMPDIR=str(tmp), UV_FAKE_ARCHIVE=str(archive), UV_ASSET=asset,
                   UV_INVOCATION_LOG=str(log), PATH=path)
        proc = subprocess.run(_argv(shell, script, home, tmp, archive, bindir, asset, log, hashers == "system"), cwd=work, env=env,
                              capture_output=True, text=True, timeout=30, check=False)
        invoked = [ln for ln in log.read_text(encoding="utf-8").splitlines() if ln]
        hits = sorted(str(p.relative_to(home)) for p in home.rglob("*") if p.is_file() and p.name in UV_NAMES)
        left = sorted(str(p.relative_to(tmp)) for p in tmp.rglob("*"))
        cached = (home / ".local" / "bin" / "uv").read_text(encoding="utf-8") if plant else ""
        return proc.returncode, invoked, hits, left, proc.stdout + proc.stderr, "UV_INVOCATION_LOG" in cached
    finally:
        shutil.rmtree(work, ignore_errors=True)


class UvDigestFailClosedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = PLAYBOOK.read_text(encoding="utf-8")
        cls.rows = rows(cls.text)
        got = {r["asset"]: r["digest"] for r in cls.rows}
        if got != PINS:
            raise AssertionError(f"table pins are not the L-0078 digests: {got}")
        cls.bash = bash_block(cls.text)
        cls.ps = ps_block(cls.text)

    def _arch(self, asset, mode="ok"):
        work = _mkdtemp()
        path = work / ("good.zip" if asset.endswith(".zip") else "good.tar.gz")
        _archive(asset, path, _uv(mode))
        return work, path

    def test_matrix(self):
        """Tamper, match, cached uv, shasum, missing hasher, bad version. TMPDIR empty on each."""
        cases = []
        for row in self.rows:
            stem = row["asset"].replace(".tar.gz", "").replace(".zip", "")
            cases.append(("tamper", row, stem, True, False, "system", "ok", False))
            cases.append(("match", row, stem, False, True, "system", "ok", False))
            cases.append(("cached", row, stem, True, False, "system", "ok", True))
        row0, stem0 = self.rows[0], self.rows[0]["asset"].replace(".tar.gz", "")
        cases += [
            ("shasum-bad", row0, stem0, True, False, "shasum", "ok", True),
            ("shasum-ok", row0, stem0, False, True, "shasum", "ok", False),
            ("no-hash", row0, stem0, True, False, "none", "ok", True),
            ("bad-ver", row0, stem0, False, True, "system", "bad-version", False),
        ]
        for name, row, stem, tamper, rewrite, hashers, mode, plant in cases:
            if hashers == "shasum" and not shutil.which("shasum"):
                if os.name != "nt":
                    self.fail("shasum is not on PATH, so the fallback cannot be shown")
                continue
            with self.subTest(name=name, asset=row["asset"], hashers=hashers):
                work, arch = self._arch(row["asset"], mode)
                try:
                    src = arch
                    if tamper:
                        src = arch.with_name("bad-" + arch.name)
                        src.write_bytes(arch.read_bytes() + b"x")
                    digest = hashlib.sha256(arch.read_bytes()).hexdigest()
                    rc, invoked, hits, left, out, kept = run_case(
                        self.bash, stem, src, hashers=hashers,
                        rewrite=row["digest"] if rewrite else None,
                        fixture=digest, mode=mode, plant=plant,
                    )
                    detail = f"rc={rc} invoked={invoked} hits={hits} left={left}\n{out}"
                    self.assertEqual([p for p in left if p.endswith((".tar.gz", ".zip"))], [], detail)
                    if name in {"match", "shasum-ok"}:
                        self.assertEqual(rc, 0, detail)
                        self.assertTrue(hits, detail)
                        if name == "shasum-ok":
                            self.assertIn("OK", out, detail)
                    elif name == "no-hash":
                        self.assertNotEqual(rc, 0, detail)
                        self.assertFalse(invoked, detail)
                        self.assertIn("no sha256sum or shasum", out, detail)
                        self.assertNotIn("FAILED", out, detail)
                        self.assertTrue(kept, detail)
                    elif name == "bad-ver":
                        self.assertNotEqual(rc, 0, detail)
                        self.assertFalse(any(ln.split()[0] == "sync" for ln in invoked), detail)
                    elif name in {"tamper", "cached", "shasum-bad"}:
                        self.assertNotEqual(rc, 0, detail)
                        self.assertIn("FAILED", out, detail)
                        self.assertFalse(invoked, detail)
                        if name == "tamper":
                            self.assertEqual(hits, [], detail)
                        else:
                            self.assertTrue(kept, detail)
                    else:
                        self.fail(name)
                finally:
                    shutil.rmtree(work, ignore_errors=True)

    def test_wording_and_syntax(self):
        solution = self.text.split("## History", 1)[0]
        self.assertNotIn("a mismatch skips the extract and the shell exits", solution)
        self.assertIn("a mismatch exits before tar, unzip, uv sync, and uv run", solution)
        body, row = self.bash, self.rows[0]
        self.assertEqual(body.splitlines()[0], "set -euo pipefail")
        self.assertIn("trap 'rm -rf \"$D\"' EXIT", body)
        self.assertRegex(body, r"sha256sum\s+-c\s+-\s+\|\|\s+exit\s+1")
        self.assertRegex(body, r"shasum\s+-a\s+256\s+-c\s+-\s+\|\|\s+exit\s+1")
        self.assertRegex(body, r"(?m)^  tar -xzf[^\n]*\|\| exit 1")
        self.assertRegex(body, r"(?m)^  unzip -q[^\n]*\|\| exit 1")
        self.assertLess(body.index("sha256sum"), body.index("uv sync"))
        for row in self.rows:
            stem = row["asset"].replace(".tar.gz", "").replace(".zip", "")
            self.assertIn(f"{stem}) DIG={row['digest']}", body)
        ps = self.ps
        self.assertIn("$ErrorActionPreference = 'Stop'", ps)
        self.assertNotRegex(ps, r"(?i)\bcatch\b")
        digest_throw = ps.index("throw", ps.index("Get-FileHash"))
        self.assertLess(digest_throw, ps.index("Expand-Archive"))
        self.assertLess(ps.index("if ($got -ne $expected)"), ps.index("Expand-Archive"))
        self.assertLess(ps.index("trap {"), ps.index("Expand-Archive"))
        sync, run, ver = ps.index("uv sync"), ps.index("uv run"), ps.index("uv --version")
        self.assertLess(ver, sync)
        self.assertIn("$V", ps[ver:sync])
        self.assertIn("$LASTEXITCODE", ps[sync:run])
        self.assertIn("$LASTEXITCODE", ps[run:])
        exe = shutil.which("pwsh") or shutil.which("powershell")
        if not exe:
            return
        row = next(r for r in self.rows if r["asset"].endswith(".zip"))
        work, arch = self._arch(row["asset"])
        try:
            bad = arch.with_name("bad.zip")
            bad.write_bytes(arch.read_bytes() + b"x")
            digest = hashlib.sha256(arch.read_bytes()).hexdigest()
            shell = [exe]
            rc, invoked, hits, left, out, _kept = run_case(
                ps, row["asset"][:-4], bad, hashers="system", rewrite=row["digest"], fixture=digest,
                mode="ok", plant=False, shell=shell,
            )
            self.assertNotEqual(rc, 0, out)
            self.assertEqual(hits, [], out)
            self.assertEqual([p for p in left if p.endswith((".tar.gz", ".zip"))], [], out)
        finally:
            shutil.rmtree(work, ignore_errors=True)


def _apply(text, name, old, new, n):
    if name == "M18":
        return text
    if name == "M20":
        x = PINS["uv-x86_64-unknown-linux-gnu.tar.gz"]
        a = PINS["uv-aarch64-unknown-linux-gnu.tar.gz"]
        return text.replace(x, "M20SWAP").replace(a, x).replace("M20SWAP", a)
    if text.count(old) < 1:
        raise AssertionError(f"{name} pattern missing")
    return text.replace(old, new) if n < 0 else text.replace(old, new, n)


def mutant_specs():
    tar = 'tar -xzf "$D/$A.tar.gz" -C "$HOME/.local/bin" --strip-components=1 "$A/uv" "$A/uvx" || exit 1'
    unzip = 'unzip -q -o "$D/$A.zip" -d "$HOME/.local/bin" || exit 1'
    return [
        ("M1", "| sha256sum -c - || exit 1", "| sha256sum -c - && true", 1),
        ("M2", "| shasum -a 256 -c - || exit 1", "| shasum -a 256 -c - && true", 1),
        ("M3", '  echo "no sha256sum or shasum" >&2\n  exit 1\n', "  true\n", 1),
        ("M4", 'elif command -v shasum >/dev/null 2>&1; then\n  echo "$DIG  $D/$A.$EXT" | shasum -a 256 -c - || exit 1\n', "", 1),
        ("M5", "\nset -euo pipefail\n", "\nset -eu\n", 1),
        ("M6", "set -euo pipefail\nV=0.13.13\n", "set -euo pipefail\nuv sync --locked --python 3.11 || exit 1\nV=0.13.13\n", 1),
        ("M7", tar, tar.replace(" || exit 1", ""), 1),
        ("M8", unzip, unzip.replace(" || exit 1", ""), 1),
        ("M9", 'test "$uv_ver" = "$V" || exit 1\n', "", 1),
        ("M10", '& uv sync --locked --python 3.11\nif ($LASTEXITCODE -ne 0) { throw "uv sync failed" }\n', "& uv sync --locked --python 3.11\n", 1),
        ("M11", '& uv run --frozen python scripts/test_all.py\nif ($LASTEXITCODE -ne 0) { throw "uv run failed" }\n', "& uv run --frozen python scripts/test_all.py\n", 1),
        ("M12", 'if ($reported -notlike "*$V*") { throw "uv version mismatch" }\n', "", 1),
        ("M13", "| sha256sum -c - || exit 1", "| sha256sum -c -", 1),
        ("M14", "\nset -euo pipefail\n", "\nset +e\n", 1),
        ("M15", f"if [ \"$EXT\" = zip ]; then\n  {unzip}\nelse\n  {tar}\nfi\n", f"if [ \"$EXT\" = zip ]; then\n  {tar}\nelse\n  {unzip}\nfi\n", 1),
        ("M16", "| sha256sum -c - || exit 1", "| sha256sum -c - || true", -1),
        ("M17", '  echo "$DIG  $D/$A.$EXT" | sha256sum -c - || exit 1\n', "  true\n", 1),
        ("M18", "NOT-IN-THE-PLAYBOOK", "STILL-NOT", 1),
        ("M19", "if ($got -ne $expected)", "if ($got -eq $expected)", 1),
        ("M20", "", "", 1),
    ]


class UvDigestMutantTests(unittest.TestCase):
    def test_applicable_mutants_are_killed_and_m18_is_skipped(self):
        original = (ROOT / "buildlog/playbooks/test-all-needs-uv-on-path.md").read_text(encoding="utf-8")
        killed, skipped, survived = [], [], []
        for name, old, new, n in mutant_specs():
            mutated = _apply(original, name, old, new, n)
            if mutated == original:
                skipped.append(name)
                continue
            work = _mkdtemp()
            try:
                path = work / "playbook.md"
                path.write_text(mutated, encoding="utf-8", newline="\n")
                env = os.environ.copy()
                env["UV_DIGEST_PLAYBOOK"] = str(path)
                proc = subprocess.run([sys.executable, "-m", "unittest", "scripts.uv_digest_fail_closed_tests.UvDigestFailClosedTests"],
                                      cwd=ROOT, env=env, capture_output=True, text=True, timeout=180, check=False)
            finally:
                shutil.rmtree(work, ignore_errors=True)
            (killed if proc.returncode else survived).append(name)
        self.assertEqual(skipped, ["M18"], f"skipped={skipped}")
        self.assertFalse(survived, f"survived={survived}")
        self.assertIn("M20", killed)
        self.assertEqual(len(killed), 19, f"killed={killed}")
        print(f"mutants: killed {len(killed)}/19 applicable; skipped M18 (identical); M20 killed")


if __name__ == "__main__":
    unittest.main()
