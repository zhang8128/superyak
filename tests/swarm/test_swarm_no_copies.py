"""No logic in swarm/ is written twice (Andy, 2026-12-01: "cleaner more modular").

A census on 2026-12-10 found the Mac's agent cap, the draw, the seed cap and the NaN refusal each written in two
modules, and gave each one home. This holds the rest: no two functions in swarm/, under any names, share a body of
MIN_STATEMENTS or more statements once their identifiers and strings are blinded. The stage adapters (check the
params, call the module, return its outputs by port name) are two statements and repeat by design, so they sit under
the floor. A shorter shared rule, like the two-statement draw, is held by its own one-home test in test_swarm_ports.py.
"""
from __future__ import annotations

import ast
import collections
from pathlib import Path

import pytest

SWARM = Path(__file__).resolve().parents[2] / "swarm"
MIN_STATEMENTS = 3


class _Blind(ast.NodeTransformer):
    """Every identifier and string becomes the same, wherever the syntax keeps it (a name, an argument, an attribute, a
    keyword, an except-as name, a nested def or class, an import), so a copy under other names reads as the same body.
    Numbers, operators, the statements and their order are kept: they are the body's logic. So a copy with a statement
    added, removed or moved, or a number changed, is not found: the test catches copying, not a disguise."""

    def generic_visit(self, node: ast.AST) -> ast.AST:
        for field, value in ast.iter_fields(node):
            if isinstance(value, str):
                setattr(node, field, "_")
            elif isinstance(value, list) and value and all(isinstance(item, str) for item in value):
                setattr(node, field, ["_"] * len(value))  # global and nonlocal names, a class pattern's keywords
        if isinstance(node, ast.arg):
            node.annotation = None
        return super().generic_visit(node)


def shared_bodies(sources: list[tuple[str, str]]) -> list[list[str]]:
    """Groups of two or more functions (as "where:line name") whose blinded bodies are equal, docstrings aside."""
    groups: dict[str, list[str]] = collections.defaultdict(list)
    for where, text in sources:
        for node in ast.walk(ast.parse(text)):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                body = body[1:]
            module = ast.Module(body=body, type_ignores=[])
            if sum(isinstance(part, ast.stmt) for part in ast.walk(module)) < MIN_STATEMENTS:
                continue
            blind = _Blind().visit(ast.parse(ast.unparse(module)))
            groups[ast.dump(blind)].append(f"{where}:{node.lineno} {node.name}")
    return sorted(group for group in groups.values() if len(group) > 1)


COPY_A = '''
def total_cost(steps, budget):
    """Sum the costs."""
    spent = 0
    for step in steps:
        spent += step["cost"]
    return min(spent, budget)
'''
COPY_B = '''
def _spent(records, cap):
    used = 0
    for record in records:
        used += record["price"]
    return min(used, cap)
'''


def test_a_copy_under_other_names_is_found_and_a_changed_one_is_not():
    """The control: the matcher finds a known copy, so the test below can't pass by finding nothing."""
    assert shared_bodies([("a.py", COPY_A), ("b.py", COPY_B)]) == [["a.py:2 total_cost", "b.py:2 _spent"]]
    changed = COPY_B.replace("used += ", "used -= ")  # structure, not a name: names are blinded on purpose
    assert shared_bodies([("a.py", COPY_A), ("b.py", changed)]) == []


RICH = '''
def total(steps, budget):
    global seen
    spent = 0
    for step in steps:
        spent += step.cost
    try:
        out = helper(spent, limit=budget)
    except ValueError as err:
        raise KeyError(err)
    def inner(x):
        return x
    import json
    return inner(out)
'''


@pytest.mark.parametrize("renames", [
    [("steps", "records"), ("spent", "used"), ("budget", "cap"), ("out", "res")],  # locals and arguments
    [("helper(", "other_helper(")],  # the function called
    [("step.cost", "step.price")],  # an attribute
    [("limit=budget", "ceiling=budget")],  # a keyword
    [("as err", "as problem"), ("KeyError(err)", "KeyError(problem)")],  # an except-as name
    [("def inner(", "def nested("), ("return inner(out)", "return nested(out)")],  # a nested function
    [("import json", "import csv")],  # an import
    [("global seen", "global noted")],  # a global (the syntax keeps it as a list of names)
    [("def inner(x):", "def inner(x: int):")],  # an annotation, which is not logic
], ids=["locals", "call", "attribute", "keyword", "except-as", "nested-def", "import", "global", "annotation"])
def test_a_rename_anywhere_in_a_body_still_reads_as_a_copy(renames):
    """Rio Grande asked (a0c928b1) whether renaming things inside a body games the test: every identifier is
    blinded, wherever the syntax keeps it (found 2026-12-10: attributes, keywords, except-as names, nested defs
    and imports were not)."""
    copy = RICH.replace("def total(", "def other(")
    for old, new in renames:
        copy = copy.replace(old, new)
    assert shared_bodies([("a.py", RICH), ("b.py", copy)]) == [["a.py:2 total", "b.py:2 other"]]


def test_the_floor_is_three_statements_so_the_two_statement_adapters_sit_under_it():
    three = "def a(x):\n    y = x\n    z = y\n    return z\n"
    two = "def a(x):\n    y = x\n    return y\n"
    assert shared_bodies([("a.py", three), ("b.py", three.replace("def a(", "def b("))]) == [["a.py:1 a", "b.py:1 b"]]
    assert shared_bodies([("a.py", two), ("b.py", two.replace("def a(", "def b("))]) == []


def test_no_two_functions_in_swarm_share_a_body():
    sources = [(str(path.relative_to(SWARM)), path.read_text(encoding="utf-8")) for path in sorted(SWARM.rglob("*.py"))]
    assert len(sources) > 20  # the package is there to be read (26 files on 2026-12-10)
    assert shared_bodies(sources) == []
