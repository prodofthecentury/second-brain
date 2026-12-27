"""PR-A1 T01-T12 and M01-M05,M07,M08. Loopback fakes only."""
from __future__ import annotations
import io, json, os, socket, subprocess, sys, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT)]
LABEL = "standalone test proof only — not yet wired into test_all.py / CI"
CAP, LOOP = 2 * 1024 * 1024 + 1, {"127.0.0.1", "::1", "localhost"}

class Fake:
    def __init__(self, tags, show):
        self.tags, self.show, self.followed = tags, show, 0
        outer = self
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): return
            def do_GET(self):
                if self.path.startswith("/followed"):
                    outer.followed += 1; return self._send(200, b'{"capabilities":["tools"]}')
                self._send(200, json.dumps({"models": [{"name": n} for n in outer.tags]}).encode())
            def do_POST(self):
                spec = outer.show.get(json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}").get("name"))
                if spec == "redirect":
                    self.send_response(302); self.send_header("Location", f"http://127.0.0.1:{outer.port}/followed"); self.end_headers(); return
                if spec == "sleep": time.sleep(3); return self._send(200, b'{"capabilities":["tools"]}')
                if isinstance(spec, int): return self._send(spec, b"{}")
                if isinstance(spec, (bytes, bytearray)): return self._send(200, spec)
                self._send(200, json.dumps(spec if spec is not None else {}).encode())
            def _send(self, code, body):
                self.send_response(code); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        class Quiet(ThreadingHTTPServer):
            def handle_error(self, request, client_address): return
        self.httpd = Quiet(("127.0.0.1", 0), H)
        self.port = self.httpd.server_address[1]; self.url = f"http://127.0.0.1:{self.port}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
    def close(self):
        self.httpd.shutdown(); self.httpd.server_close()

class ProbeTests(unittest.TestCase):
    def setUp(self): self.t0, self.srv = time.monotonic(), None
    def tearDown(self):
        if self.srv: self.srv.close()
        self.assertLess(time.monotonic() - self.t0, 5.0)
    def run_probe(self, url):
        from scripts import ollama_tool_probe as probe
        buf, err = io.StringIO(), io.StringIO()
        with patch("sys.stdout", buf), patch("sys.stderr", err):
            code = probe.main(["--base-url", url])
        self.assertNotIn("Traceback", err.getvalue())
        text = buf.getvalue().strip()
        return code, json.loads(text) if text else None
    def reject(self, url):
        recorded, real_gai, real_conn = [], socket.getaddrinfo, socket.socket.connect
        def gai(host, *a, **k):
            if str(host) not in LOOP: recorded.append(host); raise OSError("blocked")
            return real_gai(host, *a, **k)
        def conn(sock, addr):
            host = addr[0] if isinstance(addr, tuple) else addr
            if str(host) not in LOOP: recorded.append(host); raise OSError("blocked")
            return real_conn(sock, addr)
        with patch("socket.getaddrinfo", gai), patch("socket.socket.connect", conn):
            code, _ = self.run_probe(url)
        self.assertEqual((code, recorded), (2, []))
    def test_t01_order_and_states(self):
        self.srv = Fake(["zeta", "alpha", "mid"], {"zeta": {"capabilities": ["completion", "tools"]}, "alpha": {"capabilities": ["completion"]}, "mid": {}})
        code, data = self.run_probe(self.srv.url)
        self.assertEqual((code, [m["name"] for m in data["models"]], [m["tools"] for m in data["models"]]), (0, ["zeta", "alpha", "mid"], [True, False, None]))
    def test_t02_down(self):
        sock = socket.socket(); sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]; sock.close()
        code, data = self.run_probe(f"http://127.0.0.1:{port}")
        self.assertEqual((code, data["reachable"]), (0, False))
    def test_t03_empty_models(self):
        self.srv = Fake([], {}); code, data = self.run_probe(self.srv.url)
        self.assertEqual((code, data["reachable"], data["models"]), (0, True, []))
    def test_t04_public_ip(self): self.reject("http://8.8.8.8:11434")
    def test_t05_public_name(self): self.reject("http://ollama.example:11434")
    def test_t06_https_userinfo_query_path(self):
        for url in ("https://127.0.0.1:11434", "http://u:p@127.0.0.1:11434", "http://127.0.0.1:11434?x=1", "http://127.0.0.1:11434/api"):
            self.reject(url)
    def test_t07_redirect_not_followed(self):
        self.srv = Fake(["m"], {"m": "redirect"}); code, data = self.run_probe(self.srv.url)
        self.assertEqual((code, data["models"][0]["tools"], self.srv.followed), (0, None, 0))
    def test_t08_http_errors(self):
        for status in (404, 500):
            self.srv = Fake(["m"], {"m": status}); code, data = self.run_probe(self.srv.url)
            self.assertEqual((code, data["models"][0]["tools"]), (0, None)); self.srv.close(); self.srv = None
    def test_t09_bad_json_shapes(self):
        for body in (b"not-json", b"[]", b'"x"'):
            self.srv = Fake(["m"], {"m": body}); self.assertIsNone(self.run_probe(self.srv.url)[1]["models"][0]["tools"]); self.srv.close(); self.srv = None
    def test_t10_capabilities_shapes(self):
        for caps, want in (("tools", None), ([1], None), ([], False)):
            self.srv = Fake(["m"], {"m": {"capabilities": caps}})
            self.assertEqual(self.run_probe(self.srv.url)[1]["models"][0]["tools"], want); self.srv.close(); self.srv = None
    def test_t11_show_cap(self):
        prefix, suffix = b'{"capabilities":["tools"],"x":"', b'"}'
        self.srv = Fake(["m"], {"m": prefix + b"a" * (CAP - len(prefix) - len(suffix)) + suffix})
        self.assertIsNone(self.run_probe(self.srv.url)[1]["models"][0]["tools"])
    def test_t12_show_timeout(self):
        self.srv = Fake(["m"], {"m": "sleep"}); t0 = time.monotonic()
        self.assertIsNone(self.run_probe(self.srv.url)[1]["models"][0]["tools"]); self.assertLess(time.monotonic() - t0, 2.5)

MUTANTS = [
    ("M01", "allowed = private_or_loopback_ollama_url(raw)  # M01", "allowed = (raw or '').strip() or None  # M01"),
    ("M02", "    if caps is None: return None  # M02", "    if caps is None: return True  # M02"),
    ("M03", "    if not (200 <= int(code) < 300): return None  # M03", "    if not (200 <= int(code) < 300): return False  # M03"),
    ("M04", "return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())  # M04", "return urllib.request.build_opener(urllib.request.ProxyHandler({}))  # M04"),
    ("M05", "DOWN_EXIT, SHOW_CAP = 0, CAP  # M08 M05", "DOWN_EXIT, SHOW_CAP = 0, 10 ** 9  # M08 M05"),
    ("M07", "    # M07\n", "    models.sort(key=lambda item: item['name'])\n"),
    ("M08", "DOWN_EXIT, SHOW_CAP = 0, CAP  # M08 M05", "DOWN_EXIT, SHOW_CAP = 1, CAP  # M08 M05"),
]

def run_mutants():
    path = ROOT / "scripts" / "ollama_tool_probe.py"; original = path.read_text(encoding="utf-8"); killed = 0
    try:
        for mid, old, new in MUTANTS:
            if original.count(old) != 1: print(f"{mid} SETUP FAIL"); continue
            path.write_text(original.replace(old, new), encoding="utf-8")
            done = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--tests-only"], cwd=str(ROOT), env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), capture_output=True, text=True)
            killed += done.returncode != 0; print(f"{mid} {'KILLED' if done.returncode else 'SURVIVED'} rc={done.returncode}")
    finally:
        path.write_text(original, encoding="utf-8")
    print(f"mutants killed {killed}/{len(MUTANTS)} survivors {len(MUTANTS) - killed}")
    return 0 if killed == len(MUTANTS) else 1

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv); print(LABEL, flush=True)
    expect_tests = int(argv[argv.index("--expect-tests") + 1]) if "--expect-tests" in argv else None
    expect_mutants = int(argv[argv.index("--expect-mutants") + 1]) if "--expect-mutants" in argv else None
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ProbeTests))
    print(f"tests ran {result.testsRun} failures {len(result.failures)} errors {len(result.errors)}")
    if (expect_tests is not None and result.testsRun != expect_tests) or not result.wasSuccessful(): return 1
    if "--tests-only" in argv or expect_mutants is None: return 0
    return 1 if expect_mutants != 7 else run_mutants()

if __name__ == "__main__":
    raise SystemExit(main())
