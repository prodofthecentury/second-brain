"""IR alignment against the question: node checks for literals, unary, functions and binary operators, plus frame and coverage completion."""
from .coverage import FUNCTIONS, PRECEDENCE, grouped, normal_words, operator_gap, precedence_ok, span_of, surface_ok
from .envelope import Reject, require
from .literals import literal_value, parse_rational

CALC_LEADS = frozenset(("what is", "what's", "how much is", "calculate", "compute", "evaluate"))


def check_node(proof, node, depth):
    proof.nodes += 1
    require(depth <= 32 and proof.nodes <= 128 and type(node) is dict)
    kind = node.get("node")
    start, end = span_of(node)
    question = proof.question
    require(0 <= start < end <= len(question))
    if kind == "rat_lit":
        require(node.keys() == {"node", "num", "den", "raw_format", "span"})
        raw_format = node["raw_format"]
        require(type(raw_format) is str and raw_format in ("int", "dec", "sci", "pct"))
        require(literal_value(question[start:end], raw_format) == parse_rational(node["num"], node["den"]))
        proof.mark(start, end)
    elif kind == "unary":
        require(node.keys() == {"node", "op", "arg", "span"} and node["op"] in ("neg", "pos"))
        require(question[start] in ("-", "\u2212") if node["op"] == "neg" else question[start] == "+")
        proof.mark(start, start + 1)
        arg_start, arg_end = span_of(node["arg"])
        require(start < arg_start and arg_end == end)
        is_grouped = grouped(proof, arg_start, arg_end)
        require(all(char in " (" for char in question[start + 1:arg_start]))
        check_node(proof, node["arg"], depth + 1)
        arg = node["arg"]
        power_arg = arg.get("node") == "binary" and arg.get("op") == "pow"
        require(is_grouped or power_arg or arg.get("node") in ("rat_lit", "func", "quantity", "var_ref"))
    elif kind == "func":
        require(node.keys() == {"node", "name", "args", "span"})
        name, args = node["name"], node["args"]
        require(type(name) is str and name in FUNCTIONS and type(args) is list)
        require(2 <= len(args) <= 16 if name in ("min", "max") else len(args) == 1)
        require(question[start:start + len(name)].lower() == name and question[end - 1] == ")")
        proof.mark(start, start + len(name))
        index = proof.right(start + len(name))
        require(index < end - 1 and question[index] == "(")
        proof.mark(index, index + 1)
        proof.mark(end - 1, end)
        cursor = index + 1
        for position, arg in enumerate(args):
            arg_start, arg_end = span_of(arg)
            grouped(proof, arg_start, arg_end)
            require(cursor <= arg_start and arg_end < end)
            require(all(char in " (" for char in question[cursor:arg_start]))
            check_node(proof, arg, depth + 1)
            index = proof.right(arg_end)
            while index < end - 1 and question[index] == ")":
                index = proof.right(index + 1)
            if position + 1 < len(args):
                require(index < end - 1 and question[index] == ",")
                proof.mark(index, index + 1)
                cursor = index + 1
            else:
                require(index == end - 1)
    elif kind == "var_ref":
        check_var(proof, node, start, end)
    elif kind == "quantity":
        check_quantity(proof, node, depth)
    else:
        require(kind == "binary" and node.keys() == {"node", "op", "left", "right", "span"})
        op, left, right = node["op"], node["left"], node["right"]
        require(type(op) is str and op in PRECEDENCE and type(left) is dict and type(right) is dict)
        left_start, left_end = span_of(left)
        right_start, right_end = span_of(right)
        require(start == left_start and end == right_end and left_end < right_start)
        grouped_left = grouped(proof, left_start, left_end)
        if op == "pow" and question[right_start:right_end].lower() in ("squared", "cubed"):
            word = question[right_start:right_end].lower()
            require(right.get("node") == "rat_lit" and right.get("raw_format") == "int" and right.get("den") == "1")
            require(right.get("num") == ("2" if word == "squared" else "3"))
            require(all(char in " )" for char in question[left_end:right_start]))
            proof.mark(right_start, right_end)
            proof.nodes += 1
            check_node(proof, left, depth + 1)
            precedence_ok("pow", "left", left, grouped_left)
            return
        grouped_right = grouped(proof, right_start, right_end)
        text, op_start, op_end = operator_gap(proof, left_end, right_start)
        surface_ok(proof, op, text, op_start, op_end)
        check_node(proof, left, depth + 1)
        check_node(proof, right, depth + 1)
        precedence_ok(op, "left", left, grouped_left)
        precedence_ok(op, "right", right, grouped_right)


def check_var(proof, node, start, end):
    raise Reject


def check_quantity(proof, node, depth):
    raise Reject


def frame(proof, start, end, leads, dot_needs_lead):
    """Check lead and trail around the root extent; return trail start."""
    question = proof.question
    grouped(proof, start, end)
    lead_end = start
    while True:
        probe = proof.left(lead_end)
        lead_end = probe - 1 if probe > 0 and question[probe - 1] == "(" else probe
        if lead_end == probe:
            break
    trail_start = end
    while True:
        probe = proof.right(trail_start)
        trail_start = probe + 1 if probe < len(question) and question[probe] == ")" else probe
        if trail_start == probe:
            break
    lead = normal_words(question[:lead_end])
    require(lead == "" or lead in leads)
    for index in range(lead_end):
        if question[index] != " ":
            proof.mark(index, index + 1)
    trail = question[trail_start:].strip(" ")
    require(trail in ("", "?") or (trail == "." and (lead != "" or not dot_needs_lead)))
    for index in range(trail_start, len(question)):
        if question[index] != " ":
            proof.mark(index, index + 1)
    proof.lopsided_allowed = lead != ""
    return trail_start


def coverage_complete(proof):
    for index, char in enumerate(proof.question):
        require(char == " " or proof.cover[index] == 1)
