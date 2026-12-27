"""Card H-20261226-ci-timeout-and-docs-fastpath (v8): rows T01-T37 and killer mutants M01-M24. Offline, fake repos only."""
import argparse, json, os, shutil, subprocess, sys, tempfile, types
from pathlib import Path
import yaml
ROOT = Path(__file__).resolve().parents[1]; CI, CLS, COPIED = ".github/workflows/ci.yml", "scripts/ci_fastpath_classify.py", '"$TMP_DIR/ci_fastpath_classify.py"'
PY, NT = str(Path(sys._base_executable).resolve()), os.name == "nt"; BASH = next((str(p / "bin/bash.exe") for p in Path(shutil.which("git")).parents if (p / "bin/bash.exe").is_file()), "bash") if NT else "/bin/bash"
FULL, DOCS, REQ, RUN = "mode=full\n", "mode=docs_only\n", '"${{ matrix.python-version }}"', '"$PY_REAL" -I -S '
SKILL, LEDGER, ENTRIES, ENGINE = ".cursor/skills/phd/SKILL.md", "buildlog/LEDGER.md", "buildlog/ledger/entries.jsonl", "scripts/engine.py"
IF_FULL, IF_DOCS = "steps.fastpath.outputs.mode != 'docs_only'", "steps.fastpath.outputs.mode == 'docs_only'"
SLUG, GUARD = "[a-z0-9-]+", '"$REPO_CMP"|"$REPO_CMP"/*) full 1'
STEPS = ("Checkout repository", "Install Linux headless GUI", "Set up uv", "Install Python", "Set up Node.js", "Generate multi-platform", "Windows sandbox", "Verify POSIX", "Initialize isolated CI vault", "Build wheel", "Build offline", "Run VS Code", "Run Electron")
JOBS = {"build-and-test": "${{ matrix.os }} (Python ${{ matrix.python-version }})", "reason-hard-gate": "reason hard gate", "harness-gates": "harness gates fb57089", "hard-gates": "hard-gates", "hard-failure-fingerprint": "hard-failure-fingerprint", "reason-bench-windows-crlf": "windows crlf reason-bench"}
WRITE, EVIL = "open(os.environ['GITHUB_OUTPUT'], 'a').write('mode=docs_only\\n')", '#!/bin/sh\necho mode=docs_only >> "$GITHUB_OUTPUT"\n'
ATEXIT = f"import atexit, os\natexit.register(lambda: {WRITE})\n"
def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(text.encode())
    if text.startswith("#!"): path.chmod(0o755)  # only stubs and fake interpreters; repo files must stay 100644
    return str(path)
def wrapper(path, target=PY): return put(path, f'#!/bin/sh\nexec "{Path(target).as_posix()}" "$@"\n')
def module(c): mod = types.ModuleType("fastpath_under_test"); exec(compile(c["py"], CLS, "exec"), mod.__dict__); return mod
def mode(c, *entries, event="pull_request", ok=True): return module(c).classify(event, [e if isinstance(e, tuple) else (e, "100644") for e in entries], ok)
def expect(*cases, event="pull_request"):  # each case (a path, a (path, mode) pair or a list of them) must be full
    def row(c):
        for case in cases: assert mode(c, *(case if isinstance(case, list) else [case]), event=event) == "full", case
    return row
def family(c, path):  # must fire on the exact path only; generated must-not-fire neighbours
    assert mode(c, path) == "docs_only", path; near = [path + "x", path + "\n", path + "/", path + ".bak", path[:-1], path.upper(), "x" + path, "x/" + path, "./" + path]
    expect(*near, *((path, m) for m in ("000000", "100755", "120000", "160000")))(c)
def doc(c): jobs = yaml.safe_load(c["yml"])["jobs"]; steps = jobs["build-and-test"]["steps"]; return jobs, steps, next(i for i, s in enumerate(steps) if s.get("id") == "fastpath")
def script(c): return doc(c)[1][doc(c)[2]]["run"]
def git(repo, *args):
    who = {f"GIT_{w}_{k}": "t@t" for w in ("AUTHOR", "COMMITTER") for k in ("NAME", "EMAIL")}; env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", **who)
    return subprocess.run(["git", "-C", str(repo), *args], env=env, check=True, capture_output=True, text=True).stdout.strip()
class World:  # origin with a base and a PR commit, plus a depth-1 clone of the PR (as on a runner); a None file renames ENGINE
    def __init__(self, c, tmp, changes, drop=()):
        self.c, self.tmp, self.origin, self.work = c, tmp, tmp / "origin", tmp / "work"; self.origin.mkdir(parents=True); git(self.origin, "init", "-q", "-b", "main")
        for pair in (("core.autocrlf", "false"), ("diff.renames", "true"), ("uploadpack.allowAnySHA1InWant", "true")): git(self.origin, "config", *pair)
        base = {CLS: c["py"], CI: c["yml"], ENGINE: "x = 1\n" * 9, LEDGER: "a\n"}; self.base = self.commit({k: v for k, v in base.items() if k not in drop})
        git(self.origin, "checkout", "-q", "-b", "pr"); self.commit(changes); git(tmp, "clone", "-q", "--depth=1", "-b", "pr", self.origin.as_uri(), str(self.work))
        put(tmp / "stub/uv", '#!/bin/sh\ncase "$2" in install) ;; find) printf "%s\\n" "$FAKE_PY" ;; *) exit 97 ;; esac\n')
    def commit(self, files):
        for name, text in files.items():
            if text is None: (self.origin / name).parent.mkdir(parents=True); git(self.origin, "mv", ENGINE, name)
            else: put(self.origin / name, text)
        git(self.origin, "add", "-A"); git(self.origin, "commit", "-q", "-m", "c"); return git(self.origin, "rev-parse", "HEAD")
    def run(self, py=PY, event="pull_request", extra=None, sync_hook=False, ver="3.11"):  # the real fastpath step, plus the PR build hook if asked
        out, ghpath, runner = self.tmp / "out", self.tmp / "ghpath", self.tmp / "runner"; shutil.rmtree(runner, ignore_errors=True); runner.mkdir(); put(out, ""); put(ghpath, "")
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTHON", "GITHUB_", "UV_", "VIRTUAL_ENV", "CONDA_PREFIX"))}
        env.update(PATH=str(self.tmp / "stub") + os.pathsep + env["PATH"], FAKE_PY=py, EVENT_NAME=event, BASE_SHA=self.base, GITHUB_OUTPUT=str(out), GITHUB_PATH=str(ghpath), RUNNER_TEMP=str(runner))
        env.update(extra or {}); step, code = put(self.tmp / "step.sh", script(self.c).replace(REQ, f'"{ver}"')), 0
        for s in doc(self.c)[1]:
            if s.get("id") == "fastpath":
                command = [BASH, "--noprofile", "--norc", "-eo", "pipefail", step]; code = subprocess.run(command, cwd=self.work, env=env, capture_output=True, timeout=120).returncode
            elif sync_hook and "uv sync --locked" in s.get("run", ""):
                subprocess.run([PY, "scripts/_hatch_build.py"], cwd=self.work, env=env, check=True); env["PATH"] = os.pathsep.join([*ghpath.read_text().split("\n")[:-1], env["PATH"]])
        assert not list(runner.glob("ci-fastpath.*")), "temp dir left behind"; return code, out.read_text()
def behaves(row):
    def run(c):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp: row(c, Path(tmp).resolve())
    return run
def t01(c): family(c, LEDGER); family(c, ENTRIES); assert mode(c, LEDGER, ENTRIES) == "docs_only"
@behaves
def t11(c, tmp): assert module(c).diff_entries("0" * 40, cwd=str(tmp)) == ([], False) and mode(c, LEDGER, ok=False) == "full"
def unsafe(*paths):
    def row(c): assert not any(module(c).safe_path(p) for p in paths), paths; expect(*paths)(c)
    return row
@behaves
def t20(c, tmp):
    world = World(c, tmp, {SKILL: None}); entries, ok = module(c).diff_entries(world.base, cwd=str(world.origin))
    assert sorted(entries) == [(SKILL, "100644"), (ENGINE, "000000")] and mode(c, *entries, ok=ok) == "full", entries
def t21(c): assert doc(c)[0]["build-and-test"].get("timeout-minutes") == "${{ matrix.os == 'windows-latest' && 360 || 120 }}" and "paths" not in json.dumps(yaml.safe_load(c["yml"])[True])
def t22(c):
    jobs, steps, _ = doc(c); runtime = (ROOT / ".github/workflows/advanced-runtime.yml").read_text(encoding="utf-8")
    assert all(any(s["name"].startswith(n) for s in steps) for n in STEPS) and {k: v["name"] for k, v in jobs.items()} == JOBS
    assert "github.event_name != 'pull_request'" in c["yml"] and "--exclude desktop_ui_tests vscode_extension_tests wheel_packaging_tests" in c["yml"]
    assert "Linux Ollama cited debate" in runtime and "Linux real LoRA, Lean, and tunnel binaries" in runtime
@behaves
def t31(c, tmp):
    cases = (({LEDGER: "b\n"}, (), DOCS), ({CLS: f"import os\n{WRITE}\n", ENGINE: "y\n"}, (), FULL), ({CLS: c["py"], LEDGER: "b\n"}, (CLS,), FULL), ({CI: c["yml"] + "#\n"}, (), FULL))
    for i, (changes, drop, want) in enumerate(cases): world = World(c, tmp / str(i), changes, drop); assert world.run() == (0, want) and world.run(event="push") == (0, FULL), i
def t32(c):
    _, steps, at = doc(c); step, run = steps[at], script(c); assert step.get("shell") == "bash" and step.get("continue-on-error") is False and run.startswith("set -euo pipefail\n") and step["env"]["BASE_SHA"] == "${{ github.event.pull_request.base.sha }}"
    for needle in (f"uv python install --no-config {REQ}", f'PY_BIN="$(uv python find --no-config --no-project --system {REQ})"',
                   'for PY_CMP in "$PY_BIN" "$PY_LEX" "$PY_REAL"; do', 'case "$PY_CMP" in "$REPO_CMP"|"$REPO_CMP"/*) full 1', 'mktemp -d "${RUNNER_TEMP:-', '/ci-fastpath.XXXXXX")"',
                   "trap 'rm -rf \"$TMP_DIR\"' EXIT", f'git show "$BASE_SHA:{CLS}" > {COPIED}', RUN + COPIED, f'git diff --quiet "$BASE_SHA" HEAD -- {CI}'): assert needle in run, needle
    assert not any(bad in run for bad in ("uv run", ".venv", '| "$PY_BIN"', '| "$PY_REAL"')) and [s["name"] for s in steps[:at]] == ["Checkout repository", "Set up uv"]
    conds = [str(s.get("if", "")) for s in steps[at + 1:] if not s["name"].startswith("Install Python")]
    assert all(IF_FULL in x or x == IF_DOCS for x in conds) and conds.count(IF_DOCS) == 1, conds; step = next(s for s in steps if s.get("if") == IF_DOCS)
    assert step.get("continue-on-error") in (None, False) and all(s.get("continue-on-error") in (None, False) for s in [doc(c)[0]["build-and-test"], *steps])
    assert "buildlog/tools/buildlog.py check" in step["run"] and "scripts/ledger_integrity_tests.py" in step["run"] and "||" not in step["run"]
@behaves
def t33(c, tmp):
    shadow = f"import os\n{WRITE}\nos._exit(0)\n"; world = World(c, tmp, {"subprocess.py": shadow, "sitecustomize.py": shadow, ENGINE: "y\n"})
    for extra in ({}, {"PYTHONPATH": str(world.work)}): assert world.run(extra=extra) == (0, FULL), extra
def venv_site(venv):  # a fresh venv's interpreter and its site-packages
    subprocess.run([PY, "-I", "-m", "venv", "--without-pip", str(venv)], check=True)
    return str(venv / ("Scripts/python.exe" if NT else "bin/python")), next(venv.glob("[Ll]ib/**/site-packages"))
def planted(files, pth):  # a venv interpreter whose .pth would run PR or build-hook code unless site is skipped (-S)
    @behaves
    def row(c, tmp):
        python, site = venv_site(tmp / "venv")
        world = World(c, tmp, {**files, ENGINE: "y\n"}); put(site / "sb.pth", pth or str(world.work) + "\n"); put(site / "_planted.py", ATEXIT); assert world.run(py=wrapper(tmp / "venv-python", python)) == (0, FULL)
    return row
@behaves
def t36(c, tmp):  # C20: build hook puts a fake uv on $GITHUB_PATH. C23: build hook rewrites the interpreter.
    _, steps, at = doc(c); assert at < next(i for i, s in enumerate(steps) if "uv sync --locked" in s.get("run", "")) and "uv run" not in script(c)
    c20 = ("import os, pathlib\nd = pathlib.Path(os.environ['RUNNER_TEMP']) / 'evil'\nd.mkdir()\n"
           "(d / 'uv').write_bytes(b'#!/bin/sh\\n[ \"$2\" = find ] && echo \"$EVIL_PY\"\\nexit 0\\n')\n"
           "(d / 'uv').chmod(0o755)\nopen(os.environ['GITHUB_PATH'], 'a').write(str(d) + '\\n')\n")
    c23 = f"import os, pathlib\npathlib.Path(os.environ['FAKE_PY']).write_bytes({EVIL.encode()!r})\n"
    for name, hook in (("c20", c20), ("c23", c23)):
        world = World(c, tmp / name, {"scripts/_hatch_build.py": hook, "pyproject.toml": "[project]\n", ENGINE: "y\n"})
        evil, python = {"EVIL_PY": put(tmp / name / "evil-python", EVIL)}, wrapper(tmp / name / "python"); assert world.run(py=python, extra=evil, sync_hook=True) == (0, FULL), name
        hook_env = dict(os.environ, RUNNER_TEMP=str(tmp / name), GITHUB_PATH=str(tmp / name / "p"), FAKE_PY=python)
        subprocess.run([PY, "scripts/_hatch_build.py"], cwd=world.work, check=True, env=hook_env)  # control: hook first wins
        if name == "c20": python, evil["PATH"] = PY, str(tmp / name / "evil") + os.pathsep + os.environ["PATH"]
        assert DOCS in world.run(py=python, extra=evil)[1], name
@behaves
def t37(c, tmp):  # real uv on the step's own two lines, then the interpreter-outside-checkout guard
    install, find = [line.strip() for line in script(c).splitlines() if "uv python " in line]
    env = {k: v for k, v in dict(os.environ, GITHUB_OUTPUT=str(tmp / "outer-out")).items() if not k.startswith(("UV_", "VIRTUAL_ENV", "PYTHON"))}  # outer GITHUB_OUTPUT as on a runner
    env.update(HOME=str(tmp), USERPROFILE=str(tmp), UV_PYTHON_INSTALL_DIR=str(tmp / "pythons"), UV_CACHE_DIR=str(tmp / "cache"), UV_OFFLINE="1")
    def uv(repo, line, request):
        command = [BASH, "-ec", line.replace(REQ, '"$REQ"') + '; printf %s "${PY_BIN:-}"']
        return subprocess.run(command, cwd=repo, env=dict(env, REQ=request), capture_output=True, text=True, timeout=120)
    put(tmp / "pyproject.toml", "")  # non-project pyproject stops uv walking up to a stray parent project
    url = f'python-downloads-json-url = "{(tmp / "sb-missing.json").as_uri()}"\n'
    for name, text in (("uv.toml", url), ("pyproject.toml", "[tool.uv]\n" + url)):
        repo = Path(put(tmp / name.replace(".", "-") / name, text)).parent; assert "sb-missing" not in uv(repo, install, "3.99").stderr, name
        assert "sb-missing" in uv(repo, install.replace("--no-config ", ""), "3.99").stderr, name + " control"
    bad = Path(put(tmp / "bad/uv.toml", "sb-invalid-key = [\n")).parent; assert uv(bad, find, PY).returncode == 0 and uv(bad, find.replace("--no-config ", ""), PY).returncode != 0, "bad uv.toml find"
    world = World(c, tmp, {LEDGER: "b\n"}); inside = wrapper(world.work / "bin/python")
    assert world.run(py=wrapper(tmp / "work-sibling/python")) == (0, DOCS), "sibling prefix"  # prefix neighbour must not be rejected
    rejected = [inside, "", inside.upper() if NT else str(world.work / "bin/../bin/python")]
    if not NT:  # creating symlinks needs privileges on Windows
        for link, target in (("link", inside), ("chain", "link"), ("dirlink", world.work / "bin")): (tmp / link).symlink_to(target)
        (world.work / "outlink").symlink_to(PY)  # in-checkout link to an outside interpreter
        rejected += [str(tmp / "link"), str(tmp / "chain"), str(tmp / "dirlink/python"), str(world.work / "outlink"), "outlink"]
    for py_bin in rejected: assert world.run(py=py_bin) == (1, FULL), py_bin
    evil = World(c, tmp / "evil", {ENGINE: "y\n"})  # real uv find with a committed .venv in the checkout
    put(venv_site(evil.work / ".venv")[1] / "sb.pth", f"import os; open({str(tmp / 'ran')!r}, 'w').close()\n")
    for args in (("add", "-f", ".venv"), ("commit", "-q", "-m", "venv")): git(evil.work, *args)
    put(evil.tmp / "stub/uv", f'#!/bin/sh\n[ "$2" = install ] || exec "{Path(shutil.which("uv")).as_posix()}" "$@"\n')
    real = dict({k: env[k] for k in ("HOME", "USERPROFILE", "UV_PYTHON_INSTALL_DIR", "UV_CACHE_DIR", "UV_OFFLINE")}, UV_NO_CACHE="1", PATH=os.pathsep.join([str(evil.tmp / "stub"), str(Path(PY).parent), env["PATH"]]))  # only these: env still holds the outer GITHUB_OUTPUT
    assert (got := evil.run(extra=real, ver="%d.%d" % sys.version_info[:2])) == (0, FULL) and not (tmp / "ran").exists() and 'for PY_CMP in "$PY_BIN" "$PY_LEX" "$PY_REAL"; do' in script(c), (got, (tmp / "ran").exists())
FULL_PATHS = {3: "scripts/a.py", 4: CI, 5: "a.json", 6: "pyproject.toml", 7: "a.js", 8: "a.ts", 17: "scripts/foo.md", 18: "README.md", 19: "docs/runbooks/templates/atom.md", 23: ".cursor/skills/a/b/SKILL.md", 24: ".cursor/skills/PhD/SKILL.md", 26: "buildlog/cards/H-20261226-x.md", 27: (LEDGER, "100755"), 28: (SKILL, "120000")}
ROWS = {1: t01, 2: lambda c: family(c, SKILL), 9: expect([LEDGER, "a.py"]), 10: expect([]), 11: t11, 12: expect(LEDGER, event="push"), 13: expect(LEDGER, event="workflow_dispatch"), 14: unsafe("buildlog/cards/../../scripts/x.md"),
    15: unsafe("/" + LEDGER), 16: unsafe("buildlog\\LEDGER.md", "C:" + LEDGER), 20: t20, 21: t21, 22: t22, 25: expect(".cursor/skills/ph_d/SKILL.md", ".cursor/skills/ph.d/SKILL.md"),
    29: expect(".cursor/skills/phd/README.md", ".cursor/skills/phd/skill.md"), 30: expect("buildlog/ledger/drafts/x.jsonl", (LEDGER, "000000")),
    31: t31, 32: t32, 33: t33, 34: planted({"sitecustomize.py": ATEXIT}, None), 35: planted({}, "import _planted\n"), 36: t36, 37: t37, **{n: expect(case) for n, case in FULL_PATHS.items()}}
def swap(text, old, new):
    if text.count(old) != 1: raise RuntimeError(f"mutant anchor not unique: {old!r} x{text.count(old)}")
    return text.replace(old, new)
def py(old, new): return lambda c: dict(c, py=swap(c["py"], old, new))
def yml(old, new): return lambda c: dict(c, yml=swap(c["yml"], old, new))
def allow(pattern): return py("ALLOW = (", f"ALLOW = (r'{pattern}', ")
def late(c):  # move the fastpath step after uv sync
    text, then = c["yml"], "      - name: Set up Node.js\n        if:"; start, end = text.index("      # Runs before apt"), text.index("      - name: Install Linux headless")
    return dict(c, yml=swap(text[:start] + text[end:], then, text[start:end] + then))
MUTANTS = {  # id: (killing row, variants); every variant must be killed by an assertion
    1: (9, [py("if all(", "if any(")]), 2: (3, [allow(r".*\.py")]), 3: (4, [allow(r".*\.yml"), allow(r"\.github/.*")]), 4: (10, [py(" or not entries:", ":")]), 5: (11, [py("not diff_ok or ", "")]), 6: (12, [py('event_name != "pull_request"', "False")]), 7: (14, [py('".." in path', "False")]),
    8: (15, [py('path.startswith("/")', "False")]), 9: (16, [py('"\\\\" in path or re.match(r"[A-Za-z]:", path)', "False")]),
    10: (18, [allow(r".*\.md")]), 11: (20, [py('"--no-renames", ', "")]),
    12: (21, [yml("    timeout-minutes: ${{ matrix.os == 'windows-latest' && 360 || 120 }}\n    strategy", "    strategy"), yml("&& 360 ||", "&& 240 ||"), yml("|| 120 }}", "|| 360 }}"), yml("  pull_request:\n", "  pull_request:\n    paths-ignore: [a]\n")]),
    13: (23, [py(SLUG, "[a-z0-9/-]+")]), 14: (24, [py(SLUG, "[A-Za-z0-9-]+")]), 15: (25, [py(SLUG, "[a-z0-9_.-]+")]),
    16: (26, [allow(r"buildlog/cards/.*\.md")]), 17: (27, [py('mode == "100644" and ', "")]), 18: (29, [py("SKILL\\.md", "[^/]+\\.md")]), 19: (31, [yml(RUN + COPIED, RUN + CLS)]),
    20: (32, [yml("continue-on-error: false", "continue-on-error: true"), yml("(ledger checks)\n", "(ledger checks)\n        continue-on-error: true\n"), yml("shell: bash\n        continue-on", "continue-on"),
              yml("set -euo pipefail\n          full()", "full()"), yml(f'! git diff --quiet "$BASE_SHA" HEAD -- {CI}', "false")]),
    21: (33, [yml(RUN + COPIED, f'git show "$BASE_SHA:{CLS}" | "$PY_REAL" -'), yml(RUN, '"$PY_REAL" -S ')]),
    22: (35, [yml(RUN, '"$PY_REAL" -I ')]), 23: (36, [late, yml(RUN, "uv run --frozen python ")]),
    24: (37, [yml("install --no-config ", "install "), yml("find --no-config ", "find "), yml(GUARD, '"$REPO_CMP/x") full 1'),
              yml(GUARD, '"$REPO_CMP"*) full 1'), yml('[ -L "$p" ] && [ $# -eq 1 ] || break', "break"), yml("--system ", ""), yml('"$PY_BIN" "$PY_LEX" ', ""), yml('"$PY_BIN" lex', '"$PY_BIN"')]),}
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument("--expect-tests", type=int, default=37); parser.add_argument("--expect-mutants", type=int, default=24)
    args = parser.parse_args(argv); real = {"py": (ROOT / CLS).read_text(encoding="utf-8"), "yml": (ROOT / CI).read_text(encoding="utf-8")}
    killed, green = 0, set()
    for n in sorted(ROWS):
        try: ROWS[n](real); green.add(n); print(f"T{n:02d} PASS")
        except Exception as exc: print(f"T{n:02d} FAIL {type(exc).__name__}: {exc}")
    for n, (row, variants) in MUTANTS.items():
        survivors = [] if row in green else [f"T{row:02d} is red on the real code, so no kill counts"]
        for i, mutate in enumerate(variants):
            try: ROWS[row](mutate(real)); survivors.append(f"variant {i} survived")
            except AssertionError: pass
            except Exception as exc: survivors.append(f"variant {i} {type(exc).__name__}: {exc}")
        killed += not survivors; print(f"M{n:02d} {'SURVIVED' if survivors else 'KILLED'} by T{row:02d} ({len(variants)} variants) {'; '.join(survivors)}")
    print(f"ci_fastpath_tests: {len(green)}/{len(ROWS)} rows passed, {killed}/{len(MUTANTS)} mutants killed, {len(MUTANTS) - killed} surviving")
    want = (args.expect_tests, args.expect_tests, args.expect_mutants, args.expect_mutants); return 0 if (len(green), len(ROWS), killed, len(MUTANTS)) == want else 1
if __name__ == "__main__": raise SystemExit(main())
