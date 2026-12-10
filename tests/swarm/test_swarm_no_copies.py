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

SWARM = Path(__file__).resolve().parents[2] / "swarm"
MIN_STATEMENTS = 3


class _Blind(ast.NodeTransformer):
    """Every name, argument and string becomes the same, so a copy under other names reads as the same body."""

    def visit_Name(self, node: ast.Name) -> ast.AST:
        return ast.copy_location(ast.Name(id="_", ctx=node.ctx), node)

    def visit_arg(self, node: ast.arg) -> ast.AST:
        node.arg, node.annotation = "_", None
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        return ast.copy_location(ast.Constant(value="S" if isinstance(node.value, str) else node.value), node)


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


def test_no_two_functions_in_swarm_share_a_body():
    sources = [(str(path.relative_to(SWARM)), path.read_text(encoding="utf-8")) for path in sorted(SWARM.rglob("*.py"))]
    assert len(sources) > 20  # the package is there to be read (26 files on 2026-12-10)
    assert shared_bodies(sources) == []
