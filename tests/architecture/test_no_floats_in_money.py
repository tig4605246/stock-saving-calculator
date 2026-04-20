"""Enforces: pkg/finance and pkg/forecast never touch float."""

from __future__ import annotations

import ast
import pathlib

ROOTS: tuple[pathlib.Path, ...] = (
    pathlib.Path(__file__).resolve().parent.parent.parent / "pkg" / "finance",
    pathlib.Path(__file__).resolve().parent.parent.parent / "pkg" / "forecast",
)


def _is_float_call(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "float"
    )


def _is_decimal_of_str(node: ast.AST) -> bool:
    # Pattern: Decimal(str(...))  — launders a float into Decimal
    if not (
        isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Decimal"
    ):
        return False
    return any(
        isinstance(arg, ast.Call) and isinstance(arg.func, ast.Name) and arg.func.id == "str"
        for arg in node.args
    )


def _is_isinstance_float(node: ast.AST) -> bool:
    if not (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "isinstance"
    ):
        return False
    if len(node.args) != 2:
        return False
    second = node.args[1]
    if isinstance(second, ast.Name) and second.id == "float":
        return True
    if isinstance(second, ast.Tuple):
        return any(isinstance(el, ast.Name) and el.id == "float" for el in second.elts)
    return False


def test_no_float_in_money_modules() -> None:
    offenders: list[str] = []
    for root in ROOTS:
        for path in root.rglob("*.py"):
            tree = ast.parse(path.read_text())
            for node in ast.walk(tree):
                if not isinstance(node, (ast.expr, ast.stmt)):
                    continue
                if _is_float_call(node):
                    offenders.append(f"{path}:{node.lineno}: float(...) call")
                elif _is_decimal_of_str(node):
                    offenders.append(f"{path}:{node.lineno}: Decimal(str(...)) — float laundering")
                elif _is_isinstance_float(node):
                    offenders.append(f"{path}:{node.lineno}: isinstance(..., float)")
    assert not offenders, "float leaks in pkg/finance or pkg/forecast:\n  " + "\n  ".join(offenders)
