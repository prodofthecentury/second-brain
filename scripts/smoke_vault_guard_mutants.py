"""A1a-1 card v5 mutant runner (DE-20): 19 mutants on one throwaway worktree of HEAD; Linux x86_64, `uv run --frozen`.
Clean baseline or exit 2; a kill needs its expected reason and the baseline import-error count. Records nothing."""

from __future__ import annotations

import json, os, platform, subprocess, sys, tempfile  # noqa: E401
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T, HB, PJ = "scripts/smoke_vault_guard_tests.py", "scripts/_hatch_build.py", "desktop/package.json"
PLAIN = "\nimport smoke_vault_guard\n"
SPLIT = '\nimport importlib\nimportlib.import_module("scripts.smoke_vault" "_guard")\n'
CANARY, START, END, HIT, HIT_SCAN = {"start-canary", "end-canary"}, {"start-canary"}, {"end-canary"}, {"repo-hits"}, {"repo-hits", "scan"}
INSTALL = "sys.meta_path.insert(0, B)\n"
MUTANTS = [
    ("D1", CANARY, [(T, 'if name.rsplit(".", 1)[-1] in NAMES:', "if False:")]),
    ("D2", CANARY, [(T, "            self.hits.append(name)\n", "")]),
    ("D3", CANARY, [(T, INSTALL, "pass\n")]),
    ("D4", START, [(T, INSTALL, "pass\n"), (T, "end = canary()", "sys.meta_path.insert(0, B); end = canary()")]),
    ("D5", START, [(T, "start = canary()", "sys.meta_path.remove(B); sys.meta_path.insert(sys.meta_path.index(importlib.machinery.PathFinder) + 1, B); start = canary()")]),
    ("D6", END, [(T, "start = canary()", "start = canary(); sys.meta_path.remove(B)")]),
    ("M01", HIT_SCAN, [("scripts/_m.py", None, PLAIN)]),
    ("M02", HIT, [("scripts/_m.py", None, SPLIT)]),
    ("M03", HIT, [("scripts/_m.py", None, '\nimport importlib\nimportlib.import_module("scripts.smoke_vault_\\x67uard")\n')]),
    ("M04", HIT, [("scripts/_m.py", None, '\n__import__("scripts.smoke_vault_" + "guard", fromlist=["x"])\n')]),
    ("M05", HIT, [("scripts/notes_store.py", "", "\ntry:" + SPLIT.replace("\nimp", "\n    imp") + "except ImportError:\n    _G = None\n")]),
    ("M06", HIT_SCAN, [("second_brain/cli.py", "", PLAIN)]),
    ("M07", HIT_SCAN, [("dashboard/app.py", "", PLAIN)]),
    ("M08", HIT_SCAN, [("tools/measure_laptop.py", "", PLAIN)]),
    ("M09", {"scan"}, [("plugins/_m.py", None, PLAIN)]),
    ("M10", {"wheel"}, [(HB, '        "smoke_vault_" "guard.py",', "#")]),
    ("M11", {"wheel"}, [(HB, '        "smoke_vault_" "guard_mutants.py",\n', "")]),
    ("M12", {"desktop"}, [(PJ, '          "!smoke_vault_guard.py",\n', "")]),
    ("M13", {"desktop"}, [(PJ, '          "!smoke_vault_guard_mutants.py",\n', "")]),
]


def suite(wt: Path, report: Path) -> tuple[int, str, dict]:
    done = subprocess.run([sys.executable, "-m", "scripts.smoke_vault_guard_tests"], cwd=wt, env={**os.environ, "SB_GUARD_REPORT": str(report)},
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    data = json.loads(report.read_text(encoding="utf-8")) if report.exists() else {}
    report.unlink(missing_ok=True)
    return done.returncode, done.stdout, data


def mutate(wt: Path, edits: list) -> dict[Path, str | None]:
    saved: dict[Path, str | None] = {}
    for rel, old, new in edits:
        path = wt / rel
        before = path.read_text(encoding="utf-8") if path.exists() else None
        saved.setdefault(path, before)
        if not old:  # None: new file that must not exist yet; "": append to an existing file
            assert (before is None) == (old is None), rel
            after = (before or "") + new
        else:
            assert before.count(old) == 1, (rel, old)
            after = before.replace(old, new)
        assert after != before, f"mutant changes no file: {rel}"
        path.write_text(after, encoding="utf-8")
    return saved


def main() -> int:
    if (platform.system(), platform.machine()) != ("Linux", "x86_64") or not os.environ.get("UV"):
        print("needs Linux x86_64 under uv run --frozen")
        return 2
    run = killed = 0
    with tempfile.TemporaryDirectory() as tmp:
        wt, report = Path(tmp, "wt"), Path(tmp, "report.json")
        subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "--detach", "-q", str(wt), "HEAD"], check=True)
        try:
            code, out, base = suite(wt, report)
            if code or "Ran 3, skipped 0" not in out or base.get("reasons") or base.get("errors") != 0:
                print(f"baseline unclean: rc={code} reasons={base.get('reasons')} errors={base.get('errors')}")
                return 2
            print(f"baseline clean: (3, 0), 0 repo hits, 0 import errors, canaries OK, sympy {base.get('sympy_on')}")
            for mid, want, edits in MUTANTS:
                saved = mutate(wt, edits)
                try:
                    code, out, data = suite(wt, report)
                finally:
                    for path, text in saved.items():
                        path.unlink() if text is None else path.write_text(text, encoding="utf-8")
                why = set(data.get("reasons", []))
                ok = code != 0 and bool(why & want) and data.get("errors") == base["errors"]
                run, killed = run + 1, killed + ok
                print(f"{mid}: {'KILLED' if ok else 'SURVIVED'} rc={code} reasons={sorted(why)} errors={data.get('errors')}")
        finally:
            subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force", str(wt)], check=False)
    print(f"{run} run, {killed} killed, {run - killed} survived")
    return 0 if (run, killed) == (19, 19) == (len(MUTANTS), len(MUTANTS)) else 1


if __name__ == "__main__":
    sys.exit(main())
