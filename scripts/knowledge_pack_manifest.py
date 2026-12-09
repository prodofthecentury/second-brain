# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Offline schema check for knowledge-packs/sources.json (card H-20261209-knowledge-pack-manifest-schema).

Fail-closed, stdlib only, no network. Validates the pinned-source manifest shape used by the
PLAN Step 9 pilot (open draft PRs #58/#59). Does not download datasets or write vault files.
Pack text stays out of git; this module only checks metadata pins.
"""

from __future__ import annotations

if __name__ == "__main__" and not __package__:
    import runpy as _sb_runpy
    import sys as _sb_sys
    from pathlib import Path as _sb_Path

    _sb_repo = _sb_Path(__file__).resolve().parents[1]
    _sb_here = _sb_Path(__file__).resolve().parent
    if _sb_Path(_sb_sys.path[0]).resolve() == _sb_here:
        _sb_sys.path[0] = str(_sb_repo)
    elif str(_sb_repo) not in _sb_sys.path:
        _sb_sys.path.insert(0, str(_sb_repo))
    _sb_runpy.run_module("scripts." + _sb_Path(__file__).stem, run_name="__main__")
    raise SystemExit(0)

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = REPO_ROOT / "knowledge-packs" / "sources.json"

SCHEMA_ID = "second-brain/knowledge-pack-sources/v1"
ALLOWED_FORMATS = frozenset({"jsonl.gz", "parquet"})
PACK_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,47}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
HF_REVISION_RE = re.compile(r"^[0-9a-f]{7,64}$")
# Card H-20261203-knowledge-pack-pilot G5: every pack chunk is quarantined and at most "supported".
REVIEW_STATUS = "quarantined"
TRUST = "supported-max"
DATASET_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class DuplicateKeyError(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise DuplicateKeyError(f"duplicate key {key!r}")
        out[key] = value
    return out


def _err(errors: list[str], msg: str) -> None:
    errors.append(msg)


def _relative_path_problem(value: str) -> str | None:
    """Why `value` is not a plain relative '/'-separated path, or None if it is."""
    if "\\" in value or ":" in value or "\x00" in value:
        return "must not contain '\\', ':' or NUL (no drive, UNC or Windows separators)"
    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return "must be relative with no empty, '.' or '..' segments"
    return None


def _dataset_problem(value: str) -> str | None:
    problem = _relative_path_problem(value)
    if problem is not None:
        return problem
    parts = value.split("/")
    if len(parts) != 2 or not all(DATASET_SEGMENT_RE.fullmatch(p) for p in parts):
        return "must look like org/name"
    return None


def _require_str(errors: list[str], obj: dict[str, Any], key: str, where: str) -> str | None:
    val = obj.get(key)
    if not isinstance(val, str) or not val.strip():
        _err(errors, f"{where}: missing or empty string field {key!r}")
        return None
    return val


def validate_manifest(manifest: Any) -> list[str]:
    """Return a list of schema problems; empty means the manifest is structurally OK."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manifest root must be a JSON object"]

    schema = _require_str(errors, manifest, "schema", "root")
    if schema is not None and schema != SCHEMA_ID:
        _err(errors, f"root: schema must be {SCHEMA_ID!r}, got {schema!r}")

    for key in ("approved", "output_root"):
        _require_str(errors, manifest, key, "root")

    review = manifest.get("review_status")
    if review != REVIEW_STATUS:
        _err(errors, f"root: review_status must be {REVIEW_STATUS!r}, got {review!r}")
    trust = manifest.get("trust")
    if trust != TRUST:
        _err(errors, f"root: trust must be {TRUST!r}, got {trust!r}")

    chunking = manifest.get("chunking")
    if not isinstance(chunking, dict):
        _err(errors, "root: chunking must be an object")
    else:
        for key in ("min_doc_chars", "max_chunk_chars"):
            val = chunking.get(key)
            if not isinstance(val, int) or isinstance(val, bool) or val < 1:
                _err(errors, f"chunking: {key} must be a positive int, got {val!r}")
        mn = chunking.get("min_doc_chars")
        mx = chunking.get("max_chunk_chars")
        if isinstance(mn, int) and isinstance(mx, int) and not isinstance(mn, bool) and not isinstance(mx, bool):
            if mx < mn:
                _err(errors, "chunking: max_chunk_chars must be >= min_doc_chars")

    deferred = manifest.get("deferred", [])
    if deferred is None:
        deferred = []
    if not isinstance(deferred, list):
        _err(errors, "root: deferred must be a list when present")
    else:
        for i, item in enumerate(deferred):
            if not isinstance(item, dict):
                _err(errors, f"deferred[{i}]: must be an object")
                continue
            deferred_dataset = _require_str(errors, item, "dataset", f"deferred[{i}]")
            if deferred_dataset is not None and (problem := _dataset_problem(deferred_dataset)):
                _err(errors, f"deferred[{i}]: dataset {problem}, got {deferred_dataset!r}")
            _require_str(errors, item, "reason", f"deferred[{i}]")

    sources = manifest.get("sources")
    if not isinstance(sources, list) or not sources:
        _err(errors, "root: sources must be a non-empty list")
        return errors

    seen_files: set[tuple[str, str]] = set()
    for i, src in enumerate(sources):
        where = f"sources[{i}]"
        if not isinstance(src, dict):
            _err(errors, f"{where}: must be an object")
            continue
        pack = _require_str(errors, src, "pack", where)
        if pack is not None and not PACK_NAME_RE.fullmatch(pack):
            _err(errors, f"{where}: bad pack name {pack!r}")
        dataset = _require_str(errors, src, "dataset", where)
        if dataset is not None and (problem := _dataset_problem(dataset)):
            _err(errors, f"{where}: dataset {problem}, got {dataset!r}")
        for key, allowed in (("review_status", REVIEW_STATUS), ("trust", TRUST)):
            if key in src and src[key] != allowed:
                _err(errors, f"{where}: {key} must be {allowed!r} when present, got {src[key]!r}")
        revision = _require_str(errors, src, "revision", where)
        if revision is not None and not HF_REVISION_RE.fullmatch(revision):
            _err(errors, f"{where}: revision must be a hex commit sha, got {revision!r}")
        fmt = _require_str(errors, src, "format", where)
        if fmt is not None and fmt not in ALLOWED_FORMATS:
            _err(errors, f"{where}: unknown format {fmt!r}")
        _require_str(errors, src, "licence", where)

        subset = src.get("subset")
        if subset is not None and not isinstance(subset, str):
            _err(errors, f"{where}: subset must be a string or null")

        licence_field = src.get("licence_field")
        licence_value = src.get("licence_value")
        if licence_field is None and not (isinstance(licence_value, str) and licence_value.strip()):
            _err(errors, f"{where}: need licence_field or non-empty licence_value")
        if licence_field is not None and not isinstance(licence_field, str):
            _err(errors, f"{where}: licence_field must be a string or null")

        url_field = src.get("url_field")
        if not isinstance(url_field, str) or not url_field.strip():
            _err(errors, f"{where}: url_field must be a non-empty string")

        for opt in ("authors_field", "title_field"):
            val = src.get(opt)
            if val is not None and not isinstance(val, str):
                _err(errors, f"{where}: {opt} must be a string or null")

        files = src.get("files")
        if not isinstance(files, list) or not files:
            _err(errors, f"{where}: files must be a non-empty list")
            continue
        for j, entry in enumerate(files):
            fwhere = f"{where}.files[{j}]"
            if not isinstance(entry, dict):
                _err(errors, f"{fwhere}: must be an object")
                continue
            path = _require_str(errors, entry, "path", fwhere)
            size = entry.get("size")
            if not isinstance(size, int) or isinstance(size, bool) or size < 1:
                _err(errors, f"{fwhere}: size must be a positive int, got {size!r}")
            digest = _require_str(errors, entry, "sha256", fwhere)
            if digest is not None and not SHA256_RE.fullmatch(digest):
                _err(errors, f"{fwhere}: sha256 must be 64 lowercase hex chars")
            if isinstance(dataset, str) and isinstance(path, str):
                key = (dataset, path)
                if key in seen_files:
                    _err(errors, f"{fwhere}: duplicate file pin {dataset}/{path}")
                seen_files.add(key)
            if isinstance(path, str) and (problem := _relative_path_problem(path)):
                _err(errors, f"{fwhere}: path {problem}, got {path!r}")

    return errors


def load_and_validate(path: Path) -> list[str]:
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"cannot read {path}: {exc}"]
    try:
        data = json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except ValueError as exc:
        return [f"invalid JSON in {path}: {exc}"]
    return validate_manifest(data)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument(
        "manifest",
        nargs="?",
        default=str(DEFAULT_MANIFEST),
        help="path to sources.json (default: knowledge-packs/sources.json)",
    )
    args = ap.parse_args(argv)
    path = Path(args.manifest)
    if not path.is_file():
        print(f"REFUSED: {path} is missing or not a regular file", file=sys.stderr)
        return 2
    errors = load_and_validate(path)
    if errors:
        print("REFUSED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 2
    print(json.dumps({"ok": True, "path": str(path), "errors": 0}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
