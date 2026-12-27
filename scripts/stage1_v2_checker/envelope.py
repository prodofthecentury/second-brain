"""Envelope, hostile-container bounds, question/answer binding and span bounds."""
from hashlib import sha256
from types import MappingProxyType

SCHEMA_VERSION = "stage1_v2.cert.v1"
PROVENANCE = "deterministic_stage1_v2"
CERT_KEYS = frozenset((
    "schema_version", "provenance", "verifier_required", "question", "question_sha256",
    "query_kind", "ir", "steps", "result", "format_spec", "answer",
))
BAD_ASCII = frozenset("@#$&!~" + chr(96) + "\\|{}[]<>" + chr(34) + ":")
SYMBOL_MAP = MappingProxyType({
    "\u00d7": "*", "\u00b7": "*", "\u2219": "*", "\u00f7": "/", "\u2212": "-",
    "\u00b0": "\u00b0", "\u2019": "'", "\u2018": "'",
})
HEX_DIGITS = frozenset("0123456789abcdef")


class Reject(Exception):
    pass


def require(condition):
    if not condition:
        raise Reject


def _string_bytes(text):
    total = 2
    for char in text:
        code = ord(char)
        if 0x20 <= code <= 0x7E and char not in '"\\':
            total += 1
        elif char in '"\\\b\t\n\f\r':
            total += 2
        else:
            total += 12 if code > 0xFFFF else 6
    return total


def walk_container(root):
    nodes, estimate, active, stack = 1, 0, set(), [(root, 0, False)]
    while stack:
        value, depth, closing = stack.pop()
        if closing:
            active.discard(id(value))
            continue
        require(depth <= 40)
        kind = type(value)
        if kind is dict or kind is list:
            require(id(value) not in active)
            active.add(id(value))
            nodes += len(value)
            estimate += 2 + max(0, 4 * len(value) - 2 if kind is dict else 2 * len(value) - 2)
            stack.append((value, depth, True))
            items = list(value.values()) if kind is dict else value
            if kind is dict:
                for key in value:
                    require(type(key) is str)
                    estimate += _string_bytes(key)
            stack.extend((item, depth + 1, False) for item in items)
        elif kind is str:
            estimate += _string_bytes(value)
        elif kind is int:
            require(abs(value) <= 10 ** 9)
            estimate += len(str(value))
        elif kind is bool or value is None:
            estimate += 5 if value is False else 4
        else:
            raise Reject
        require(nodes <= 4096 and estimate <= 65536)


def envelope_ok(question, certificate, answer, kinds):
    require(type(question) is str and 0 < len(question) <= 512 and question.strip(" ") != "")
    for char in question:
        code = ord(char)
        require(code >= 0x20 and not 0x7F <= code <= 0x9F and not 0xD800 <= code <= 0xDFFF)
        require(char not in BAD_ASCII if code <= 0x7E else char in SYMBOL_MAP)
    encoded = question.encode("utf-8")
    require(len(encoded) <= 1536)
    require(type(answer) is str and 1 <= len(answer) <= 384 and all(0x20 <= ord(c) <= 0x7E for c in answer))
    require(type(certificate) is dict and certificate.keys() == CERT_KEYS)
    walk_container(certificate)
    digest = certificate["question_sha256"]
    require(type(digest) is str and len(digest) == 64 and all(c in HEX_DIGITS for c in digest))
    require(certificate["schema_version"] == SCHEMA_VERSION and certificate["provenance"] == PROVENANCE)
    require(certificate["verifier_required"] is True and certificate["question"] == question)
    require(digest == sha256(encoded).hexdigest() and certificate["answer"] == answer)
    require(type(certificate["query_kind"]) is str and certificate["query_kind"] in kinds)


def check_span(question, span):
    """Span is [start, end), inside the question, starting and ending on a non-space character."""
    require(type(question) is str and type(span) is list and len(span) == 2)
    start, end = span
    require(type(start) is int and type(end) is int)
    require(0 <= start < end <= len(question))
    require(question[start] != " " and question[end - 1] != " ")
    return start, end
