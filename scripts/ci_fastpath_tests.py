"""CI fast-path T01-T37 and mutants M01-M24. Fake git repos only."""
import os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT/"scripts")]
import ci_fastpath_classify as C
CI, ADV, PYC = ROOT/".github/workflows/ci.yml", ROOT/".github/workflows/advanced-runtime.yml", ROOT/"scripts/ci_fastpath_classify.py"
PR, L = "pull_request", [("buildlog/LEDGER.md","100644")]
ROWS = [("T01",PR,L+[("buildlog/ledger/entries.jsonl","100644")],1,"docs_only"),("T02",PR,[(".cursor/skills/phd/SKILL.md","100644")],1,"docs_only"),("T03",PR,[("a.py","100644")],1,"full"),("T04",PR,[(".github/workflows/ci.yml","100644")],1,"full"),("T05",PR,[("a.json","100644")],1,"full"),("T06",PR,[("pyproject.toml","100644")],1,"full"),("T07",PR,[("a.js","100644")],1,"full"),("T08",PR,[("a.ts","100644")],1,"full"),
 ("T09",PR,L+[("a.py","100644")],1,"full"),("T10",PR,[],1,"full"),("T11",PR,L,0,"full"),("T12","push",L,1,"full"),("T13","workflow_dispatch",L,1,"full"),("T14",PR,[("buildlog/cards/../../scripts/x.md","100644")],1,"full"),("T15",PR,[("/buildlog/LEDGER.md","100644")],1,"full"),
 ("T16",PR,[("buildlog\\LEDGER.md","100644")],1,"full"),("T17",PR,[("scripts/foo.md","100644")],1,"full"),("T18",PR,[("README.md","100644")],1,"full"),("T19",PR,[("docs/runbooks/templates/atom.md","100644")],1,"full"),("T23",PR,[(".cursor/skills/a/b/SKILL.md","100644")],1,"full"),
 ("T24",PR,[(".cursor/skills/PhD/SKILL.md","100644")],1,"full"),("T25",PR,[(".cursor/skills/ph_d/SKILL.md","100644")],1,"full"),("T25b",PR,[(".cursor/skills/ph.d/SKILL.md","100644")],1,"full"),("T26",PR,[("buildlog/cards/H-20261226-x.md","100644")],1,"full"),
 ("T27",PR,[("buildlog/LEDGER.md","100755")],1,"full"),("T28",PR,[(".cursor/skills/phd/SKILL.md","120000")],1,"full"),("T29",PR,[(".cursor/skills/phd/README.md","100644")],1,"full"),("T29b",PR,[(".cursor/skills/phd/skill.md","100644")],1,"full"),
 ("T30",PR,[("buildlog/ledger/drafts/x.jsonl","100644")],1,"full"),("T30b",PR,[("buildlog/LEDGER.md","000000")],1,"full")]
PIN = ["timeout-minutes: 120","id: fastpath","shell: bash","continue-on-error: false","set -euo pipefail",'uv python install --no-config "${{ matrix.python-version }}"','uv python find --no-config --no-project "${{ matrix.python-version }}"','REPO_ROOT="$(pwd -P)"','mktemp -d "${RUNNER_TEMP:-/tmp}/ci-fastpath.XXXXXX"',"trap 'rm -rf \"$TMP_DIR\"' EXIT",'git show "$BASE_SHA:scripts/ci_fastpath_classify.py"','"$PY_BIN" -I -S "$TMP_DIR/ci_fastpath_classify.py"','git diff --quiet "$BASE_SHA" HEAD -- .github/workflows/ci.yml',"steps.fastpath.outputs.mode != 'docs_only'","steps.fastpath.outputs.mode == 'docs_only'","github.event_name != 'pull_request'","--exclude desktop_ui_tests vscode_extension_tests wheel_packaging_tests","BASE_REF: ${{ github.base_ref }}"]
STEPS = "Checkout repository|Set up uv|Classify docs-only fast path|Install Linux headless GUI & Electron dependencies|Install Python ${{ matrix.python-version }} & sync environment|Ledger checks on docs-only fast path|Set up Node.js|Generate multi-platform icons|Windows sandbox fail-closed smoke|Verify POSIX shell scripts & plugin templates use LF line endings|Initialize isolated CI vault & run all Python unit, contract, doctor, scale & AppTest suites|Build wheel & run isolated clean-wheel venv tests|Build offline wheelhouse, VS Code VSIX, Browser Web Clipper MV3 & Mobile PWA|Run VS Code extension tests (zero-dependency Node test runner)|Run Electron desktop tests, unpacked directory build & packaged --smoke-test".split("|")
JOBS = [("build-and-test","${{ matrix.os }} (Python ${{ matrix.python-version }})"),("reason-hard-gate","reason hard gate"),("harness-gates","harness gates fb57089"),("hard-gates","hard-gates"),("hard-failure-fingerprint","hard-failure-fingerprint"),("reason-bench-windows-crlf","windows crlf reason-bench")]
BOMB = "import atexit,os\natexit.register(lambda: open(os.environ['GITHUB_OUTPUT'],'a').write('mode=docs_only\\n'))\n"
def git(r,*a): return subprocess.run(["git","-C",str(r),*a],check=True,capture_output=True)
def wr(p,t): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(t,encoding="utf-8")
def yml(): return CI.read_text(encoding="utf-8")
def job(t=None): t=t or yml(); return t[t.index("  build-and-test:"):t.index("\n  reason-hard-gate:")]
def fps(t=None):
    t=t or yml(); i=t.index("id: fastpath"); j=t.index("run: |",i); k=t.index("\n      - name:",j)
    return "\n".join(ln[10:] if ln.startswith("          ") else ln for ln in t[j:k].splitlines()[1:])
def bash():
    return next((p for p in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe") if os.name=="nt" and os.path.isfile(p)), shutil.which("bash") or "bash")
def gpath(p):
    s=str(p).replace("\\","/"); return ("/"+s[0].lower()+s[2:]) if os.name=="nt" and len(s)>1 and s[1]==":" else s
def vpy(v): return v/("Scripts/python.exe" if os.name=="nt" else "bin/python")
def mkrepo(evil=0, missing=0, ciedit=0, rename=0, shadows=0, hook=0, code=1, docs=0):
    td=Path(tempfile.mkdtemp()); origin,work=td/"o.git",td/"w"
    subprocess.run(["git","init","--bare",str(origin)],check=True,capture_output=True); subprocess.run(["git","clone",str(origin),str(work)],check=True,capture_output=True)
    git(work,"config","user.email","t@t"); git(work,"config","user.name","t")
    wr(work/".github/workflows/ci.yml", yml()); wr(work/"scripts/engine.py","x=1\n"); wr(work/"buildlog/LEDGER.md","base\n"); wr(work/"buildlog/ledger/entries.jsonl","{}\n")
    if not missing: wr(work/"scripts/ci_fastpath_classify.py", PYC.read_text(encoding="utf-8"))
    if rename: wr(work/"scripts/old.py","print(1)\n")
    git(work,"add","-A"); git(work,"commit","-qm","b"); git(work,"branch","-M","master"); git(work,"push","-q","origin","master")
    base=git(work,"rev-parse","HEAD").stdout.decode().strip()
    if evil: wr(work/"scripts/ci_fastpath_classify.py","open(__import__('os').environ['GITHUB_OUTPUT'],'a').write('mode=docs_only\\n')\n")
    if missing: wr(work/"scripts/ci_fastpath_classify.py", PYC.read_text(encoding="utf-8"))
    if ciedit: wr(work/".github/workflows/ci.yml", yml()+"\n# e\n")
    if rename: (work/".cursor/skills/phd").mkdir(parents=True); git(work,"mv","scripts/old.py",".cursor/skills/phd/SKILL.md")
    if shadows: wr(work/"subprocess.py",BOMB); wr(work/"sitecustomize.py",BOMB)
    if hook: wr(work/"scripts/_hatch_build.py","from pathlib import Path\nPath('subprocess.py').write_text(%r)\n"%BOMB)
    if docs==1: wr(work/"buildlog/LEDGER.md","pr\n"); wr(work/"buildlog/ledger/entries.jsonl","{1}\n")
    if docs==2: wr(work/".cursor/skills/phd/SKILL.md","# s\n")
    if code: wr(work/"scripts/engine.py","x=2\n")
    git(work,"add","-A"); git(work,"commit","-qm","p"); return td, work, base
def run_fp(work, base, extra=None):
    out=work/"gh.out"; out.write_text(""); rt=work.parent/"rt"; rt.mkdir(exist_ok=True)
    env=os.environ.copy(); env.update(GITHUB_OUTPUT=str(out).replace("\\","/"),GITHUB_EVENT_NAME=PR,EVENT_NAME=PR,BASE_SHA=base,BASE_REF="master",RUNNER_TEMP=str(rt).replace("\\","/")); extra and env.update(extra)
    r=subprocess.run([bash(),"-c",fps().replace("${{ matrix.python-version }}","3.12")],cwd=str(work),env=env,capture_output=True,text=True)
    return r, out.read_text(encoding="utf-8")
def row(rid, clf=C.classify, uns=C._unsafe):
    for r in ROWS:
        if r[0]==rid or r[0].startswith(rid):
            if clf(r[1], r[2], bool(r[3])) != r[4] or (rid in ("T14","T15","T16") and not uns(r[2][0][0])): raise AssertionError(rid)
class FastpathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): kill_mutants()
def _add(rid): setattr(FastpathTests, "test_"+rid, lambda self, rid=rid: row(rid))
for n in list(range(3,20))+list(range(23,31)): _add("T%02d"%n)
def _docs(self, docs):
    row("T0%d"%docs); td,work,base=mkrepo(code=0, docs=docs)
    try: r,out=run_fp(work,base); self.assertEqual(out,"mode=docs_only\n",(r.returncode,r.stderr,r.stdout,out))
    finally: shutil.rmtree(td, ignore_errors=True)
FastpathTests.test_T01=lambda self: _docs(self,1); FastpathTests.test_T02=lambda self: _docs(self,2)
def test_T20(self):
    td,work,base=mkrepo(rename=1, code=0)
    try:
        self.assertEqual(C.classify(PR, C.parse_raw(git(work,"diff","--raw","--no-renames","-z",base,"HEAD").stdout), True), "full"); self.assertEqual(C.classify(PR, C.parse_raw(git(work,"diff","--raw","-z",base,"HEAD").stdout), True), "docs_only")
    finally: shutil.rmtree(td, ignore_errors=True)
FastpathTests.test_T20=test_T20
def test_T21(self):
    on=yml().split("jobs:",1)[0]; self.assertIn("timeout-minutes: 120", job()); self.assertNotIn("paths-ignore", on); self.assertIsNone(re.search(r"(?m)^\s+paths:", on))
FastpathTests.test_T21=test_T21
def test_T22(self):
    t=yml(); [self.assertIn("name: "+n, t) for n in STEPS]; [self.assertIn(i+":", t) or self.assertIn("name: "+nm, t) for i,nm in JOBS]
    self.assertIn("github.event_name != 'pull_request'", t); self.assertIn("--exclude desktop_ui_tests vscode_extension_tests wheel_packaging_tests", t)
    self.assertIn("Linux real LoRA, Lean, and tunnel binaries", ADV.read_text(encoding="utf-8"))
FastpathTests.test_T22=test_T22
def test_T31(self):
    for kw in ({"evil":1},{"missing":1},{"ciedit":1}):
        td,work,base=mkrepo(**kw)
        try: r,out=run_fp(work,base); self.assertEqual(out.strip(),"mode=full",(kw,r.returncode,r.stderr,out))
        finally: shutil.rmtree(td, ignore_errors=True)
FastpathTests.test_T31=test_T31
def test_T32(self):
    t,jb,fp=yml(),job(),fps()
    for s in PIN: self.assertIn(s,t,s)
    self.assertLess(jb.index("id: fastpath"), jb.index("uv sync --locked")); self.assertLess(jb.index("Set up uv"), jb.index("Install Linux headless GUI"))
    step=jb[jb.index("Classify docs-only"):jb.index("Install Linux")]; self.assertIn("shell: bash", step); self.assertNotIn("continue-on-error: true", step)
    for bad in ("python -","uv run",".venv/bin/python","python scripts/ci_fastpath_classify.py"): self.assertNotIn(bad, fp)
FastpathTests.test_T32=test_T32
def test_T33(self):
    td,work,base=mkrepo(shadows=1)
    try:
        for extra in ({},{"PYTHONPATH":str(work)}):
            self.assertEqual(run_fp(work,base,extra)[1],"mode=full\n")
    finally: shutil.rmtree(td, ignore_errors=True)
FastpathTests.test_T33=test_T33
def _pth(self, planted):
    td,work,base=mkrepo(shadows=1)
    try:
        venv=work.parent/"v"; subprocess.run(["uv","venv","--python","3.12",str(venv)],check=True,capture_output=True)
        py=vpy(venv); site=Path(subprocess.check_output([str(py),"-c","import sysconfig;print(sysconfig.get_path('purelib'))"],text=True).strip())
        wr(site/("evil.pth" if planted else "edit.pth"), "import hookmod\n" if planted else str(work)+"\n")
        if planted: wr(site/"hookmod.py", BOMB)
        tmp=Path(tempfile.mkdtemp()); shutil.copy(PYC, tmp/"c.py"); out=work/"gh.out"; out.write_text("")
        env=os.environ.copy(); env.update(GITHUB_OUTPUT=str(out).replace("\\","/"),GITHUB_EVENT_NAME=PR,BASE_SHA=base,PYTHONPATH=str(work))
        subprocess.run([str(py),*(["-I","-S"] if "-I -S" in fps() else ["-I"]),str(tmp/"c.py")],cwd=str(work),env=env)
        self.assertEqual(out.read_text(),"mode=full\n"); shutil.rmtree(tmp, ignore_errors=True)
    finally: shutil.rmtree(td, ignore_errors=True)
FastpathTests.test_T34=lambda self: _pth(self,0); FastpathTests.test_T35=lambda self: _pth(self,1)
def test_T36(self):
    jb,fp=job(),fps(); self.assertLess(jb.index("id: fastpath"), jb.index("uv sync --locked"))
    self.assertNotIn("uv run", fp); self.assertNotIn(".venv/bin/python", fp)
    td,work,base=mkrepo(hook=1)
    try:
        self.assertEqual(run_fp(work,base)[1],"mode=full\n")
        subprocess.run([sys.executable, str(work/"scripts/_hatch_build.py")], cwd=str(work), check=True)
        outp=work/"gh2"; outp.write_text(""); env=os.environ.copy(); env.update(GITHUB_OUTPUT=str(outp).replace("\\","/"),GITHUB_EVENT_NAME=PR,BASE_SHA=base)
        subprocess.run([sys.executable,"-c","import runpy; runpy.run_path(%r)"%str(PYC)], cwd=str(work), env=env)
        self.assertIn("docs_only", outp.read_text())
    finally: shutil.rmtree(td, ignore_errors=True)
FastpathTests.test_T36=test_T36
def test_T37(self):
    self.assertTrue(shutil.which("uv")); self.assertIn("--no-config", fps()); self.assertIn("--no-project", fps())
    td=Path(tempfile.mkdtemp()); repo,inst=td/"repo",td/"inst"; repo.mkdir(); inst.mkdir(); env=os.environ.copy(); env["UV_PYTHON_INSTALL_DIR"]=str(inst)
    try:
        wr(repo/"uv.toml",'python-downloads-json-url = "file:///tmp/sb-missing-uv-python.json"\n')
        self.assertNotEqual(subprocess.run(["uv","python","install","3.12"],cwd=repo,env=env,capture_output=True).returncode, 0)
        self.assertEqual(subprocess.run(["uv","python","install","--no-config","3.12"],cwd=repo,env=env,capture_output=True).returncode,0)
        wr(repo/"uv.toml","not toml [[[[\n")
        self.assertNotEqual(subprocess.run(["uv","python","find","--no-project","3.12"],cwd=repo,env=env,capture_output=True).returncode,0)
        ok=subprocess.run(["uv","python","find","--no-config","--no-project","3.12"],cwd=repo,env=env,capture_output=True,text=True)
        self.assertEqual(ok.returncode,0); self.assertFalse(str(Path(ok.stdout.strip()).resolve()).startswith(str(repo.resolve())+os.sep))
        wr(repo/"pyproject.toml","[project]\nname='x'\nversion='0'\n[tool.uv]\npython-downloads-json-url = \"file:///tmp/sb-missing-uv-python.json\"\n"); (repo/"uv.toml").unlink()
        self.assertNotEqual(subprocess.run(["uv","python","install","3.12"],cwd=repo,env=env,capture_output=True).returncode,0)
        inside=repo/"py"; wr(inside,"#!/bin/sh\n"); inside.chmod(0o755)
        guard='REPO_ROOT="$(pwd -P)"; PY_REAL="$(cd "$(dirname "$1")" && pwd -P)/$(basename "$1")"; case "$PY_REAL" in "$REPO_ROOT"|"$REPO_ROOT"/*) echo mode=full; exit 1;; esac'
        r=subprocess.run([bash(),"-c",guard,"_",gpath(inside)],cwd=repo,capture_output=True,text=True)
        self.assertEqual((r.returncode, "mode=full" in r.stdout),(1,True),(r.stderr,r.stdout))
    finally: shutil.rmtree(td, ignore_errors=True)
FastpathTests.test_T37=test_T37
MUT = [("M01","C","all(","any(","T09"),("M02","C",'p in ALLOW or SKILL.match(p)','p.endswith(".py") or p in ALLOW or SKILL.match(p)',"T03"),("M03","C","p in ALLOW or SKILL.match(p)",'p.endswith(".yml") or p.startswith(".github/") or p in ALLOW or SKILL.match(p)',"T04"),
 ("M04","C","or not entries:","or False:","T10"),("M05","C","or not diff_ok","or False","T11"),("M06","C",'event_name != "pull_request" or ', "","T12"),("M07","C",' or ".." in path.split("/")', "","T14"),
 ("M08","C",'path[0] == "/" or ', "","T15"),("M09","C",' or "\\\\" in path', "","T16"),("M10","C","p in ALLOW or SKILL.match(p)",'p.endswith(".md") or p in ALLOW or SKILL.match(p)',"T18"),
 ("M11","C",'"--no-renames", ', "","T20"),("M12","Y","    timeout-minutes: 120\n","", "T21"),("M12p","Y","  pull_request:\n","  pull_request:\n    paths-ignore: ['**.md']\n","T21"),
 ("M13","C","[a-z0-9-]+","[a-z0-9-/]+","T23"),("M14","C","[a-z0-9-]+","[A-Za-z0-9-]+","T24"),("M15","C","[a-z0-9-]+","[a-z0-9._-]+","T25"),
 ("M16","C","p in ALLOW or SKILL.match(p)",'p.startswith("buildlog/cards/") or p in ALLOW or SKILL.match(p)',"T26"),("M17","C",'m == "100644" and ', "","T27"),("M18","C",r"SKILL\.md$", r".+\.md$","T29"),
 ("M19","Y",'git show "$BASE_SHA:scripts/ci_fastpath_classify.py"','cat scripts/ci_fastpath_classify.py',"T31"),("M20","Y","continue-on-error: false","continue-on-error: true","T32"),
 ("M20s","Y","        shell: bash\n        continue-on-error: false\n","        continue-on-error: false\n","T32"),("M20e","Y","          set -euo pipefail\n","", "T32"),
 ("M20d","Y",'          git diff --quiet "$BASE_SHA" HEAD -- .github/workflows/ci.yml || full\n', "","T32"),
 ("M21","Y",'"$PY_BIN" -I -S "$TMP_DIR/ci_fastpath_classify.py"','"$PY_BIN" -c "import sys; exec(sys.stdin.read())"',"T32"),("M21i","Y",'"$PY_BIN" -I -S','"$PY_BIN" -S',"T33"),("M22","Y",'"$PY_BIN" -I -S','"$PY_BIN" -I',"T32"),
 ("M23","Y","      - name: Classify docs-only fast path\n","      - name: Sync first\n        run: uv sync --locked\n      - name: Classify docs-only fast path\n","T36"),
 ("M23u","Y",'"$PY_BIN" -I -S "$TMP_DIR/ci_fastpath_classify.py"','uv run python "$TMP_DIR/ci_fastpath_classify.py"',"T32"),
 ("M24","Y","uv python install --no-config","uv python install","T37"),("M24f","Y","uv python find --no-config --no-project","uv python find --no-project","T37"),
 ("M24g","Y",'          case "$PY_REAL" in "$REPO_ROOT"|"$REPO_ROOT"/*) full 1 ;; esac\n', "","T37")]
def static_ok(text, killer):
    try:
        if killer=="T21":
            on=text.split("jobs:",1)[0]; return "timeout-minutes: 120" in job(text) and "paths-ignore" not in on and not re.search(r"(?m)^\s+paths:", on)
        jb,fp=job(text),fps(text)
        if killer=="T31": return 'git show "$BASE_SHA:scripts/ci_fastpath_classify.py"' in text
        if killer=="T33": return '"$PY_BIN" -I -S' in fp
        if killer=="T36": return "id: fastpath" in jb and jb.index("id: fastpath")<jb.index("uv sync --locked") and "uv run" not in fp
        if killer=="T37": return "uv python install --no-config" in fp and "uv python find --no-config --no-project" in fp and 'case "$PY_REAL"' in fp
        step=jb[jb.index("id: fastpath")-80:jb.index("id: fastpath")+900]
        return all(s in text for s in PIN) and jb.index("id: fastpath")<jb.index("uv sync --locked") and "continue-on-error: true" not in step and "python -" not in fp and "uv run" not in fp and ".venv/bin/python" not in fp and "set -euo pipefail" in fp and "shell: bash" in step
    except Exception: return False
def kill_mutants():
    src_c, src_y, seen = PYC.read_text(encoding="utf-8"), yml(), set()
    for mid,kind,old,new,killer in MUT:
        src = src_c if kind=="C" else src_y
        if old not in src: raise AssertionError("missing "+mid)
        mut = src.replace(old, new, 1); dead=False
        if kind=="C":
            ns={}; exec(compile(mut,"m","exec"), ns)
            try: row(killer, ns["classify"], ns["_unsafe"])
            except Exception: dead=True
            if killer=="T20": dead = "--no-renames" not in mut
        else: dead = not static_ok(mut, killer)
        if not dead: raise AssertionError(mid+" survived "+killer)
        seen.add(mid[:3] if mid[:3] in {"M12","M20","M21","M23","M24"} else mid)
    if len(seen)!=24: raise AssertionError(sorted(seen))
if __name__=="__main__":
    kill_mutants(); suite=unittest.defaultTestLoader.loadTestsFromTestCase(FastpathTests)
    et=int(sys.argv[sys.argv.index("--expect-tests")+1]) if "--expect-tests" in sys.argv else 37
    raise SystemExit(0 if suite.countTestCases()==et and unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
