"""Coverage marks, parenthesis pairing, grouping, operator gaps, surfaces and precedence."""
from types import MappingProxyType

from .envelope import SYMBOL_MAP, require

FUNCTIONS = frozenset(("abs", "min", "max", "floor", "ceil", "sqrt"))
PRECEDENCE = MappingProxyType({"add": 1, "sub": 1, "mul": 2, "div": 2, "mod": 2, "pow": 4})
OP_SURFACES = MappingProxyType({
    "add": frozenset(("+", "plus")), "sub": frozenset(("-", "minus")),
    "mul": frozenset(("*", "x", "times")), "div": frozenset(("/", "divided by")),
    "mod": frozenset(("%", "mod")), "pow": frozenset(("^", "**")),
})
ATOMS = ("rat_lit", "func", "var_ref", "quantity")


class Proof:
    def __init__(self, question):
        require(type(question) is str)
        self.question = question
        self.cover = bytearray(len(question))
        self.nodes = 0
        self.lopsided_allowed = False
        self.lopsided_used = 0
        self.pairs = {}
        stack = []
        for index, char in enumerate(question):
            if char == "(":
                stack.append(index)
            elif char == ")":
                require(len(stack) > 0)
                self.pairs[stack[-1]] = index
                self.pairs[index] = stack.pop()
        require(not stack)

    def mark(self, start, end):
        require(type(start) is int and type(end) is int and 0 <= start < end <= len(self.question))
        require(not any(self.cover[start:end]))
        self.cover[start:end] = b"\x01" * (end - start)

    def left(self, index):
        while index > 0 and self.question[index - 1] == " ":
            index -= 1
        return index

    def right(self, index):
        while index < len(self.question) and self.question[index] == " ":
            index += 1
        return index


def normal_words(text):
    require(type(text) is str)
    mapped = "".join(SYMBOL_MAP.get(c, c) if ord(c) > 0x7E else c for c in text)
    return " ".join(mapped.lower().split())


def span_of(node):
    require(type(node) is dict)
    span = node.get("span")
    require(type(span) is list and len(span) == 2 and type(span[0]) is int and type(span[1]) is int)
    return span[0], span[1]


def grouped(proof, start, end):
    question = proof.question
    is_grouped = False
    for _ in range(len(question)):
        left = proof.left(start)
        if left == 0 or question[left - 1] != "(":
            return is_grouped
        opener = left - 1
        word_end = proof.left(opener)
        word_start = word_end
        while word_start > 0 and (question[word_start - 1].isalpha() or question[word_start - 1] == "_"):
            word_start -= 1
        if question[word_start:word_end].lower() in FUNCTIONS:
            return is_grouped
        closer = proof.pairs[opener]
        middle = question[end:closer] if closer >= end else "x"
        if any(char not in " )" for char in middle):
            start = opener
            continue
        proof.mark(opener, opener + 1)
        proof.mark(closer, closer + 1)
        is_grouped, start, end = True, opener, closer + 1
    return is_grouped


def operator_gap(proof, start, end):
    question = proof.question
    index = proof.right(start)
    while index < end and question[index] == ")":
        index = proof.right(index + 1)
    tail = proof.left(end)
    while tail > index and question[tail - 1] == "(":
        tail = proof.left(tail - 1)
    require(index < tail)
    proof.mark(index, tail)
    return question[index:tail], index, tail


def surface_ok(proof, op, text, op_start, op_end):
    question = proof.question
    require(type(op) is str and op in OP_SURFACES and type(text) is str)
    surface = normal_words(text)
    require(surface in OP_SURFACES[op])
    if surface == "x":
        spaced = op_start > 0 and question[op_start - 1] == " " and question[op_end:op_end + 1] == " "
        require(spaced and text.strip(" ") in ("x", "X"))
    if op == "sub" and text.strip(" ") in ("-", "\u2212"):
        require(op_start > 0 and question[op_start - 1] == " ")
        if question[op_end:op_end + 1] != " ":
            require(proof.lopsided_allowed and proof.lopsided_used == 0)
            proof.lopsided_used += 1


def precedence_ok(parent_op, side, child, is_grouped):
    require(type(parent_op) is str and parent_op in PRECEDENCE and side in ("left", "right"))
    if is_grouped:
        return
    require(type(child) is dict)
    kind = child.get("node")
    if kind in ATOMS:
        return
    if kind == "unary":
        require(not (parent_op == "pow" and side == "left"))
        return
    require(kind == "binary" and type(child.get("op")) is str and child.get("op") in PRECEDENCE)
    child_prec, parent_prec = PRECEDENCE[child["op"]], PRECEDENCE[parent_op]
    if side == "left":
        require(child_prec > parent_prec or (child_prec == parent_prec and parent_op != "pow"))
    else:
        require(child_prec > parent_prec or (child_prec == parent_prec and parent_op == "pow"))
