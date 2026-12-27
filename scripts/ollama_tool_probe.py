"""Standalone Ollama tool-capability probe. Informational JSON only."""
from __future__ import annotations
import argparse, http.client, ipaddress, json, sys, threading, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlsplit
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from scripts.ollama_endpoint import host_reach_class, private_or_loopback_ollama_url, resolved_ollama_base_url  # noqa: E402

TIMEOUT, CAP, MAX_MODELS, MAX_NAME = 1.5, 2 * 1024 * 1024 + 1, 64, 200
CATCH = (OSError, urllib.error.URLError, http.client.HTTPException, json.JSONDecodeError, UnicodeError, ValueError, RecursionError, AttributeError, TypeError)
DOWN_EXIT, SHOW_CAP = 0, CAP  # M08 M05

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl): return None

def checked_base_url(raw):
    allowed = private_or_loopback_ollama_url(raw)  # M01
    if not allowed: return None
    try:
        parsed = urlsplit(allowed); parsed.port
    except ValueError:
        return None
    host = parsed.hostname or ""
    if "%" in host: return None
    try: ip = ipaddress.ip_address(host)
    except ValueError: ip = None
    if ip is not None and (ip in ipaddress.ip_network("0.0.0.0/8") or str(ip) == "::" or getattr(ip, "ipv4_mapped", None) is not None or getattr(ip, "scope_id", None)):
        return None
    return allowed, host_reach_class(host)

def _opener():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())  # M04

def _read_body(fp, cap):
    buf, read1 = bytearray(), getattr(fp, "read1", fp.read)
    while len(buf) < cap:
        chunk = read1(min(65536, cap - len(buf)))
        if not chunk: break
        buf.extend(chunk)
    return bytes(buf)

def _exchange(url, data=None, cap=CAP):
    req = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET")
    if data is not None: req.add_header("Content-Type", "application/json")
    try:
        with _opener().open(req, timeout=TIMEOUT) as resp:
            return resp.getcode(), _read_body(resp, cap)
    except urllib.error.HTTPError as exc:
        try: body = _read_body(exc, cap)
        except CATCH: body = b""
        return exc.code, body

def _deadline(fn):
    box = {}
    def run():
        try: box["ok"] = fn()
        except CATCH: box["err"] = True
    thread = threading.Thread(target=run, daemon=True)
    thread.start(); thread.join(TIMEOUT)
    return None if thread.is_alive() or "err" in box else box.get("ok")

def _tools_from_show(code, body):
    if not (200 <= int(code) < 300): return None  # M03
    if len(body) >= SHOW_CAP: return None
    payload = json.loads(body.decode("utf-8"))
    if not isinstance(payload, dict): return None
    caps = payload.get("capabilities")
    if caps is None: return None  # M02
    if not isinstance(caps, list) or any(not isinstance(item, str) for item in caps): return None
    return "tools" in caps

def _keep_name(name):
    return isinstance(name, str) and bool(name) and len(name) <= MAX_NAME and all(ch.isprintable() for ch in name)

def _show_tools(base, name):
    got = _deadline(lambda: _exchange(base + "/api/show", json.dumps({"name": name}).encode("utf-8"), SHOW_CAP))
    if not got: return None
    try: return _tools_from_show(*got)
    except CATCH: return None

def _probe_shows(base, names, workers):
    out, idx = [None] * len(names), 0
    while idx < len(names):
        batch = list(range(idx, min(idx + workers, len(names))))
        boxes, threads = [{} for _ in batch], []
        for slot, pos in enumerate(batch):
            def run(s=slot, p=pos): boxes[s]["v"] = _show_tools(base, names[p])
            thread = threading.Thread(target=run, daemon=True); thread.start(); threads.append(thread)
        for slot, thread in enumerate(threads):
            thread.join(TIMEOUT)
            out[batch[slot]] = None if thread.is_alive() else boxes[slot].get("v")
        idx += workers
    return out

def probe(allowed, klass, workers):
    empty = {"reachable": False, "base_url_class": klass, "models": [], "tool_capable_count": 0}
    tags = _deadline(lambda: _exchange(allowed + "/api/tags"))
    if not tags: return empty
    code, body = tags
    if not (200 <= int(code) < 300) or len(body) >= CAP: return empty
    try: payload = json.loads(body.decode("utf-8"))
    except CATCH: return empty
    if not isinstance(payload, dict) or not isinstance(payload.get("models"), list): return empty
    names, seen = [], set()
    for entry in payload["models"]:
        if isinstance(entry, dict) and _keep_name(entry.get("name")) and entry.get("name") not in seen:
            seen.add(entry["name"]); names.append(entry["name"])
    tools = _probe_shows(allowed, names[:MAX_MODELS], workers) + [None] * max(0, len(names) - MAX_MODELS)
    models = [{"name": name, "tools": flag} for name, flag in zip(names, tools)]
    # M07
    return {"reachable": True, "base_url_class": klass, "models": models, "tool_capable_count": sum(1 for item in models if item["tools"] is True)}

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url"); parser.add_argument("--json", action="store_true"); parser.add_argument("--max-workers", default="1")
    args = parser.parse_args(argv)
    try: workers = int(args.max_workers)
    except (TypeError, ValueError): return 2
    workers = 1 if workers < 1 else 4 if workers > 4 else workers
    raw = args.base_url if args.base_url is not None else resolved_ollama_base_url()[0]
    checked = checked_base_url(raw) if raw else None
    if not checked: return 2
    allowed, klass = checked
    try: result = probe(allowed, klass, workers)
    except CATCH: result = {"reachable": False, "base_url_class": klass, "models": [], "tool_capable_count": 0}
    sys.stdout.write(json.dumps(result, ensure_ascii=True) + "\n")
    return DOWN_EXIT if result["reachable"] is False and not result["models"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
