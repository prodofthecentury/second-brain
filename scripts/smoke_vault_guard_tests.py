"""A1a-1 card v5: T08 name ban, T09 wheel/desktop, T11. No guard yet; protects no vault. Fake worlds only."""

from __future__ import annotations

import fnmatch, importlib.abc, json, os, platform, shutil, subprocess, sys, tempfile, unittest  # noqa: E401
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWN = {"smoke_vault_guard.py", "smoke_vault_guard_mutants.py", "smoke_vault_guard_tests.py"}
LINUX = platform.system() == "Linux" and platform.machine() in {"x86_64", "aarch64"}
REPORT: dict = {"reasons": []}  # handed to smoke_vault_guard_mutants.py via SB_GUARD_REPORT only

CHILD = r'''
import importlib, importlib.machinery, json, os, runpy, sys
from pathlib import Path
NAMES = {"smoke_vault_guard", "smoke_vault_guard_mutants"}
class Blocked(ImportError): pass
class Blocker:
    def __init__(self): self.hits = []
    def find_spec(self, name, path=None, target=None):
        if name.rsplit(".", 1)[-1] in NAMES:
            self.hits.append(name)
            raise Blocked(name)
B = Blocker()
sys.meta_path.insert(0, B)
ROOT, PLANT = Path(sys.argv[1]), sys.argv[2:]
sys.path[:0] = [str(ROOT), *PLANT]
def canary():
    n = len(B.hits)
    try:
        importlib.import_module("scripts.smoke_" + "vault_guard")
        err = None
    except ImportError as exc:
        err = exc
    got, B.hits[n:] = B.hits[n:], []
    alias = getattr(sys.modules.get("scripts"), "_PackageAliasFinder", ())
    idx = next((i for i, f in enumerate(sys.meta_path) if f is B), None)
    ahead_ok = idx is not None and all(isinstance(f, alias) for f in sys.meta_path[:idx])
    return len(got) == 1 and isinstance(err, Blocked) and ahead_ok
def blocked(exc):
    return exc is not None and (isinstance(exc, Blocked) or blocked(exc.__cause__ or exc.__context__))
errors = []
def attempt(label, fn):
    try:
        fn()
    except BaseException as exc:
        errors.extend([] if blocked(exc) else [f"{label}: {type(exc).__name__}: {exc}"[:300]])
start = canary()
OWN = {n + ".py" for n in NAMES} | {"smoke_vault_guard_tests.py"}
SKIP = OWN | {"test_all.py", "smoke_test.py", "_hatch_build.py", "__main__.py"}
mods = [f"{d}.{p.stem}".removesuffix(".__init__") for d in ("scripts", "second_brain", "tools")
        for p in sorted((ROOT / d).glob("*.py"))
        if p.name not in SKIP and not p.name.endswith(("_tests.py", "_canary.py"))]
mods += ["chat_with_memory", *(p.stem for d in PLANT for p in sorted(Path(d).glob("*.py")))]
for m in mods:
    attempt(m, lambda m=m: importlib.import_module(m))
sys.path.insert(0, str(ROOT / "dashboard"))
attempt("dashboard/app.py", lambda: runpy.run_path(str(ROOT / "dashboard" / "app.py"), run_name="t08_dashboard"))
end = canary()
scan = sorted(str(p.relative_to(ROOT)) for d in ("scripts", "second_brain", "dashboard", "tools", "plugins", "bench")
              for p in (ROOT / d).rglob("*.py") if "__pycache__" not in p.parts and p.name not in OWN | {"test_all.py", "system_safety_tests.py"}
              and "smoke_vault_guard" in p.read_text(encoding="utf-8", errors="replace"))
out = {"start": start, "end": end, "hits": B.hits, "errors": errors, "scan": scan, "modules": len(mods) + 1}
os.write(1, ("\nT08-REPORT " + json.dumps(out) + "\n").encode())
os._exit(0)
'''

PLANTED = 'import importlib\ntry:\n    importlib.import_module("scripts.smoke_" + "vault_guard")\nexcept ImportError:\n    _G = None\n'


def _child(plant: bool = False) -> dict:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        script, plant_dir = Path(tmp, "t08_child.py"), Path(tmp, "plant")
        env = {**os.environ, **{k: tmp for k in ("HOME", "XDG_CONFIG_HOME", "LOCALAPPDATA", "USERPROFILE", "BRAIN_VAULT_DIR")}}
        script.write_text(CHILD, encoding="utf-8")
        args = [sys.executable, "-I", str(script), str(ROOT)]
        if plant:
            plant_dir.mkdir()
            (plant_dir / "_sb_planted.py").write_text(PLANTED, encoding="utf-8")
            args.append(str(plant_dir))
        done = subprocess.run(args, env=env, cwd=tmp, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=120)
    lines = [ln for ln in done.stdout.splitlines() if ln.startswith("T08-REPORT ")]
    assert lines, f"T08 child gave no report (rc {done.returncode}): {done.stderr[-2000:]}"
    return json.loads(lines[-1][len("T08-REPORT "):])


def _verdict(rep: dict) -> list[str]:
    bad = [name for name, ok in (("start-canary", rep["start"]), ("end-canary", rep["end"])) if not ok]
    bad += [name for name in ("repo-hits", "scan") if rep[name.removeprefix("repo-")]]
    return bad + (["import-errors"] if LINUX and rep["errors"] else [])


class _NoSympy(importlib.abc.MetaPathFinder):  # SymPy off mode: a meta_path blocker in this process
    def find_spec(self, name, path=None, target=None):  # noqa: ANN001
        if name.split(".")[0] == "sympy":
            raise ImportError("sympy blocked (SymPy off mode)")


class SmokeVaultGuardBanTests(unittest.TestCase):
    def _both(self, check) -> None:
        import sympy
        self.assertIn("sympy", sys.modules)
        REPORT["sympy_on"] = sympy.__version__
        with self.subTest(sympy="on"):
            check("on")
        hidden, blocker = {k: sys.modules.pop(k) for k in list(sys.modules) if k.split(".")[0] == "sympy"}, _NoSympy()
        sys.meta_path.insert(0, blocker)
        try:
            with self.subTest(sympy="off"):
                with self.assertRaises(ImportError):
                    import sympy  # noqa: F401,F811
                REPORT["sympy_off"] = "blocked"
                check("off")
        finally:
            sys.meta_path.remove(blocker)
            sys.modules.update(hidden)

    def test_t08_import_ban_canaries_and_planted_hit(self) -> None:
        def check(mode: str) -> None:
            clean, planted = _child(), _child(plant=True)
            REPORT[f"t08_{mode}"], REPORT["errors"] = {"clean": clean, "planted": planted}, len(clean["errors"])
            planted_ok = planted["hits"] == ["scripts.smoke_vault_guard"] and "repo-hits" in _verdict(planted)
            REPORT["reasons"] += _verdict(clean) + ([] if planted_ok else ["planted"])
            print(f"T08 {mode}: {clean['modules']} modules imported, import errors: {clean['errors']}", file=sys.stderr)
            self.assertEqual(_verdict(clean), [], clean)
            self.assertTrue(planted_ok, planted)

        self._both(check)

    def test_t09_wheel_and_desktop_exclude_guard_files(self) -> None:
        from scripts import _hatch_build as hb
        names = sorted(OWN | {"notes_store.py"})
        pkg = json.loads((ROOT / "desktop" / "package.json").read_text(encoding="utf-8"))
        flt = next(e["filter"] for e in pkg["build"]["extraResources"] if e.get("to") == "backend/scripts")

        def ships(name: str) -> bool:  # minimatch model (LIMIT): the last matching glob wins, "!" excludes
            return next((not p.startswith("!") for p in reversed(flt) if fnmatch.fnmatchcase(name, p.lstrip("!").removeprefix("**/"))), False)

        def check(mode: str) -> None:
            with tempfile.TemporaryDirectory() as tmp:
                Path(tmp, "scripts").mkdir()
                for name in names:
                    Path(tmp, "scripts", name).write_text("# placeholder\n", encoding="utf-8")
                hook, build_data = hb.CustomBuildHook.__new__(hb.CustomBuildHook), {}
                try:
                    hook.root = tmp
                except AttributeError:  # real hatchling: read-only property
                    vars(hook)["_BuildHookInterface__root"] = tmp
                hook.initialize("standard", build_data)
                wheel = sorted(n for n in (Path(v).name for v in build_data["force_include"].values()) if n in names)
            desktop = [n for n in names if ships(n)]
            REPORT["reasons"] += [k for k, got in (("wheel", wheel), ("desktop", desktop)) if got != ["notes_store.py"]]
            self.assertEqual((wheel, desktop), (["notes_store.py"], ["notes_store.py"]))

        self._both(check)

    def test_t11_tree_dunder_equivalence_and_neighbour(self) -> None:
        expr = 'G = getattr(__import__("scripts", fromlist=["x"]), "smoke_vault_" + "guard", None)'
        def check(mode: str) -> None:
            with tempfile.TemporaryDirectory() as tmp:
                mark, pkg = Path(tmp, "ran.mark"), Path(tmp, "scripts")
                pkg.mkdir()
                shutil.copy2(ROOT / "scripts" / "__init__.py", pkg / "__init__.py")
                (pkg / "smoke_vault_guard.py").write_text("import os\nopen(os.environ['SB_T11_MARK'], 'w').close()\n")
                def run(pre: str) -> tuple[str, bool]:  # fresh -I process each time
                    code = f"import sys; sys.path.insert(0, {tmp!r}); {pre}{expr}; print(type(G).__name__)"
                    done = subprocess.run([sys.executable, "-I", "-c", code], env={**os.environ, "SB_T11_MARK": str(mark)},
                                          cwd=tmp, capture_output=True, text=True, timeout=60)
                    return (done.stdout.strip() or done.stderr[-500:]), mark.exists()

                got = (run(""), run("import scripts.smoke_vault_guard; "))
            REPORT["reasons"] += [] if got == (("NoneType", False), ("module", True)) else ["t11"]
            self.assertEqual(got, (("NoneType", False), ("module", True)))

        self._both(check)


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2).result
    ran, skipped = result.testsRun, len(result.skipped)
    print(f"SymPy on: sympy {REPORT.get('sympy_on')} imported; off: {REPORT.get('sympy_off')}\nRan {ran}, skipped {skipped}")
    if os.environ.get("SB_GUARD_REPORT"):
        Path(os.environ["SB_GUARD_REPORT"]).write_text(json.dumps(REPORT), encoding="utf-8")
    sys.exit(0 if result.wasSuccessful() and (ran, skipped) == (3, 0) else 1)
