"""Enforces: every non-__init__ module under pkg/ declares __all__."""

from __future__ import annotations

import ast
import pathlib

PKG_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent / "pkg"


def test_every_module_declares_all() -> None:
    offenders: list[str] = []
    for path in PKG_ROOT.rglob("*.py"):
        if path.name == "__init__.py":
            continue
        tree = ast.parse(path.read_text())
        has_all = False
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "__all__":
                        has_all = True
        if not has_all:
            offenders.append(str(path))
    assert not offenders, "modules missing __all__:\n  " + "\n  ".join(offenders)
