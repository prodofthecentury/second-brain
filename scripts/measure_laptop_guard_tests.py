# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Guards for tools/measure_laptop.py. No Ollama and no live vault required.

Run from test_all.py. Stdlib unittest only (pytest is not in the pinned env).
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
_SPEC = importlib.util.spec_from_file_location("measure_laptop", ROOT / "tools" / "measure_laptop.py")
ml = importlib.util.module_from_spec(_SPEC)
sys.modules["measure_laptop"] = ml
assert _SPEC.loader is not None
_SPEC.loader.exec_module(ml)


def _platform_live(root: Path) -> Path:
    """Point the platform default vault at ``root`` and return that vault path.

    Linux uses XDG_DATA_HOME. Windows uses LOCALAPPDATA. macOS uses the home
    directory. The path matches tools/measure_laptop.py default_installed_vault_dirs.
    """
    root.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        os.environ["LOCALAPPDATA"] = str(root)
        return root / "SecondBrain" / "brain"
    if sys.platform == "darwin":
        os.environ["HOME"] = str(root)
        return root / "Library" / "Application Support" / "SecondBrain" / "brain"
    os.environ["XDG_DATA_HOME"] = str(root)
    return root / "second-brain" / "brain"


def _vault(tmp: Path, name: str = "copy") -> Path:
    vault = tmp / name
    (vault / "notes").mkdir(parents=True)
    (vault / "2-atoms").mkdir()
    (vault / "notes" / "n.md").write_text("modular sqlite search note\n", encoding="utf-8")
    (vault / "2-atoms" / "a.md").write_text("atom about lexical retrieval\n", encoding="utf-8")
    (vault / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
    return vault


def _allowlist_closure(text: str) -> dict[str, str]:
    hashes: dict[str, str] = {}
    in_block = False
    for line in text.splitlines():
        if line.startswith("  Import-closure sha256"):
            in_block = True
            continue
        if not in_block:
            continue
        if not line.startswith("    "):
            break
        rel, digest = line.strip().split()
        hashes[rel] = digest
    return hashes


def _scripts_imports(tree: ast.AST) -> list[str]:
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "scripts" or alias.name.startswith("scripts."):
                    found.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level and node.module:
                found.append("scripts." + node.module)
            elif node.module == "scripts":
                found.extend("scripts." + alias.name for alias in node.names)
            elif node.module and node.module.startswith("scripts."):
                found.append(node.module)
    return found


def _imports_in_tree(tree: ast.AST, *, functions: set[str] | None) -> list[str]:
    """Module-level scripts imports, plus imports inside named functions when given."""
    found: list[str] = []
    for node in tree.body if isinstance(tree, ast.Module) else []:
        if isinstance(node, ast.If) and "TYPE_CHECKING" in ast.dump(node.test):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            found.extend(_scripts_imports(node))
        elif isinstance(node, ast.If):
            found.extend(_imports_in_tree(ast.Module(body=node.body, type_ignores=[]), functions=functions))
        elif isinstance(node, ast.Try):
            found.extend(_imports_in_tree(ast.Module(body=list(node.body), type_ignores=[]), functions=functions))
            for handler in node.handlers:
                found.extend(_imports_in_tree(ast.Module(body=list(handler.body), type_ignores=[]), functions=functions))
        elif functions and isinstance(node, ast.FunctionDef) and node.name in functions:
            found.extend(_scripts_imports(node))
    return found


def _module_file(root: Path, modname: str) -> str | None:
    parts = modname.split(".")
    target = root.joinpath(*parts)
    for candidate in (target.with_suffix(".py"), target / "__init__.py"):
        if candidate.is_file():
            return candidate.resolve().relative_to(root.resolve()).as_posix()
    return None


def discover_import_closure(root: Path) -> dict[str, str]:
    """Closure of measure_laptop plus the ONNX lazy import it actually executes.

    get_onnx_cross_encoder calls resolve_cross_encoder_dir. That function imports
    scripts.onnx_models when a managed slot or manifest is present. Importing
    onnx_models loads host_adapters, which loads answer_policy and security_fs.
    """
    files: set[str] = set()
    queue: list[tuple[str, bool]] = [("tools/measure_laptop.py", True)]
    while queue:
        rel, all_scopes = queue.pop(0)
        if rel in files:
            continue
        files.add(rel)
        tree = ast.parse((root / rel).read_text(encoding="utf-8"))
        if all_scopes:
            names = _scripts_imports(tree)
        else:
            functions = {"resolve_cross_encoder_dir", "get_onnx_cross_encoder"} if rel == "scripts/cross_encoder.py" else None
            names = _imports_in_tree(tree, functions=functions)
        if rel.startswith("scripts/") and "scripts/__init__.py" not in files:
            queue.append(("scripts/__init__.py", False))
        for modname in names:
            nxt = _module_file(root, modname)
            if nxt and nxt not in files:
                queue.append((nxt, False))
    return {rel: _closure_digest(root / rel) for rel in sorted(files)}


def _closure_digest(path: Path) -> str:
    """sha256 of the file bytes after CRLF->LF. Text .py files only; binaries stay raw."""
    raw = path.read_bytes()
    if path.suffix == ".py":
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


class MeasureLaptopGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._env = {
            "BRAIN_SECURITY_STATE_DIR": os.environ.get("BRAIN_SECURITY_STATE_DIR"),
            "BRAIN_VAULT_DIR": os.environ.get("BRAIN_VAULT_DIR"),
            "XDG_DATA_HOME": os.environ.get("XDG_DATA_HOME"),
            "LOCALAPPDATA": os.environ.get("LOCALAPPDATA"),
            "HOME": os.environ.get("HOME"),
            "PATH": os.environ.get("PATH"),
        }
        sec = self.tmp / "security-state"
        sec.mkdir()
        os.environ["BRAIN_SECURITY_STATE_DIR"] = str(sec)
        os.environ.pop("BRAIN_VAULT_DIR", None)
        os.environ["XDG_DATA_HOME"] = str(self.tmp / "unused-xdg")
        os.environ["LOCALAPPDATA"] = str(self.tmp / "unused-local")
        self.sec = sec
        self._cwd = Path.cwd()
        self._procs: list[tuple] = []
        self._http: list[tuple] = []
        self._real_check_output = subprocess.check_output
        self._real_run = subprocess.run
        self._real_popen = subprocess.Popen
        self._real_call = subprocess.call
        self._real_check_call = subprocess.check_call

    def tearDown(self) -> None:
        os.chdir(self._cwd)
        subprocess.check_output = self._real_check_output
        subprocess.run = self._real_run
        subprocess.Popen = self._real_popen
        subprocess.call = self._real_call
        subprocess.check_call = self._real_check_call
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self._tmp.cleanup()

    def _fake_ollama(self) -> Path:
        bindir = self.tmp / "bin"
        bindir.mkdir(exist_ok=True)
        # Windows shutil.which only sees PATHEXT names (ollama.cmd), not a bare "ollama".
        if os.name == "nt":
            exe = bindir / "ollama.cmd"
            exe.write_text("@echo ok\r\n", encoding="utf-8")
        else:
            exe = bindir / "ollama"
            exe.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
            exe.chmod(0o755)
        os.environ["PATH"] = str(bindir)
        return exe

    def _patch_subprocess(self) -> None:
        def check_output(args, **kwargs):
            tup = tuple(args)
            self._procs.append(tup)
            exe = Path(str(tup[0]))
            self.assertTrue(exe.is_absolute(), tup)
            self.assertEqual(exe.stem, "ollama")
            self.assertNotIn(exe.parent.resolve(), {Path.cwd().resolve(), ROOT.resolve()})
            self.assertIn(tup[1], {"--version", "ps", "list"})
            return "ok\n"

        def boom(*args, **kwargs):
            raise AssertionError(f"disallowed subprocess call: {args!r}")

        subprocess.check_output = check_output
        subprocess.run = boom
        subprocess.Popen = boom
        subprocess.call = boom
        subprocess.check_call = boom

    def _patch_http(self) -> None:
        def http_json(method, path, payload=None, timeout=180.0):
            self._http.append((method, path, payload))
            if path == "/api/tags":
                return {"models": [{"name": "hermes3:3b"}, {"name": "nomic-embed-text:latest"}]}
            if path == "/api/ps":
                return {"models": [
                    {"name": "hermes3:3b", "size": 1, "size_vram": 0, "context_length": 8192, "expires_at": "2099-01-01T00:00:00Z"},
                    {"name": "nomic-embed-text", "size": 1, "size_vram": 0, "context_length": 2048, "expires_at": "2099-01-01T00:00:00Z"},
                ]}
            if path == "/api/generate":
                return {"load_duration": 2_000_000, "eval_count": 4, "eval_duration": 500_000_000}
            if path == "/api/embed":
                return {"embeddings": [[0.0, 0.1]]}
            raise AssertionError(f"unexpected HTTP {method} {path}")

        def http_stream_lines(path, payload, timeout=180.0):
            self._http.append(("STREAM", path, payload))
            yield b'{"response":"x"}\n'

        class _FakeOnnx:
            def score_pairs(self, query, docs):
                return [0.1 for _ in docs]

        ml.http_json = http_json
        ml.http_stream_lines = http_stream_lines
        ml.time.sleep = lambda _s: None
        import scripts.cross_encoder as cross_mod
        cross_mod.get_onnx_cross_encoder = lambda *a, **k: _FakeOnnx()

    def _run(self) -> dict:
        self._fake_ollama()
        self._patch_subprocess()
        self._patch_http()
        out = ml.main(["--vault-copy", str(_vault(self.tmp))])
        try:
            return json.loads(out.read_text(encoding="utf-8"))
        finally:
            out.unlink(missing_ok=True)

    def test_output_path_is_under_measurements(self) -> None:
        import datetime as dt
        out = ml.measurement_output_path(dt.datetime(2026, 12, 2, 22, 15, 1))
        self.assertEqual(out.parent.resolve(), ml.MEASUREMENTS_DIR.resolve())
        self.assertTrue(str(out.name).startswith("laptop-2026-12-02T221501"))
        with self.assertRaises(SystemExit):
            ml.main(["--vault-copy", str(_vault(self.tmp)), "--out", str(self.tmp / "escape.txt")])

    def test_missing_model_refuses_before_generate_or_embed(self) -> None:
        self._fake_ollama()
        self._patch_subprocess()
        calls: list[tuple] = []

        def http_json(method, path, payload=None, timeout=180.0):
            calls.append((method, path))
            if path == "/api/tags":
                return {"models": [{"name": "llama3.2:3b"}]}
            raise AssertionError(f"HTTP after a missing model: {method} {path}")

        ml.http_json = http_json
        with self.assertRaises(RuntimeError):
            ml._check_http_path("/api/pull")
        with self.assertRaises(SystemExit) as ctx:
            ml.main(["--vault-copy", str(_vault(self.tmp))])
        self.assertIn("hermes3:3b", str(ctx.exception))
        self.assertEqual(calls, [("GET", "/api/tags")])

    def test_subprocess_only_allowed_ollama_commands(self) -> None:
        self._run()
        self.assertTrue(self._procs)
        flags = [cmd[1] for cmd in self._procs]
        self.assertIn("--version", flags)
        self.assertIn("ps", flags)
        self.assertIn("list", flags)

    def test_vault_copy_refuses_without_marker(self) -> None:
        vault = _vault(self.tmp)
        (vault / ".sb-vault-copy").unlink()
        with self.assertRaises(SystemExit) as ctx:
            ml.main(["--vault-copy", str(vault)])
        self.assertIn("marker", str(ctx.exception))

    def test_vault_copy_refuses_in_repo_paths(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            ml.main(["--vault-copy", str(ROOT / "buildlog")])
        self.assertIn("in-repo", str(ctx.exception))

    def test_vault_copy_refuses_symlink_to_live_vault(self) -> None:
        live = _vault(self.tmp, "live-vault")
        (self.sec / "vault-path.txt").write_text(str(live.resolve()) + "\n", encoding="utf-8")
        link = self.tmp / "link-to-live"
        link.symlink_to(live, target_is_directory=True)
        ml.http_json = lambda *a, **k: (_ for _ in ()).throw(AssertionError("http"))
        with self.assertRaises(SystemExit) as ctx:
            ml.main(["--vault-copy", str(link)])
        self.assertIn("live vault", str(ctx.exception))

    def test_symlinked_folder_live_vault_refused_both_ways_sibling_allowed(self) -> None:
        """Live vault reached through a symlinked folder.

        The copy path is a symlink to the live vault, and the platform live-vault
        path (XDG_DATA_HOME, LOCALAPPDATA, or HOME) is a symlink while the copy
        is the real directory. Both refuse. A marked sibling copy is allowed.
        """
        real_root = self.tmp / "real-root"
        if os.name == "nt":
            live = real_root / "SecondBrain" / "brain"
        elif sys.platform == "darwin":
            live = real_root / "Library" / "Application Support" / "SecondBrain" / "brain"
        else:
            live = real_root / "second-brain" / "brain"
        live.mkdir(parents=True)
        (live / "notes").mkdir()
        (live / "notes" / "n.md").write_text("note reached through a symlinked folder\n", encoding="utf-8")
        (live / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
        link_root = self.tmp / "link-root"
        copy_link = self.tmp / "copy-link"
        try:
            link_root.symlink_to(real_root, target_is_directory=True)
            copy_link.symlink_to(live, target_is_directory=True)
        except OSError as exc:
            if sys.platform.startswith("linux"):
                raise
            self.skipTest(f"symlink creation not permitted: {exc}")
        env_live = _platform_live(link_root)
        lives = ml.live_vault_candidates(lambda: None)
        self.assertIn(env_live, lives)

        with self.assertRaises(SystemExit) as via_copy:
            ml.resolve_vault_copy(str(copy_link), lives)
        self.assertIn("live vault", str(via_copy.exception))

        with self.assertRaises(SystemExit) as via_env:
            ml.resolve_vault_copy(str(live), lives)
        self.assertIn("live vault", str(via_env.exception))

        sibling = _vault(self.tmp, "sibling-copy")
        allowed = ml.resolve_vault_copy(str(sibling), lives)
        self.assertTrue((allowed / ".sb-vault-copy").is_file())
        self.assertFalse(ml.same_path(allowed, live))
        self.assertFalse(ml.same_path(allowed, env_live))

    def test_refuses_marked_copy_that_is_the_live_vault_without_pointer(self) -> None:
        target = _platform_live(self.tmp / "platform-root")
        vault = _vault(self.tmp, "ignored")
        # The platform default location itself is the marked copy. No vault-path.txt.
        if target.exists():
            shutil.rmtree(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        vault.rename(target)
        with self.assertRaises(SystemExit) as ctx:
            ml.main(["--vault-copy", str(target)])
        self.assertIn("live vault", str(ctx.exception))

    def test_refuses_marked_copy_that_contains_the_live_vault(self) -> None:
        parent = _vault(self.tmp, "parent")
        _platform_live(parent / "platform-root")
        with self.assertRaises(SystemExit) as ctx:
            ml.main(["--vault-copy", str(parent)])
        self.assertIn("contains the live vault", str(ctx.exception))

    def test_refuses_marked_copy_that_is_an_ancestor_of_the_repo(self) -> None:
        ancestor = self.tmp / "ancestor"
        repo = ancestor / "repo"
        repo.mkdir(parents=True)
        (ancestor / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
        (ancestor / "notes").mkdir()
        original = ml.REPO_ROOT
        ml.REPO_ROOT = repo
        try:
            with self.assertRaises(SystemExit) as ctx:
                ml.main(["--vault-copy", str(ancestor)])
        finally:
            ml.REPO_ROOT = original
        self.assertIn("ancestor", str(ctx.exception))

    def test_windows_style_paths_that_differ_only_in_case_are_equal(self) -> None:
        upper = r"C:\Users\Owner\AppData\Local\SecondBrain\brain"
        lower = r"c:\users\owner\appdata\local\secondbrain\brain"
        self.assertTrue(ml.same_path(upper, lower))
        self.assertTrue(ml.path_contains(r"C:\Users\Owner", lower))
        with self.assertRaises(SystemExit) as ctx:
            ml.refuse_vault_relations(Path(lower), [Path(upper)])
        self.assertIn("live vault", str(ctx.exception))

    def test_ollama_absolute_path_outside_cwd(self) -> None:
        exe = self._fake_ollama()
        work = self.tmp / "work"
        work.mkdir()
        os.chdir(work)
        resolved = ml.resolve_ollama_executable()
        self.assertEqual(resolved, str(exe.resolve()))
        self.assertTrue(Path(resolved).is_absolute())

    def test_ollama_refuses_cwd_shadow(self) -> None:
        work = self.tmp / "work"
        work.mkdir()
        shadow = work / "ollama"
        shadow.write_text("#!/bin/sh\necho shadow\n", encoding="utf-8")
        shadow.chmod(0o755)
        os.chdir(work)
        os.environ["PATH"] = "/usr/bin"
        self.assertIsNone(ml.resolve_ollama_executable())
        real_which = shutil.which

        def which_shadow(cmd, path=None):
            if cmd == "ollama":
                return str(shadow)
            return real_which(cmd, path=path)

        shutil_which = shutil.which
        shutil.which = which_shadow
        try:
            self.assertIsNone(ml.resolve_ollama_executable())
        finally:
            shutil.which = shutil_which

    def test_windows_processor_core_buffer_and_name(self) -> None:
        def record(relationship: int, size: int = 16) -> bytes:
            return struct_pack(relationship, size) + b"\x00" * (size - 8)

        blob = record(0) + record(2) + record(0)
        self.assertEqual(ml.count_processor_cores_ex(blob), 2)
        self.assertIsNone(ml.count_processor_cores_ex(b"\x00\x00"))

    def test_raw_arrays_and_onnx_trials(self) -> None:
        report = self._run()
        self.assertGreaterEqual(ml.N_TRIALS, 30)
        self.assertGreaterEqual(ml.N_ONNX_TRIALS, 40)
        idle = report["idle_benchmarks"]
        loaded = report["while_generating_benchmarks"]
        for block in (idle, loaded):
            for key in ("nomic_embed_ms", "bm25_atoms_fts5_ms", "bm25_notes_fts5_ms", "interaction_cross_encoder_ms"):
                self.assertGreaterEqual(len(block[key]["raw_ms"]), 30)
                self.assertIn("max", block[key])
                self.assertIn("p95", block[key])
            self.assertGreaterEqual(len(block["onnx_cross_encoder_12docs_ms"]["raw_ms"]), 40)
        self.assertGreaterEqual(len(report["hermes3_3b"]["warm_load_ms_raw"]), 30)
        self.assertNotIn("keep_alive_remaining_s", json.dumps(report))
        generates = [payload for method, path, payload in self._http if path == "/api/generate" and method == "POST"]
        measured = [payload for payload in generates if payload.get("keep_alive") != 0]
        self.assertTrue(measured)
        self.assertTrue(all(payload.get("keep_alive") and "num_ctx" in payload.get("options", {}) for payload in measured))

    def test_import_closure_matches_allowlist(self) -> None:
        allow = _allowlist_closure((ROOT / "buildlog" / "loop-allowlist.txt").read_text(encoding="utf-8"))
        self.assertIn("measure_laptop_sha256: NOT PINNED YET", (ROOT / "buildlog" / "loop-allowlist.txt").read_text(encoding="utf-8"))
        discovered = discover_import_closure(ROOT)
        self.assertTrue(discovered)
        self.assertTrue(all(rel.endswith(".py") for rel in discovered))
        for rel in (
            "scripts/onnx_models.py",
            "scripts/host_adapters.py",
            "scripts/answer_policy.py",
            "scripts/security_fs.py",
            "tools/measure_laptop.py",
        ):
            self.assertIn(rel, discovered)
            self.assertIn(rel, allow)
        self.assertEqual(discovered, allow)


def struct_pack(relationship: int, size: int) -> bytes:
    import struct
    return struct.pack("<II", relationship, size)


@dataclass(frozen=True)
class _FamilyCase:
    """One generated vault-copy refusal neighbour.

    ``relation`` is a structural class label for the report only. It is never
    matched into engine code and is not a keyword list for refusals.
    """

    relation: str
    must_refuse: bool
    copy: Path
    lives: tuple[Path, ...]
    repo_root: Path | None = None


def _mark(vault: Path) -> Path:
    vault.mkdir(parents=True, exist_ok=True)
    (vault / "notes").mkdir(exist_ok=True)
    (vault / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
    return vault


def generate_vault_copy_refusal_family(base: Path, *, seed: int = 20261209) -> list[_FamilyCase]:
    """Build must-fire and must-not-fire neighbours from path geometry.

    Names come from a seeded RNG so the family is regenerated, not hand-picked
    item strings. Prefix neighbours share a leaf-name prefix without path
    containment (the classic ``vault`` vs ``vault-copy`` neighbour class).
    """
    rng = random.Random(seed)
    cases: list[_FamilyCase] = []
    for _ in range(3):
        token = f"t{rng.randrange(10**6):06d}"
        area = base / f"area-{token}"
        live = _mark(area / f"live-{token}")
        # must-fire: equal / inside / contains
        cases.append(_FamilyCase("equal_live", True, live, (live,)))
        inside = _mark(live / f"nested-{token}")
        cases.append(_FamilyCase("inside_live", True, inside, (live,)))
        container = area / f"container-{token}"
        nested_live = _mark(container / f"live-{token}")
        _mark(container)  # marker on the container that *contains* the live vault
        cases.append(_FamilyCase("contains_live", True, container, (nested_live,)))
        # must-fire: unmarked sibling
        unmarked = area / f"unmarked-{token}"
        unmarked.mkdir(parents=True)
        (unmarked / "notes").mkdir()
        cases.append(_FamilyCase("unmarked", True, unmarked, (live,)))
        # must-fire: in-repo and ancestor-of-repo (mocked REPO_ROOT)
        repo = area / f"repo-{token}"
        (repo / "pkg").mkdir(parents=True)
        in_repo = _mark(repo / "pkg" / f"copy-{token}")
        cases.append(_FamilyCase("in_repo", True, in_repo, (), repo))
        ancestor = area / f"ancestor-{token}"
        nested_repo = ancestor / f"repo-{token}"
        nested_repo.mkdir(parents=True)
        _mark(ancestor)
        cases.append(_FamilyCase("ancestor_of_repo", True, ancestor, (), nested_repo))
        # must-not-fire: marked sibling of live
        sibling = _mark(area / f"sibling-{token}")
        cases.append(_FamilyCase("sibling_marked", False, sibling, (live,)))
        # must-not-fire: leaf-name prefix neighbour (not path containment)
        parent = area / f"prefix-parent-{token}"
        stem = f"vault{token}"
        live_pref = _mark(parent / stem)
        neighbour = _mark(parent / f"{stem}-copy")
        cases.append(_FamilyCase("prefix_neighbour", False, neighbour, (live_pref,)))
        # must-not-fire: unrelated marked temp
        other = _mark(base / f"other-{token}" / "copy")
        cases.append(_FamilyCase("unrelated_marked", False, other, (live,)))
    return cases


@contextlib.contextmanager
def _sympy_blocked():
    """Force-off SymPy mode (PP-09): import raises, then restore."""
    import builtins

    real = builtins.__import__
    saved = {k: sys.modules.pop(k) for k in list(sys.modules) if k == "sympy" or k.startswith("sympy.")}

    def blocked(name, *args, **kwargs):  # noqa: ANN001
        if name == "sympy" or name.startswith("sympy."):
            raise ImportError("sympy blocked for family mode")
        return real(name, *args, **kwargs)

    builtins.__import__ = blocked
    try:
        yield
    finally:
        builtins.__import__ = real
        sys.modules.update(saved)


@contextlib.contextmanager
def _record_sympy_imports():
    """Yield a list that collects every attempted sympy import while active."""
    import builtins

    real = builtins.__import__
    seen: list[str] = []

    def recording(name, *args, **kwargs):  # noqa: ANN001
        if name == "sympy" or name.startswith("sympy."):
            seen.append(name)
        return real(name, *args, **kwargs)

    builtins.__import__ = recording
    try:
        yield seen
    finally:
        builtins.__import__ = real


def _sympy_references(source: str) -> list[str]:
    """Static sympy imports or sympy-named string constants (dynamic imports)."""
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [a.name for a in node.names if a.name.split(".")[0] == "sympy"]
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "sympy":
            found.append(node.module or "")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value == "sympy" or node.value.startswith("sympy."):
                found.append(node.value)
    return found


# Fresh interpreter. The meta_path guard is installed before this file (and therefore
# before tools/measure_laptop.py) is loaded. stdlib only; JSON on stdout.
_FRESH_SUBPROCESS_DRIVER = r"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

class _SympyMetaPath:
    def __init__(self):
        self.found = []

    def find_spec(self, fullname, path, target=None):
        if fullname == "sympy" or fullname.startswith("sympy."):
            self.found.append(fullname)
            raise ModuleNotFoundError(fullname)
        return None

guard = _SympyMetaPath()
sys.meta_path.insert(0, guard)
root = Path(sys.argv[1]).resolve()
test_path = root / "scripts" / "measure_laptop_guard_tests.py"
spec = importlib.util.spec_from_file_location("measure_laptop_guard_tests_fresh", test_path)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = module
error = None
cases_n = 0
try:
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory() as tmp:
        cases = module.generate_vault_copy_refusal_family(Path(tmp) / "natural")
        cases_n = len(cases)
        for case in cases:
            outcome = module._run_family_case(case)
            expected = module._EXPECTED_REFUSAL[case.relation] if case.must_refuse else "allowed"
            if outcome != expected:
                raise AssertionError("%s: %r != %r" % (case.relation, outcome, expected))
except Exception as exc:
    error = "%s: %s" % (type(exc).__name__, exc)
loaded = sorted(name for name in sys.modules if name == "sympy" or name.startswith("sympy."))
sys.stdout.write(json.dumps({
    "found": guard.found,
    "loaded": loaded,
    "cases": cases_n,
    "error": error,
}))
raise SystemExit(0 if error is None and not guard.found and not loaded else 1)
"""


def _fresh_subprocess_natural_family(root: Path) -> subprocess.CompletedProcess[str]:
    """Run the natural-mode family in a new interpreter.

    The child installs the meta_path blocker before importing the guard module.
    """
    return subprocess.run(
        [sys.executable, "-c", _FRESH_SUBPROCESS_DRIVER, str(root)],
        cwd=root,
        capture_output=True,
        text=True,
    )


# Test oracle: the exact refusal each relation must hit through resolve_vault_copy.
_EXPECTED_REFUSAL = {
    "equal_live": "Refusing --vault-copy that is the live vault (R2), including via a symlink",
    "inside_live": "Refusing --vault-copy inside the live vault (R2)",
    "contains_live": "Refusing --vault-copy that contains the live vault (R2)",
    "unmarked": "Refusing --vault-copy without a .sb-vault-copy marker file",
    "in_repo": "Refusing in-repo --vault-copy (R2)",
    "ancestor_of_repo": "Refusing --vault-copy that is an ancestor of the repo (R2)",
}


def _run_family_case(case: _FamilyCase) -> str:
    """Return the refusal message, or 'allowed'. Every case uses resolve_vault_copy."""
    original = ml.REPO_ROOT
    if case.repo_root is not None:
        ml.REPO_ROOT = case.repo_root
    try:
        if case.must_refuse:
            try:
                ml.resolve_vault_copy(str(case.copy), list(case.lives))
            except SystemExit as exc:
                return str(exc.code)
            raise AssertionError(f"must-fire {case.relation} did not raise SystemExit")
        allowed = ml.resolve_vault_copy(str(case.copy), list(case.lives))
        if not (allowed / ".sb-vault-copy").is_file():
            raise AssertionError(f"must-not-fire {case.relation} lost marker")
        return "allowed"
    finally:
        ml.REPO_ROOT = original


class VaultCopyRefusalFamilyTests(unittest.TestCase):
    """Generated smoke/vault-copy refusal family (must-fire + must-not-fire)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _summarise(self, cases: list[_FamilyCase]) -> list[tuple[str, bool, str]]:
        rows: list[tuple[str, bool, str]] = []
        for case in cases:
            outcome = _run_family_case(case)
            expected = _EXPECTED_REFUSAL[case.relation] if case.must_refuse else "allowed"
            self.assertEqual(outcome, expected, f"{case.relation} path={case.copy}")
            rows.append((case.relation, case.must_refuse, outcome))
        return rows

    def test_generated_family_must_fire_and_must_not_fire(self) -> None:
        cases = generate_vault_copy_refusal_family(self.base / "natural")
        self.assertGreaterEqual(len(cases), 24)
        must_fire = {c.relation for c in cases if c.must_refuse}
        must_not = {c.relation for c in cases if not c.must_refuse}
        self.assertEqual(
            must_fire,
            {"equal_live", "inside_live", "contains_live", "unmarked", "in_repo", "ancestor_of_repo"},
        )
        self.assertEqual(must_not, {"sibling_marked", "prefix_neighbour", "unrelated_marked"})
        # Prefix neighbour shares a leaf-name prefix but is not path containment.
        for case in cases:
            if case.relation != "prefix_neighbour":
                continue
            live = case.lives[0]
            self.assertFalse(ml.same_path(case.copy, live))
            self.assertFalse(ml.path_contains(live, case.copy))
            self.assertFalse(ml.path_contains(case.copy, live))
            self.assertTrue(case.copy.name.startswith(live.name))
        before = {k for k in sys.modules if k == "sympy" or k.startswith("sympy.")}
        with _record_sympy_imports() as attempts:
            natural = self._summarise(cases)
        after = {k for k in sys.modules if k == "sympy" or k.startswith("sympy.")}
        self.assertEqual(attempts, [], "guard path attempted a sympy import")
        self.assertEqual(after, before, "guard path loaded sympy modules")
        # Both SymPy modes are required (DE-04); the guard path is SymPy-free
        # (checked above and in test_guard_module_is_sympy_free), so this
        # equality holds by construction rather than by comparison.
        with _sympy_blocked():
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401
            blocked = self._summarise(generate_vault_copy_refusal_family(self.base / "blocked"))
        self.assertEqual(natural, blocked)

    def test_guard_module_is_sympy_free(self) -> None:
        source = (ROOT / "tools" / "measure_laptop.py").read_text(encoding="utf-8")
        self.assertEqual(_sympy_references(source), [])
        self.assertTrue(_sympy_references("def f():\n    import sympy.core\n"))
        self.assertTrue(_sympy_references("from sympy import S\n"))
        self.assertTrue(_sympy_references("import importlib\nimportlib.import_module('sympy')\n"))
        self.assertEqual(_sympy_references("SYMPY = 'SymPy mode'\nimport os\n"), [])

    def test_fresh_subprocess_natural_family_loads_no_sympy(self) -> None:
        """meta_path guard is installed before tools.measure_laptop, then the natural family runs."""
        proc = _fresh_subprocess_natural_family(ROOT)
        self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["found"], [], "a sympy or sympy.* module was found")
        self.assertEqual(payload["loaded"], [], "a sympy or sympy.* module was loaded")
        self.assertIsNone(payload["error"])
        self.assertGreaterEqual(payload["cases"], 24)


if __name__ == "__main__":
    unittest.main()
