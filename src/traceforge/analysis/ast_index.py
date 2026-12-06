from __future__ import annotations

import ast
from pathlib import Path

from pydantic import BaseModel


class FunctionSymbol(BaseModel):
    """Static AST metadata for a public function or method."""

    file_path: str
    symbol_name: str
    qualname: str
    line_number: int
    end_line: int
    arg_names: list[str]
    docstring: str | None = None
    is_method: bool = False
    calls: list[str] = []


def _is_excluded_path(rel_path: Path) -> bool:
    parts = rel_path.parts
    if any(p.startswith(".") or p in ("tests", "test", "__pycache__", "build", "dist", "docs", "examples") for p in parts):
        return True
    if rel_path.name.startswith("test_") or rel_path.name == "conftest.py":
        return True
    return False


def _extract_calls(node: ast.AST) -> list[str]:
    calls: list[str] = []
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            if isinstance(child.func, ast.Name):
                calls.append(child.func.id)
            elif isinstance(child.func, ast.Attribute):
                calls.append(child.func.attr)
    return sorted(set(calls))


def build_ast_index(repo_path: Path) -> list[FunctionSymbol]:
    """Parse Python source files in `repo_path` and extract public functions/methods."""
    root = repo_path.resolve()
    symbols: list[FunctionSymbol] = []

    for py_file in sorted(root.rglob("*.py")):
        rel = py_file.relative_to(root)
        if _is_excluded_path(rel):
            continue
        try:
            source = py_file.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source, filename=rel.as_posix())
        except SyntaxError:
            continue

        rel_posix = rel.as_posix()
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("_"):
                    continue
                symbols.append(
                    FunctionSymbol(
                        file_path=rel_posix,
                        symbol_name=node.name,
                        qualname=node.name,
                        line_number=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno) or node.lineno,
                        arg_names=[a.arg for a in node.args.args],
                        docstring=ast.get_docstring(node),
                        is_method=False,
                        calls=_extract_calls(node),
                    )
                )
            elif isinstance(node, ast.ClassDef):
                if node.name.startswith("_"):
                    continue
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if item.name.startswith("_"):
                            continue
                        symbols.append(
                            FunctionSymbol(
                                file_path=rel_posix,
                                symbol_name=item.name,
                                qualname=f"{node.name}.{item.name}",
                                line_number=item.lineno,
                                end_line=getattr(item, "end_lineno", item.lineno) or item.lineno,
                                arg_names=[a.arg for a in item.args.args],
                                docstring=ast.get_docstring(item),
                                is_method=True,
                                calls=_extract_calls(item),
                            )
                        )
    return symbols
