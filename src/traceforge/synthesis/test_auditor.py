from __future__ import annotations

import ast
import re

from traceforge.synthesis.schemas import TestAuditResult

_FORBIDDEN_PATTERNS: list[tuple[str, str]] = [
    (r"\binspect\.getsource\b", "Uses inspect.getsource to read implementation source"),
    (r"\bast\.parse\b", "Uses ast.parse to inspect source code instead of behavioral execution"),
    (r"\bopen\s*\([^)]*['\"]/app/", "Reads /app source file directly with open()"),
    (r"Path\s*\([^)]*['\"]/app/", "Reads /app source file directly with Path()"),
    (r"\bsubprocess\.run\b[^\n]*\bgrep\b", "Invokes grep on source files"),
]


def audit_test_suite(test_outputs_py: str) -> TestAuditResult:
    """Role 4 (Test Auditor): statically verify behavioral test hygiene without seeing solve.sh."""
    violations: list[str] = []
    checked = [name for _, name in _FORBIDDEN_PATTERNS] + [
        "valid_python_syntax",
        "has_test_functions",
        "non_trivial_assertions",
    ]

    try:
        tree = ast.parse(test_outputs_py)
    except SyntaxError as exc:
        return TestAuditResult(
            passed=False,
            violations=[f"SyntaxError in test_outputs.py: {exc}"],
            checked_patterns=checked,
        )

    for pattern, reason in _FORBIDDEN_PATTERNS:
        if re.search(pattern, test_outputs_py):
            violations.append(reason)

    test_funcs = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    ]
    if not test_funcs:
        violations.append("No pytest test_* functions found")

    assert_nodes = [node for node in ast.walk(tree) if isinstance(node, ast.Assert)]
    raises_calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute) and node.attr == "raises"
    ]
    if not assert_nodes and not raises_calls:
        violations.append("No assertions or pytest.raises checks found")

    # Reject suites where every assert is `assert True`
    if assert_nodes and all(
        isinstance(a.test, ast.Constant) and a.test.value is True for a in assert_nodes
    ) and not raises_calls:
        violations.append("Only trivial `assert True` assertions found")

    return TestAuditResult(
        passed=len(violations) == 0,
        violations=violations,
        checked_patterns=checked,
    )
