# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Pick a local chat model, embedder and cross-encoder for this PC.

Detection uses RAM, CPU and GPU on the machine. Inventory is loopback Ollama
at 127.0.0.1 only (/api/tags and /api/ps). Already-installed models are preferred.
Optional weight installs are printed for the owner to run. This program does not
download them, does not call a cloud API, and does not read or write a vault.

Latency is NOT MEASURED. hermes3:3b is one catalog row, not a settled minimum.
"""

from __future__ import annotations

if __name__ == "__main__" and not __package__:
    import runpy
    import sys
    from pathlib import Path

    _repo = Path(__file__).resolve().parents[1]
    _here = Path(__file__).resolve().parent
    if Path(sys.path[0]).resolve() == _here:
        sys.path[0] = str(_repo)
    elif str(_repo) not in sys.path:
        sys.path.insert(0, str(_repo))
    runpy.run_module("scripts.host_stack_plan", run_name="__main__")
    raise SystemExit(0)

import argparse
import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlsplit

OS_RESERVE_GIB = 2.0
UNKNOWN_RAM_FRACTION = 0.50
MAX_FIT_RATIO = 0.85
TARGET_FILL = 0.62
WEIGHT_TO_RESIDENT = 1.25
CPU_CAP_LE2_GIB = 4.0
CPU_CAP_LE4_GIB = 8.0
METAL_VRAM_FRACTION = 0.75
DISCRETE_GPU_BACKENDS = frozenset({"cuda", "rocm", "directml", "xpu"})

# Table residents are Q4-class weights plus a fixed overhead. They are not measurements.
CHAT_CATALOG: tuple[tuple[str, float], ...] = (
    ("qwen2.5:0.5b", 0.6),
    ("qwen2.5:1.5b", 1.3),
    ("llama3.2:3b", 2.4),
    ("qwen2.5:3b", 2.5),
    ("hermes3:3b", 2.6),
    ("qwen2.5:7b", 4.8),
    ("llama3.1:8b", 5.2),
    ("qwen2.5:14b", 9.5),
    ("qwen2.5:32b", 20.0),
)
EMBED_CATALOG: tuple[tuple[str, float], ...] = (
    ("nomic-embed-text", 0.4),
    ("mxbai-embed-large", 0.7),
)
CROSS_BUILTIN_ID = "builtin:interaction"
CROSS_BUILTIN_GIB = 0.02
CROSS_ONNX_ID = "Xenova/ms-marco-MiniLM-L-6-v2@int8"
CROSS_ONNX_GIB = 0.15
CROSS_ONNX_INSTRUCTION = (
    "Optional owner step, weights only, not run by this program: "
    "install the local ONNX cross-encoder Xenova/ms-marco-MiniLM-L-6-v2@int8 yourself."
)
OPEN_QUESTIONS: tuple[str, ...] = (
    "Is hermes3:3b the reference config or the minimum config? Not decided here.",
    "How do gates set at laptop latency apply per size tier? Not decided here.",
    "Whether an owner-initiated weight download counts as online is not decided here.",
)
_SAFE_MODEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_PARAM_RE = re.compile(r"^\d+(?:\.\d+)?B$", re.IGNORECASE)
_VM_PAGE_RE = re.compile(r"page size of (\d+) bytes", re.IGNORECASE)


class HostStackSafetyError(Exception):
    """A safety check failed. Callers must not continue the network step."""


@dataclass(frozen=True)
class HostResources:
    os_name: str
    architecture: str
    cpu_threads: int
    physical_cores: int
    total_ram_gib: float
    available_ram_gib: float
    gpu_backend: str
    gpu_name: str
    vram_gib: float
    vram_source: str
    probe_notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class InstalledModel:
    name: str
    size_bytes: int
    parameter_size: str
    quant: str


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url, code, "redirect refused", headers, fp
        )


def loopback_base_url(raw: str | None = None) -> str | None:
    """Return http://127.0.0.1:<port> or None. Blank means the default port."""
    if raw is None:
        raw = os.environ.get("OLLAMA_HOST")
    text = (raw or "").strip().rstrip("/")
    if not text:
        text = "http://127.0.0.1:11434"
    if "://" not in text:
        text = "http://" + text
    if not text.lower().startswith("http://"):
        return None
    try:
        parsed = urlsplit(text)
        port = parsed.port or 11434
    except ValueError:
        return None
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
        or port < 1
        or port > 65535
    ):
        return None
    return f"http://127.0.0.1:{port}"


def fetch_loopback_json(url: str, *, timeout: float = 2.0, max_bytes: int = 65536) -> dict:
    """GET one loopback JSON object. Refuses any host other than 127.0.0.1."""
    parsed = urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("/api/tags", "/api/ps")
    ):
        raise HostStackSafetyError("refusing a non-loopback Ollama URL")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    try:
        with opener.open(url, timeout=timeout) as resp:
            raw = resp.read(max_bytes + 1)
    except HostStackSafetyError:
        raise
    except urllib.error.HTTPError as exc:
        exc.close()
        if 300 <= int(exc.code) < 400:
            raise HostStackSafetyError("redirect off loopback is refused") from exc
        raise
    if len(raw) > max_bytes:
        raise HostStackSafetyError("loopback response is too large")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("loopback JSON was not an object") from exc
    if not isinstance(payload, dict):
        raise ValueError("loopback JSON was not an object")
    return payload


def memory_gib_from_bytes(total_bytes: int, avail_bytes: int) -> tuple[float, float]:
    return (
        round(max(0, int(total_bytes)) / (1024 ** 3), 2),
        round(max(0, int(avail_bytes)) / (1024 ** 3), 2),
    )


def parse_meminfo(text: str) -> tuple[float, float] | None:
    mem: dict[str, int] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, rest = line.split(":", 1)
        parts = rest.split()
        if parts and parts[0].isdigit():
            mem[key.strip()] = int(parts[0]) * 1024
    if "MemTotal" not in mem:
        return None
    total = mem["MemTotal"]
    avail = mem.get("MemAvailable", mem.get("MemFree", 0))
    return memory_gib_from_bytes(total, avail)


def parse_vm_stat_avail_bytes(text: str, total_bytes: int) -> int | None:
    if not text or total_bytes <= 0:
        return None
    match = _VM_PAGE_RE.search(text)
    page = int(match.group(1)) if match else 4096
    counts: dict[str, int] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, raw = line.split(":", 1)
        digits = re.sub(r"[^0-9]", "", raw)
        if digits:
            counts[key.strip().lower()] = int(digits)
    pages = (
        counts.get("pages free", 0)
        + counts.get("pages inactive", 0)
        + counts.get("pages speculative", 0)
        + counts.get("pages purgeable", 0)
    )
    if pages <= 0:
        return None
    return min(total_bytes, pages * page)


def parse_cpuinfo_cores(text: str) -> int | None:
    pairs: set[tuple[str, str]] = set()
    phys, core = "0", ""
    for line in text.splitlines():
        low = line.strip()
        if not low:
            if core:
                pairs.add((phys, core))
            phys, core = "0", ""
            continue
        if low.startswith("physical id"):
            phys = low.split(":", 1)[-1].strip()
        elif low.startswith("core id"):
            core = low.split(":", 1)[-1].strip()
    if core:
        pairs.add((phys, core))
    return len(pairs) or None


def physical_from_logical(logical: int) -> int:
    logical = max(1, int(logical or 1))
    return max(1, logical // 2) if logical >= 4 else logical


def parse_nvidia_csv(text: str) -> tuple[str, float] | None:
    line = ""
    for raw in text.splitlines():
        if raw.strip():
            line = raw.strip()
            break
    if "," not in line:
        return None
    name, mem = [part.strip() for part in line.split(",", 1)]
    if not name or not mem.replace(".", "", 1).isdigit():
        return None
    return name, round(float(mem) / 1024.0, 2)


def _windows_memory() -> tuple[float, float] | None:
    if os.name != "nt":
        return None

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    stat = MEMORYSTATUSEX()
    stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
        return None
    return memory_gib_from_bytes(int(stat.ullTotalPhys), int(stat.ullAvailPhys))


def _darwin_memory() -> tuple[float, float] | None:
    proc = subprocess.run(
        ["sysctl", "-n", "hw.memsize"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout.strip().isdigit():
        return None
    total = int(proc.stdout.strip())
    vm = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=2, check=False)
    avail = parse_vm_stat_avail_bytes(vm.stdout, total) if vm.returncode == 0 else None
    if avail is None:
        avail = total // 2
    return memory_gib_from_bytes(total, avail)


def probe_memory() -> tuple[float, float] | None:
    if os.name == "nt":
        return _windows_memory()
    if os.path.isfile("/proc/meminfo"):
        with open("/proc/meminfo", encoding="utf-8") as handle:
            return parse_meminfo(handle.read())
    if sys.platform == "darwin":
        return _darwin_memory()
    return None


def probe_physical_cores(logical: int) -> int:
    logical = max(1, int(logical or 1))
    try:
        if sys.platform.startswith("linux") and os.path.isfile("/proc/cpuinfo"):
            with open("/proc/cpuinfo", encoding="utf-8", errors="ignore") as handle:
                found = parse_cpuinfo_cores(handle.read())
            if found:
                return max(1, min(logical, found))
        if sys.platform == "darwin":
            proc = subprocess.run(
                ["sysctl", "-n", "hw.physicalcpu"],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip().isdigit():
                return max(1, min(logical, int(proc.stdout.strip())))
    except (OSError, subprocess.TimeoutExpired):
        return physical_from_logical(logical)
    return physical_from_logical(logical)


def probe_gpu(total_ram_gib: float) -> tuple[str, str, float, str]:
    binary = shutil.which("nvidia-smi")
    if binary:
        try:
            proc = subprocess.run(
                [binary, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            )
            if proc.returncode == 0:
                parsed = parse_nvidia_csv(proc.stdout)
                if parsed is not None:
                    return ("cuda", parsed[0], parsed[1], "nvidia-smi")
        except (OSError, subprocess.TimeoutExpired):
            pass
    if sys.platform == "darwin" and platform.machine() == "arm64" and total_ram_gib > 0:
        vram = round(total_ram_gib * METAL_VRAM_FRACTION, 2)
        return ("metal", "Apple Silicon unified memory", vram, "formula-0.75-total-ram")
    return ("cpu", "no discrete GPU detected", 0.0, "none")


def detect_resources(*, memory_fn=None, cores_fn=None, gpu_fn=None) -> HostResources:
    notes: list[str] = []
    try:
        mem = (memory_fn or probe_memory)()
    except Exception:
        mem = None
        notes.append("memory probe failed")
    if not mem:
        total, avail = 0.0, 0.0
        if "memory probe failed" not in notes:
            notes.append("memory unknown; budget is zero")
    else:
        total, avail = float(mem[0]), float(mem[1])
    logical = os.cpu_count() or 1
    try:
        cores = int((cores_fn or probe_physical_cores)(logical))
    except Exception:
        cores = physical_from_logical(logical)
        notes.append("cpu probe failed")
    try:
        backend, name, vram, source = (gpu_fn or probe_gpu)(total)
    except Exception:
        backend, name, vram, source = ("cpu", "gpu probe failed", 0.0, "none")
        notes.append("gpu probe failed")
    return HostResources(
        os_name=platform.system(),
        architecture=platform.machine(),
        cpu_threads=int(logical),
        physical_cores=max(0, cores),
        total_ram_gib=total,
        available_ram_gib=avail,
        gpu_backend=str(backend or "cpu"),
        gpu_name=str(name or ""),
        vram_gib=float(vram or 0.0),
        vram_source=str(source or "none"),
        probe_notes=tuple(notes),
    )


def quant_scale(quant: str) -> float | None:
    label = (quant or "").strip().upper()
    if not label:
        return 1.0
    if label.startswith("IQ"):
        return 0.85
    for prefix, scale in (
        ("BF16", 3.2),
        ("FP16", 3.2),
        ("F16", 3.2),
        ("Q8", 1.7),
        ("Q6", 1.3),
        ("Q5", 1.15),
        ("Q4", 1.0),
        ("Q3", 0.75),
        ("Q2", 0.55),
    ):
        if label.startswith(prefix):
            return scale
    return None


def resident_gib(size_bytes: int, quant: str, q4_gib: float | None) -> float | None:
    if isinstance(size_bytes, int) and size_bytes > 0:
        return round(size_bytes / (1024 ** 3) * WEIGHT_TO_RESIDENT, 3)
    if q4_gib is None:
        return None
    scale = quant_scale(quant)
    if scale is None:
        return None
    return round(float(q4_gib) * scale, 3)


def name_matches(catalog_id: str, installed: str) -> bool:
    if installed == catalog_id:
        return True
    if ":" not in catalog_id and installed == f"{catalog_id}:latest":
        return True
    return False


def owner_pull_command(name: str) -> str | None:
    if not _SAFE_MODEL.fullmatch(name) or ".." in name:
        return None
    return f"ollama pull {name}"


def ram_headroom_gib(total_ram_gib: float, available_ram_gib: float) -> float:
    if available_ram_gib > 0:
        base = available_ram_gib
    elif total_ram_gib > 0:
        base = total_ram_gib * UNKNOWN_RAM_FRACTION
    else:
        base = 0.0
    return max(0.0, base - OS_RESERVE_GIB)


def chat_budget_gib(resources: HostResources) -> tuple[float, float, bool]:
    """Return (chat budget GiB, RAM headroom GiB, chat weights sit on a discrete GPU)."""
    ram = ram_headroom_gib(resources.total_ram_gib, resources.available_ram_gib)
    gpu = resources.gpu_backend
    if gpu in DISCRETE_GPU_BACKENDS and resources.vram_gib > 0:
        return resources.vram_gib, ram, True
    if gpu == "metal" and resources.vram_gib > 0:
        return min(ram, resources.vram_gib), ram, False
    cores = resources.physical_cores
    if cores <= 2:
        cap = CPU_CAP_LE2_GIB
    elif cores <= 4:
        cap = CPU_CAP_LE4_GIB
    else:
        cap = None
    chat = ram if cap is None else min(ram, cap)
    return chat, ram, False


def pick_installed(rows: list[tuple[str, float, bool]], budget: float) -> str | None:
    """Pick the installed id closest to the fill target. Too-heavy rows do not fire."""
    if budget <= 0:
        return None
    limit = budget * MAX_FIT_RATIO
    fitting = [(name, resident, loaded) for name, resident, loaded in rows if 0 < resident <= limit]
    if not fitting:
        return None

    def sort_key(item: tuple[str, float, bool]) -> tuple:
        name, resident, loaded = item
        return (abs(resident / budget - TARGET_FILL), 0 if loaded else 1, -resident, name)

    return min(fitting, key=sort_key)[0]


def _heaviest(rows: list[tuple[str, float, bool]], limit: float) -> str | None:
    fitting = [(name, resident, loaded) for name, resident, loaded in rows if 0 < resident <= limit]
    if not fitting:
        return None

    def sort_key(item: tuple[str, float, bool]) -> tuple:
        name, resident, loaded = item
        return (0 if loaded else 1, -resident, name)

    return min(fitting, key=sort_key)[0]


def _catalog_hit(name: str) -> tuple[str, float] | None:
    for role, catalog in (("chat", CHAT_CATALOG), ("embedder", EMBED_CATALOG)):
        for catalog_id, gib in catalog:
            if name_matches(catalog_id, name):
                return role, gib
    return None


def _role_for(name: str, parameter_size: str, catalog_role: str | None) -> str | None:
    if catalog_role:
        return catalog_role
    root = name.lower().split(":", 1)[0]
    if "embed" in root:
        return "embedder"
    if "rerank" in root or "cross-encoder" in root or "cross_encoder" in root:
        return "cross_encoder"
    if _PARAM_RE.fullmatch((parameter_size or "").strip()):
        return "chat"
    return None


def _best_chat_offer(
    budget: float,
    selected_resident: float | None,
    installed_names: list[str],
) -> tuple[str, float] | None:
    if budget <= 0:
        return None
    limit = budget * MAX_FIT_RATIO
    best: tuple[str, float] | None = None
    best_key: tuple | None = None
    for catalog_id, gib in CHAT_CATALOG:
        if gib <= 0 or gib > limit:
            continue
        if any(name_matches(catalog_id, name) for name in installed_names):
            continue
        key = (abs(gib / budget - TARGET_FILL), -gib, catalog_id)
        if best_key is None or key < best_key:
            best_key = key
            best = (catalog_id, gib)
    if best is None:
        return None
    if selected_resident is not None and selected_resident > 0:
        chosen = abs(selected_resident / budget - TARGET_FILL)
        offered = abs(best[1] / budget - TARGET_FILL)
        if offered >= chosen:
            return None
    return best


def _parse_installed(payload: dict | None) -> list[InstalledModel]:
    models: list[InstalledModel] = []
    for item in (payload or {}).get("models") or []:
        if not isinstance(item, dict):
            continue
        raw_name = item.get("name") or item.get("model")
        if not isinstance(raw_name, str) or not raw_name.strip():
            continue
        size = item.get("size")
        details = item.get("details") if isinstance(item.get("details"), dict) else {}
        models.append(
            InstalledModel(
                name=raw_name.strip(),
                size_bytes=size if isinstance(size, int) and size > 0 else 0,
                parameter_size=str(details.get("parameter_size") or ""),
                quant=str(details.get("quantization_level") or ""),
            )
        )
    return models


def _parse_loaded(payload: dict | None) -> list[str]:
    names: list[str] = []
    for item in (payload or {}).get("models") or []:
        if not isinstance(item, dict):
            continue
        raw_name = item.get("name") or item.get("model")
        if isinstance(raw_name, str) and raw_name.strip():
            names.append(raw_name.strip())
    return names


def _slot(model_id: str | None, source: str, resident: float | None, reason: str) -> dict:
    return {
        "model_id": model_id,
        "source": source,
        "resident_gib": resident,
        "reason": reason,
    }


def _offer(role: str, model_id: str, resident: float, command: str) -> dict:
    return {
        "role": role,
        "model_id": model_id,
        "resident_gib": resident,
        "owner_command": command,
        "weights_only": True,
        "executed": False,
    }


def build_plan(resources: HostResources, installed: list[InstalledModel], loaded: list[str]) -> dict:
    chat_budget, ram, on_gpu = chat_budget_gib(resources)
    grouped: dict[str, list[tuple[str, float, bool]]] = {"chat": [], "embedder": [], "cross_encoder": []}
    residents: dict[str, float] = {}
    for model in installed:
        hit = _catalog_hit(model.name)
        role = _role_for(model.name, model.parameter_size, hit[0] if hit else None)
        q4 = hit[1] if hit else None
        resident = resident_gib(model.size_bytes, model.quant, q4)
        if role is None or resident is None:
            continue
        is_loaded = any(name == model.name or name_matches(model.name, name) for name in loaded)
        grouped[role].append((model.name, resident, is_loaded))
        residents[model.name] = resident

    chat_id = pick_installed(grouped["chat"], chat_budget)
    chat_res = residents.get(chat_id) if chat_id else None
    if on_gpu:
        after_chat = ram
    else:
        after_chat = max(0.0, ram - (chat_res or 0.0))
    embed_id = _heaviest(grouped["embedder"], after_chat)
    embed_res = residents.get(embed_id) if embed_id else None
    after_embed = max(0.0, after_chat - (embed_res or 0.0))
    cross_id = _heaviest(grouped["cross_encoder"], after_embed)

    if chat_id:
        chat = _slot(
            chat_id,
            "installed",
            chat_res,
            f"Installed {chat_id} fits this machine and is the closest fill among installed chat models.",
        )
    else:
        chat = _slot(
            None,
            "unavailable",
            None,
            "No installed chat model fits this machine.",
        )
    if embed_id:
        embed = _slot(
            embed_id,
            "installed",
            embed_res,
            f"Installed {embed_id} fits in the memory left after the chat model.",
        )
    else:
        embed = _slot(
            None,
            "unavailable",
            None,
            "No installed embedder fits. Recall stays lexical until you install one yourself.",
        )
    if cross_id:
        cross = _slot(
            cross_id,
            "installed",
            residents.get(cross_id),
            f"Installed {cross_id} fits beside the chat model.",
        )
    else:
        cross = _slot(
            CROSS_BUILTIN_ID,
            "builtin",
            CROSS_BUILTIN_GIB,
            "Built-in interaction cross-encoder. It ships with the program and loads no weights.",
        )

    offers: list[dict] = []
    chat_offer = _best_chat_offer(chat_budget, chat_res, [model.name for model in installed])
    if chat_offer is not None:
        command = owner_pull_command(chat_offer[0])
        if command:
            offers.append(_offer("chat", chat_offer[0], chat_offer[1], command))
    if embed_id is None:
        nomic_gib = next(gib for catalog_id, gib in EMBED_CATALOG if catalog_id == "nomic-embed-text")
        if 0 < nomic_gib <= after_chat:
            command = owner_pull_command("nomic-embed-text")
            if command:
                offers.append(_offer("embedder", "nomic-embed-text", nomic_gib, command))
    if cross_id is None and CROSS_ONNX_GIB <= after_embed:
        offers.append(_offer("cross_encoder", CROSS_ONNX_ID, CROSS_ONNX_GIB, CROSS_ONNX_INSTRUCTION))

    return {
        "chat": chat,
        "embedder": embed,
        "cross_encoder": cross,
        "offers": offers,
        "chat_budget_gib": round(chat_budget, 3),
        "ram_headroom_gib": round(ram, 3),
    }


def _probe_ollama(host: str | None, timeout: float) -> tuple[str | None, bool, list[InstalledModel], list[str], list[str]]:
    base = loopback_base_url(host)
    if base is None:
        return "OLLAMA_HOST is not http://127.0.0.1; no connection opened", False, [], [], []
    try:
        tags = fetch_loopback_json(f"{base}/api/tags", timeout=timeout)
        ps = fetch_loopback_json(f"{base}/api/ps", timeout=timeout)
    except HostStackSafetyError as exc:
        return str(exc), False, [], [], []
    except (OSError, urllib.error.URLError, TimeoutError, ValueError):
        return None, False, [], [], []
    return None, True, _parse_installed(tags), _parse_loaded(ps), ["/api/tags", "/api/ps"]


def plan_host_stack(
    *,
    resources: HostResources | None = None,
    tags_payload: dict | None = None,
    ps_payload: dict | None = None,
    ollama_host: str | None = None,
    probe: bool = True,
    ollama_reachable: bool | None = None,
    timeout: float = 2.0,
) -> dict:
    host = resources if resources is not None else detect_resources()
    safety: str | None = None
    endpoints: list[str] = []
    if tags_payload is not None or ps_payload is not None:
        if ollama_reachable is False:
            reachable, installed, loaded = False, [], []
        else:
            reachable, installed, loaded = True, _parse_installed(tags_payload), _parse_loaded(ps_payload)
    elif probe:
        safety, reachable, installed, loaded, endpoints = _probe_ollama(ollama_host, timeout)
    else:
        reachable, installed, loaded = bool(ollama_reachable), [], []
    if safety:
        reachable, installed, loaded, endpoints = False, [], [], []
    chosen = build_plan(host, installed, loaded)
    # A bad OLLAMA_HOST must not hand the owner a pull line. Their shell would
    # send that pull to the same host. Loopback-down still prints the line.
    offers = [] if safety else chosen["offers"]
    return {
        "os_name": host.os_name,
        "architecture": host.architecture,
        "cpu_threads": host.cpu_threads,
        "physical_cores": host.physical_cores,
        "total_ram_gib": host.total_ram_gib,
        "available_ram_gib": host.available_ram_gib,
        "gpu_backend": host.gpu_backend,
        "gpu_name": host.gpu_name,
        "vram_gib": host.vram_gib,
        "vram_source": host.vram_source,
        "ollama_reachable": reachable,
        "inventory": [model.name for model in installed],
        "loaded": list(loaded),
        "chat": chosen["chat"],
        "embedder": chosen["embedder"],
        "cross_encoder": chosen["cross_encoder"],
        "offers": offers,
        "chat_budget_gib": chosen["chat_budget_gib"],
        "ram_headroom_gib": chosen["ram_headroom_gib"],
        "downloads_executed": False,
        "endpoints": endpoints,
        "safety_error": safety,
        "probe_notes": list(host.probe_notes),
        "latency": "NOT MEASURED",
        "open_questions": list(OPEN_QUESTIONS),
    }


def render_plain(plan: dict) -> str:
    lines = [
        (
            f"Host: {plan['os_name']} {plan['architecture']}, "
            f"{plan['physical_cores']} physical cores, "
            f"{plan['available_ram_gib']} GiB free / {plan['total_ram_gib']} GiB total, "
            f"GPU {plan['gpu_backend']} ({plan['gpu_name']})."
        )
    ]
    for role in ("chat", "embedder", "cross_encoder"):
        slot = plan[role]
        if slot["model_id"]:
            lines.append(f"{role}: {slot['model_id']} ({slot['source']}). {slot['reason']}")
        else:
            lines.append(f"{role}: none. {slot['reason']}")
    if plan["offers"]:
        lines.append("Optional faster setup. This program does not download weights:")
        for offer in plan["offers"]:
            lines.append(f"  {offer['owner_command']}")
    else:
        lines.append("No optional weight install. This program does not download weights.")
    lines.append("Latency: NOT MEASURED.")
    lines.append("Open question, not decided here: whether running a weight install yourself counts as online.")
    if plan["safety_error"]:
        lines.append(f"Stopped: {plan['safety_error']}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Plan a local model stack. Does not download weights."
    )
    parser.add_argument("--json", action="store_true", help="Print the plan as JSON.")
    parser.add_argument("--pull", action="store_true", help="Refused. Prints the owner command only.")
    parser.add_argument("--download", action="store_true", help="Refused. Prints the owner command only.")
    args = parser.parse_args(argv)
    plan = plan_host_stack()
    if args.json:
        print(json.dumps(plan, indent=2, sort_keys=True))
    else:
        print(render_plain(plan), end="")
    if args.pull or args.download:
        print(
            "This program does not download weights. Run the printed owner command yourself if you want them.",
            file=sys.stderr,
        )
        return 2
    if plan["safety_error"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
