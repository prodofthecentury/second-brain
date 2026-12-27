"""Frozen, self-validating specialist task spec. No file, network, or vault I/O."""
from __future__ import annotations
import hashlib, json, re, unicodedata
from dataclasses import dataclass
_TOP = ("objective_id", "plan_revision", "goal", "constraints", "allowed_tools", "artifacts")
_ART, _ID, _TOOL, _SHA, _SEG = ("path", "sha256"), r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", r"[a-z0-9_.-]{1,64}", r"[0-9a-f]{64}", r"[A-Za-z0-9._-]+"
_RESERVED = frozenset({"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))})
_BAD = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})

class TaskSpecError(ValueError):
    """Fail-closed rejection of a specialist task spec."""
def _fm(pattern: str, text: str) -> bool:
    return re.fullmatch(pattern, text) is not None
def _fail(msg: str) -> None:
    raise TaskSpecError(msg)
def _chars(text: object, *, lf: bool = False) -> None:
    if not isinstance(text, str):
        _fail("expected string")
    for ch in text:
        if not (lf and ch == "\n") and unicodedata.category(ch) in _BAD:
            _fail("forbidden character")
def _reserved(name: str) -> bool:
    lead, dot = len(name) - len(name.lstrip(".")), name.rfind(".")
    stem = (name[:dot] if dot > lead else name).rstrip(" .").lower()
    return stem in _RESERVED or name.split(".", 1)[0].rstrip(" .").lower() in _RESERVED
def _norm_path(raw: object) -> str:
    if not isinstance(raw, str):
        _fail("path must be a string")
    cleaned = raw.strip().replace("\\", "/")
    if not cleaned or len(cleaned) > 120 or "\x00" in cleaned or ":" in cleaned or cleaned.startswith("/") or any(ord(ch) < 32 for ch in cleaned):
        _fail("unsafe path")
    parts = cleaned.split("/")
    if len(parts) > 6:
        _fail("unsafe path")
    out = []
    for segment in parts:
        if not segment or segment in {".", ".."}:
            _fail("unsafe path")
        if segment != segment.strip() or segment.endswith("."):
            _fail("unsafe path")
        if _reserved(segment) or not _fm(_SEG, segment):
            _fail("unsafe path")
        out.append(segment)
    return "/".join(out)
def _sha(value: object) -> str:
    digest = value
    if not isinstance(digest, str) or not _fm(_SHA, digest):
        _fail("invalid sha256")
    return digest
def _seq(value: object, label: str) -> tuple:
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        _fail(f"{label} must be a list")
    return tuple(value)

@dataclass(frozen=True)
class ArtifactRef:
    path: str
    sha256: str
    def __post_init__(self) -> None:
        object.__setattr__(self, "path", _norm_path(self.path))
        object.__setattr__(self, "sha256", _sha(self.sha256))

@dataclass(frozen=True)
class SpecialistTaskSpec:
    objective_id: str
    plan_revision: int
    goal: str
    constraints: tuple
    allowed_tools: tuple
    artifacts: tuple
    def __post_init__(self) -> None:
        oid, rev, goal = self.objective_id, self.plan_revision, self.goal
        _chars(oid)
        if not _fm(_ID, oid) or _reserved(oid):
            _fail("invalid objective_id")
        if type(rev) is not int or not (0 <= rev <= 2**31 - 1):
            _fail("invalid plan_revision")
        _chars(goal, lf=True)
        if not (1 <= len(goal) <= 2000) or not goal.strip():
            _fail("invalid goal")
        constraints, tools = _seq(self.constraints, "constraints"), _seq(self.allowed_tools, "allowed_tools")
        if len(constraints) > 20 or len(tools) > 20 or len(set(tools)) != len(tools):
            _fail("invalid lists")
        for item in constraints:
            _chars(item)
            if not (1 <= len(item) <= 500) or "\n" in item:
                _fail("invalid constraint")
        for tool in tools:
            if not isinstance(tool, str) or not _fm(_TOOL, tool):
                _fail("invalid tool")
        raw_arts = _seq(self.artifacts, "artifacts")
        if len(raw_arts) > 50:
            _fail("too many artifacts")
        built, seen = [], set()
        for item in raw_arts:
            if isinstance(item, ArtifactRef):
                raw_path, ref = item.path, ArtifactRef(item.path, item.sha256)
            elif isinstance(item, dict):
                copied = dict(item)
                if set(copied) != set(_ART):
                    _fail("invalid artifact")
                raw_path, ref = copied["path"], ArtifactRef(copied["path"], copied["sha256"])
            else:
                _fail("invalid artifact")
            key = ref.path.lower()
            if key in seen:
                _fail("duplicate path")
            seen.add(key)
            built.append(ref)
        object.__setattr__(self, "constraints", constraints)
        object.__setattr__(self, "allowed_tools", tools)
        object.__setattr__(self, "artifacts", tuple(built))

def parse_task_spec(data: object) -> SpecialistTaskSpec:
    if not isinstance(data, dict) or set(data) != set(_TOP):
        _fail("invalid schema")
    if not all(isinstance(data[k], list) for k in ("constraints", "allowed_tools", "artifacts")):
        _fail("invalid schema")
    arts = []
    for entry in data["artifacts"]:
        if not isinstance(entry, dict):
            _fail("invalid artifact")
        arts.append(dict(entry))
    return SpecialistTaskSpec(data["objective_id"], data["plan_revision"], data["goal"], list(data["constraints"]), list(data["allowed_tools"]), arts)

def render_task_spec(spec: SpecialistTaskSpec) -> str:
    lines = [f"objective_id: {spec.objective_id}", f"plan_revision: {spec.plan_revision}", "goal:"]
    lines.extend("  " + line for line in spec.goal.split("\n"))
    lines.append("constraints:")
    lines.extend("  - " + item for item in spec.constraints)
    if spec.allowed_tools:
        lines.append("allowed_tools:")
        lines.extend("  - " + tool for tool in spec.allowed_tools)
    else:
        lines.append("allowed_tools: (none)")
    lines.append("artifacts:")
    lines.extend(f"  - {a.path} sha256:{a.sha256}" for a in sorted(spec.artifacts, key=lambda a: a.path))
    return "\n".join(lines) + "\n"

def task_spec_sha256(spec: SpecialistTaskSpec) -> str:
    return hashlib.sha256(render_task_spec(spec).encode("utf-8")).hexdigest()
def _pairs(pairs: list) -> dict:
    out = {}
    for key, value in pairs:
        if key in out:
            _fail("duplicate key")
        out[key] = value
    return out

def load_task_spec_json(text: object) -> SpecialistTaskSpec:
    try:
        if not isinstance(text, str) or len(text) > 1_000_000:
            _fail("invalid json text")
        data = json.loads(text, object_pairs_hook=_pairs)
        if not isinstance(data, dict):
            _fail("top-level json must be an object")
        return parse_task_spec(data)
    except TaskSpecError:
        raise
    except (ValueError, RecursionError, AttributeError, TypeError) as exc:
        raise TaskSpecError(str(exc)) from exc
