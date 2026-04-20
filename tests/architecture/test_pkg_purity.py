"""Enforces Principle I: pkg/ is pure domain with no web/UI dependencies."""

from __future__ import annotations

import ast
import pathlib

FORBIDDEN: frozenset[str] = frozenset(
    {
        "django",
        "apps",
        "config",
        "matplotlib",
        "tkinter",
    }
)

PKG_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent / "pkg"


def _top_level(module: str) -> str:
    return module.split(".")[0]


def test_pkg_has_no_web_or_ui_imports() -> None:
    offenders: list[str] = []
    for path in PKG_ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if _top_level(alias.name) in FORBIDDEN:
                        offenders.append(f"{path}: import {alias.name}")
            elif (
                isinstance(node, ast.ImportFrom)
                and node.module
                and _top_level(node.module) in FORBIDDEN
            ):
                offenders.append(f"{path}: from {node.module}")
    assert not offenders, "forbidden imports in pkg/:\n  " + "\n  ".join(offenders)
