"""Canonical post-order replay: step order, step shape, exact scalar arithmetic for literals, unary, binary and functions."""
from fractions import Fraction
from math import isqrt

from .envelope import Reject, require
from .literals import bits_ok, parse_rational, rat_out, same

STEP_KEYS = frozenset(("id", "ir_path", "op", "inputs", "params", "out"))


def power(base, exponent):
    for part in (abs(base.numerator), base.denominator):
        require(not (part > 1 and abs(exponent) * (part.bit_length() - 1) > 1024))
    result = base ** exponent
    require(bits_ok(result))
    return result


def postorder(node, path, out):
    kind = node.get("node")
    if kind == "unary":
        postorder(node["arg"], path + ".arg", out)
    elif kind == "binary" or kind == "percent_op":
        postorder(node["left"], path + ".left", out)
        postorder(node["right"], path + ".right", out)
    elif kind == "func":
        for index, arg in enumerate(node["args"]):
            postorder(arg, path + ".args[" + str(index) + "]", out)
    elif kind == "quantity":
        postorder(node["expr"], path + ".expr", out)
    out.append((path, node))
    return out


def replay_scalar_step(node, path, op, inputs, ids, values):
    kind = node["node"]
    if kind == "rat_lit":
        require(op == "lit_rat" and inputs == [])
        return parse_rational(node["num"], node["den"])
    if kind == "unary":
        require(op == ("unary_neg" if node["op"] == "neg" else "unary_pos") and inputs == [ids[path + ".arg"]])
        return -values[inputs[0]] if node["op"] == "neg" else values[inputs[0]]
    if kind == "binary":
        require(op == node["op"] and inputs == [ids[path + ".left"], ids[path + ".right"]])
        left, right = values[inputs[0]], values[inputs[1]]
        if op in ("add", "sub"):
            result = left + right if op == "add" else left - right
        elif op in ("mul", "div"):
            require(op == "mul" or right != 0)
            result = left * right if op == "mul" else left / right
        elif op == "mod":
            require(left.denominator == 1 and right.denominator == 1 and left >= 0 and right > 0)
            result = Fraction(left.numerator % right.numerator)
        else:
            require(right.denominator == 1 and abs(right.numerator) <= 64 and not (left == 0 and right <= 0))
            result = power(left, right.numerator)
        require(bits_ok(result))
        return result
    require(kind == "func")
    name = node["name"]
    require(op == "func_" + name and inputs == [ids[path + ".args[" + str(j) + "]"] for j in range(len(node["args"]))])
    args = [values[item] for item in inputs]
    if name == "sqrt":
        require(args[0] >= 0)
        top, bottom = isqrt(args[0].numerator), isqrt(args[0].denominator)
        require(top * top == args[0].numerator and bottom * bottom == args[0].denominator)
        return Fraction(top, bottom)
    if name == "abs":
        return abs(args[0])
    if name == "min":
        return min(args)
    if name == "max":
        return max(args)
    if name == "floor":
        return Fraction(args[0].numerator // args[0].denominator)
    require(name == "ceil")
    return Fraction(-((-args[0].numerator) // args[0].denominator))


def replay(ir, steps):
    order = postorder(ir, "$", [])
    require(type(steps) is list and len(steps) == len(order) and 1 <= len(steps) <= 64)
    ids, values = {}, {}
    for index, (path, node) in enumerate(order):
        step = steps[index]
        require(type(step) is dict and step.keys() == STEP_KEYS)
        require(step["id"] == "s" + str(index) and step["ir_path"] == path)
        require(type(step["inputs"]) is list and step["params"] == {} and type(step["out"]) is dict)
        ids[path] = "s" + str(index)
        result = replay_scalar_step(node, path, step["op"], step["inputs"], ids, values)
        require(same(step["out"], rat_out(result)))
        values["s" + str(index)] = result
    return values["s" + str(len(steps) - 1)]
