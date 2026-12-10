# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Host stack plan tests. Stdlib unittest only. No vault and no cloud calls.

Laptop latency is NOT MEASURED. Live macOS and Windows probes are not run here.
"""

from __future__ import annotations

import ast
import io
import json
import os
import random
import socket
import subprocess
import sys
import threading
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.host_stack_plan as hsp

PLAN_PATH = ROOT / "scripts" / "host_stack_plan.py"
_PULL_RE = r"^ollama pull [A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"


def _resources(**overrides) -> hsp.HostResources:
    base = dict(
        os_name="Linux",
        architecture="x86_64",
        cpu_threads=8,
        physical_cores=8,
        total_ram_gib=16.0,
        available_ram_gib=10.0,
        gpu_backend="cpu",
        gpu_name="no discrete GPU detected",
        vram_gib=0.0,
        vram_source="none",
        probe_notes=(),
    )
    base.update(overrides)
    return hsp.HostResources(**base)


def _model(name: str, *, size: int = 0, parameter_size: str = "", quant: str = "Q4_K_M") -> dict:
    return {
        "name": name,
        "size": size,
        "details": {"parameter_size": parameter_size, "quantization_level": quant},
    }


@contextmanager
def socket_guard():
    """Record every connect and DNS lookup. Anything but 127.0.0.1 raises."""
    calls: list[str] = []
    orig_connect = socket.socket.connect
    orig_create = socket.create_connection
    orig_gai = socket.getaddrinfo

    def connect(sock, address):
        host = address[0] if isinstance(address, tuple) else address
        calls.append(str(host))
        if str(host) != "127.0.0.1":
            raise OSError(f"blocked non-loopback {host}")
        return orig_connect(sock, address)

    def create_connection(address, *args, **kwargs):
        host = address[0] if isinstance(address, tuple) else address
        calls.append(str(host))
        if str(host) != "127.0.0.1":
            raise OSError(f"blocked non-loopback {host}")
        return orig_create(address, *args, **kwargs)

    def getaddrinfo(host, *args, **kwargs):
        calls.append(str(host))
        if str(host) not in {"127.0.0.1", ""}:
            raise OSError(f"blocked resolve {host}")
        return orig_gai(host, *args, **kwargs)

    socket.socket.connect = connect
    socket.create_connection = create_connection
    socket.getaddrinfo = getaddrinfo
    try:
        yield calls
    finally:
        socket.socket.connect = orig_connect
        socket.create_connection = orig_create
        socket.getaddrinfo = orig_gai


@contextmanager
def proxy_env():
    keys = ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy")
    saved = {key: os.environ.get(key) for key in keys}
    for key in keys:
        os.environ[key] = "http://203.0.113.9:8080"
    try:
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


@contextmanager
def served(handler_cls):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


class _RedirectHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(302)
        self.send_header("Location", "http://example.com/steal")
        self.end_headers()

    def log_message(self, fmt, *args):
        return


class _TagsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/ps":
            body = json.dumps({"models": [{"name": "hermes3:3b"}]}).encode()
        elif self.path == "/api/tags":
            body = json.dumps({"models": [_model("hermes3:3b", parameter_size="3B")]}).encode()
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        return


class FitFamilyTests(unittest.TestCase):
    def test_constants_match_the_card(self):
        self.assertEqual(hsp.MAX_FIT_RATIO, 0.85)
        self.assertEqual(hsp.TARGET_FILL, 0.62)

    def test_generated_fit_family_must_not_fire(self):
        rng = random.Random(20261211)
        for _ in range(48):
            budget = rng.uniform(2.0, 40.0)
            heavy = ("heavy", budget * 0.90, False)
            light = ("light", budget * 0.10, False)
            mid = ("mid", budget * 0.60, False)
            self.assertEqual(hsp.pick_installed([heavy, light], budget), "light")
            picked = hsp.pick_installed([heavy, light, mid], budget)
            self.assertEqual(picked, "mid")
            self.assertNotEqual(picked, "heavy")

    def test_loaded_model_wins_a_tie_and_names_are_stable(self):
        self.assertEqual(hsp.pick_installed([("a", 2.0, False), ("b", 2.0, True)], 4.0), "b")
        self.assertEqual(hsp.pick_installed([("b", 2.0, False), ("a", 2.0, False)], 4.0), "a")

    def test_hermes_70b_neighbour_does_not_fire(self):
        self.assertFalse(hsp.name_matches("hermes3:3b", "hermes3:70b"))
        self.assertTrue(hsp.name_matches("nomic-embed-text", "nomic-embed-text:latest"))
        plan = hsp.plan_host_stack(
            resources=_resources(available_ram_gib=10.0, physical_cores=8),
            probe=False,
            tags_payload={
                "models": [
                    _model("hermes3:3b", parameter_size="3B"),
                    _model("hermes3:70b", size=40 * 1024 ** 3, parameter_size="70B"),
                ]
            },
            ps_payload={"models": []},
        )
        self.assertEqual(plan["chat"]["model_id"], "hermes3:3b")

    def test_byte_size_overrides_a_small_catalog_name(self):
        plan = hsp.plan_host_stack(
            resources=_resources(available_ram_gib=10.0, physical_cores=8),
            probe=False,
            tags_payload={
                "models": [
                    _model("hermes3:3b", size=20 * 1024 ** 3, parameter_size="3B"),
                    _model("llama3.2:3b", parameter_size="3B"),
                ]
            },
            ps_payload={"models": []},
        )
        self.assertEqual(plan["chat"]["model_id"], "llama3.2:3b")

    def test_f16_without_byte_size_is_heavier_than_the_q4_row(self):
        q4 = hsp.resident_gib(0, "Q4_K_M", 2.6)
        f16 = hsp.resident_gib(0, "F16", 2.6)
        self.assertIsNotNone(q4)
        self.assertIsNotNone(f16)
        self.assertGreater(f16, q4)
        plan = hsp.plan_host_stack(
            resources=_resources(available_ram_gib=6.0, physical_cores=8),
            probe=False,
            tags_payload={"models": [_model("hermes3:3b", parameter_size="3B", quant="F16")]},
            ps_payload={"models": []},
        )
        self.assertIsNone(plan["chat"]["model_id"])
        self.assertLessEqual(q4, plan["chat_budget_gib"] * hsp.MAX_FIT_RATIO)
        self.assertGreater(f16, plan["chat_budget_gib"] * hsp.MAX_FIT_RATIO)


class StackChoiceTests(unittest.TestCase):
    def test_prefers_installed_best_fit_and_prints_a_pull_line(self):
        only_small = hsp.plan_host_stack(
            resources=_resources(available_ram_gib=10.0, physical_cores=8),
            probe=False,
            tags_payload={"models": [_model("hermes3:3b", parameter_size="3B")]},
            ps_payload={"models": [{"name": "hermes3:3b"}]},
        )
        self.assertEqual(only_small["chat"]["model_id"], "hermes3:3b")
        self.assertEqual(only_small["chat"]["source"], "installed")
        chat_offers = [offer["owner_command"] for offer in only_small["offers"] if offer["role"] == "chat"]
        self.assertEqual(chat_offers, ["ollama pull qwen2.5:7b"])
        self.assertFalse(only_small["downloads_executed"])
        for offer in only_small["offers"]:
            self.assertFalse(offer["executed"])
            self.assertTrue(offer["weights_only"])

        both = hsp.plan_host_stack(
            resources=_resources(available_ram_gib=10.0, physical_cores=8),
            probe=False,
            tags_payload={
                "models": [
                    _model("hermes3:3b", parameter_size="3B"),
                    _model("qwen2.5:7b", parameter_size="7B"),
                    _model("nomic-embed-text:latest"),
                ]
            },
            ps_payload={"models": []},
        )
        self.assertEqual(both["chat"]["model_id"], "qwen2.5:7b")
        self.assertEqual(both["embedder"]["model_id"], "nomic-embed-text:latest")
        self.assertEqual(both["cross_encoder"]["model_id"], hsp.CROSS_BUILTIN_ID)
        self.assertEqual([offer for offer in both["offers"] if offer["role"] == "chat"], [])

    def test_two_core_cpu_rejects_a_heavy_installed_model(self):
        plan = hsp.plan_host_stack(
            resources=_resources(available_ram_gib=32.0, total_ram_gib=64.0, physical_cores=2, cpu_threads=4),
            probe=False,
            tags_payload={
                "models": [
                    _model("hermes3:3b", parameter_size="3B"),
                    _model("qwen2.5:14b", parameter_size="14B"),
                ]
            },
            ps_payload={"models": []},
        )
        self.assertEqual(plan["chat"]["model_id"], "hermes3:3b")
        offered = {offer["model_id"] for offer in plan["offers"]}
        self.assertNotIn("qwen2.5:14b", offered)
        self.assertNotIn("qwen2.5:7b", offered)

    def test_gpu_vram_rejects_a_model_that_does_not_fit(self):
        plan = hsp.plan_host_stack(
            resources=_resources(
                gpu_backend="cuda",
                gpu_name="Test GPU",
                vram_gib=16.0,
                vram_source="nvidia-smi",
                physical_cores=4,
                available_ram_gib=32.0,
                total_ram_gib=64.0,
            ),
            probe=False,
            tags_payload={
                "models": [
                    _model("qwen2.5:14b", parameter_size="14B"),
                    _model("qwen2.5:32b", parameter_size="32B"),
                ]
            },
            ps_payload={"models": []},
        )
        self.assertEqual(plan["chat"]["model_id"], "qwen2.5:14b")

    def test_no_ollama_and_no_gpu_still_plans(self):
        plan = hsp.plan_host_stack(
            resources=_resources(gpu_backend="cpu", vram_gib=0.0),
            probe=False,
            ollama_reachable=False,
        )
        self.assertIsNone(plan["chat"]["model_id"])
        self.assertEqual(plan["chat"]["source"], "unavailable")
        self.assertEqual(plan["cross_encoder"]["model_id"], "builtin:interaction")
        self.assertEqual(plan["cross_encoder"]["source"], "builtin")
        self.assertFalse(plan["ollama_reachable"])
        self.assertFalse(plan["downloads_executed"])
        self.assertEqual(plan["latency"], "NOT MEASURED")
        blob = json.dumps(plan)
        self.assertNotIn("p95", blob)
        self.assertNotIn("tok/s", blob)
        for offer in plan["offers"]:
            command = offer["owner_command"]
            self.assertNotIn("http", command)
            if offer["role"] != "cross_encoder":
                self.assertRegex(command, _PULL_RE)

    def test_raising_memory_probe_selects_no_chat_model(self):
        def boom():
            raise RuntimeError("disk")

        resources = hsp.detect_resources(
            memory_fn=boom,
            cores_fn=lambda _logical: 8,
            gpu_fn=lambda _total: ("cpu", "none", 0.0, "none"),
        )
        plan = hsp.plan_host_stack(resources=resources, probe=False)
        self.assertIsNone(plan["chat"]["model_id"])
        self.assertIn("memory probe failed", plan["probe_notes"])

    def test_owner_pull_rejects_shell_metacharacters(self):
        self.assertEqual(hsp.owner_pull_command("hermes3:3b"), "ollama pull hermes3:3b")
        self.assertIsNone(hsp.owner_pull_command("hermes3:3b;rm"))
        self.assertIsNone(hsp.owner_pull_command("hermes3:3b && rm"))
        self.assertNotIn("http", hsp.owner_pull_command("qwen2.5:7b"))

    def test_open_questions_are_listed_and_not_answered(self):
        plan = hsp.plan_host_stack(resources=_resources(), probe=False, ollama_reachable=False)
        text = " ".join(plan["open_questions"])
        self.assertIn("reference config or the minimum config", text)
        self.assertIn("per size tier", text)
        self.assertIn("counts as online", text)
        self.assertNotIn("hermes3:3b is the minimum", text)
        self.assertNotIn("hermes3:3b is the reference", text)
        plain = hsp.render_plain(plan)
        self.assertIn("not decided here", plain)
        self.assertIn("NOT MEASURED", plain)


class MemoryParserTests(unittest.TestCase):
    def test_windows_linux_and_macos_parsers_return_a_positive_pair(self):
        linux = hsp.parse_meminfo("MemTotal: 16384000 kB\nMemAvailable: 8192000 kB\n")
        self.assertIsNotNone(linux)
        self.assertGreater(linux[0], 0)
        self.assertGreater(linux[1], 0)
        vm = (
            "Mach Virtual Memory Statistics: (page size of 4096 bytes)\n"
            "Pages free: 100000.\n"
            "Pages inactive: 50000.\n"
            "Pages speculative: 10000.\n"
            "Pages purgeable: 5000.\n"
        )
        total = 16 * 1024 ** 3
        avail = hsp.parse_vm_stat_avail_bytes(vm, total)
        self.assertIsNotNone(avail)
        macos = hsp.memory_gib_from_bytes(total, avail)
        self.assertGreater(macos[0], 0)
        self.assertGreater(macos[1], 0)
        self.assertEqual(hsp.memory_gib_from_bytes(16 * 1024 ** 3, 8 * 1024 ** 3), (16.0, 8.0))
        source = PLAN_PATH.read_text(encoding="utf-8")
        self.assertIn("GlobalMemoryStatusEx", source)
        self.assertIn("/proc/meminfo", source)
        self.assertIn("hw.memsize", source)

    def test_cpuinfo_and_nvidia_parsers(self):
        cpuinfo = (
            "processor : 0\nphysical id : 0\ncore id : 0\n\n"
            "processor : 1\nphysical id : 0\ncore id : 1\n\n"
        )
        self.assertEqual(hsp.parse_cpuinfo_cores(cpuinfo), 2)
        self.assertEqual(hsp.physical_from_logical(8), 4)
        self.assertEqual(hsp.parse_nvidia_csv("NVIDIA GeForce RTX 3060, 12288\n"), ("NVIDIA GeForce RTX 3060", 12.0))
        if os.path.isfile("/proc/meminfo"):
            with open("/proc/meminfo", encoding="utf-8") as handle:
                live = hsp.parse_meminfo(handle.read())
            self.assertIsNotNone(live)
            self.assertGreater(live[0], 0)


class NetworkAndVaultTests(unittest.TestCase):
    def test_non_loopback_host_opens_no_socket(self):
        blocked = (
            "http://example.com:11434",
            "http://8.8.8.8:11434",
            "http://localhost:11434",
            "https://127.0.0.1:11434",
            "http://127.0.0.1:11434/extra",
            "http://[::1]:11434",
        )
        with socket_guard() as calls:
            for host in blocked:
                plan = hsp.plan_host_stack(probe=True, ollama_host=host, timeout=0.2)
                self.assertIsNotNone(plan["safety_error"])
                self.assertIsNone(plan["chat"]["model_id"])
                self.assertEqual(plan["endpoints"], [])
                self.assertEqual(plan["offers"], [])
            self.assertEqual(calls, [])

    def test_loopback_proxy_and_redirect_stay_on_127_0_0_1(self):
        with socket_guard() as calls:
            down = hsp.plan_host_stack(probe=True, ollama_host="http://127.0.0.1:1", timeout=0.2)
            self.assertIsNone(down["safety_error"])
            self.assertTrue(calls)
            self.assertTrue(all(host == "127.0.0.1" for host in calls))
            before_proxy = len(calls)
            with proxy_env():
                proxied = hsp.plan_host_stack(probe=True, ollama_host="http://127.0.0.1:1", timeout=0.2)
            self.assertIsNone(proxied["safety_error"])
            self.assertTrue(all(host == "127.0.0.1" for host in calls[before_proxy:]))
            self.assertNotIn("203.0.113.9", calls)
            with served(_RedirectHandler) as server:
                port = server.server_address[1]
                redirected = hsp.plan_host_stack(
                    probe=True,
                    ollama_host=f"http://127.0.0.1:{port}",
                    timeout=1.0,
                )
            self.assertIsNotNone(redirected["safety_error"])
            self.assertNotIn("example.com", calls)
            self.assertTrue(all(host == "127.0.0.1" for host in calls))
            self.assertIsNone(redirected["chat"]["model_id"])

    def test_successful_loopback_uses_only_tags_and_ps(self):
        with served(_TagsHandler) as server:
            port = server.server_address[1]
            with socket_guard() as calls:
                plan = hsp.plan_host_stack(
                    resources=_resources(),
                    probe=True,
                    ollama_host=f"http://127.0.0.1:{port}",
                    timeout=1.0,
                )
        self.assertEqual(plan["endpoints"], ["/api/tags", "/api/ps"])
        self.assertIn("hermes3:3b", plan["inventory"])
        self.assertTrue(calls)
        self.assertTrue(all(host == "127.0.0.1" for host in calls))
        self.assertIsNone(plan["safety_error"])

    def test_pull_flag_prints_instruction_and_opens_no_foreign_socket(self):
        with socket_guard() as calls:
            with patch.dict(os.environ, {"OLLAMA_HOST": "http://127.0.0.1:1"}):
                err = io.StringIO()
                with redirect_stderr(err), redirect_stdout(io.StringIO()):
                    rc_pull = hsp.main(["--pull"])
                with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                    rc_download = hsp.main(["--download"])
                out = io.StringIO()
                with redirect_stdout(out), redirect_stderr(io.StringIO()):
                    rc_ok = hsp.main(["--json"])
        self.assertEqual(rc_pull, 2)
        self.assertEqual(rc_download, 2)
        self.assertEqual(rc_ok, 0)
        self.assertIn("does not download", err.getvalue())
        payload = json.loads(out.getvalue())
        self.assertFalse(payload["downloads_executed"])
        self.assertEqual(payload["latency"], "NOT MEASURED")
        self.assertNotIn("p95", out.getvalue())
        self.assertTrue(all(host == "127.0.0.1" for host in calls))

    def test_source_has_no_cloud_hosts_or_vault_imports(self):
        source = PLAN_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        modules: list[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                modules.append(node.module or "")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                low = node.value.lower()
                for banned in ("https://", "huggingface.co", "ollama.com", "openai.com", "anthropic.com"):
                    self.assertNotIn(banned, low, node.value)
        joined = " ".join(modules)
        for banned in ("scripts.config", "hardware_profile", "sympy", "requests", "httpx"):
            self.assertNotIn(banned, joined)
        self.assertNotIn("/api/chat", source)
        self.assertNotIn("/api/generate", source)
        self.assertNotIn("/api/pull", source)
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import scripts.host_stack_plan, sys; "
                "assert 'scripts.config' not in sys.modules; "
                "assert 'scripts.hardware_profile' not in sys.modules",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_plan_does_not_open_a_vault_path_or_write(self):
        real_open = open

        def guarded(file, mode="r", *args, **kwargs):
            path = os.fspath(file).replace("\\", "/")
            low = path.lower()
            if any(token in low for token in ("vault-path", "0-raw", "2-atoms", "/notes")):
                raise AssertionError(path)
            if any(flag in mode for flag in ("w", "a", "+")):
                raise AssertionError(mode + " " + path)
            return real_open(file, mode, *args, **kwargs)

        with patch("builtins.open", guarded):
            hsp.detect_resources()
            plan = hsp.plan_host_stack(resources=_resources(), probe=False, ollama_reachable=False)
        self.assertEqual(plan["latency"], "NOT MEASURED")

    def test_subprocess_commands_are_local_probes_only(self):
        seen: list[str] = []
        orig = subprocess.run

        def spy(args, *args_, **kwargs):
            if isinstance(args, (list, tuple)) and args:
                name = Path(str(args[0])).name
                seen.append(name)
                joined = " ".join(str(part) for part in args)
                self.assertNotIn("pull", joined)
                self.assertNotEqual(name, "ollama")
                self.assertIn(name, {"nvidia-smi", "sysctl", "vm_stat"})
            return orig(args, *args_, **kwargs)

        with patch("scripts.host_stack_plan.subprocess.run", spy):
            hsp.detect_resources()
            hsp.plan_host_stack(probe=True, ollama_host="http://127.0.0.1:1", timeout=0.2)
        for name in seen:
            self.assertIn(name, {"nvidia-smi", "sysctl", "vm_stat"})


if __name__ == "__main__":
    unittest.main()
