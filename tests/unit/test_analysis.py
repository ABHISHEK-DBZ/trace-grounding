from __future__ import annotations

import json
import sys
from pathlib import Path

from traceforge.analysis.ast_index import build_ast_index
from traceforge.analysis.coverage_analyzer import compute_coverage_summary
from traceforge.analysis.dependency_graph import build_dependency_graph
from traceforge.analysis.runtime_profiler import run_runtime_profiler
from traceforge.analysis.seam_ranker import rank_seams, save_seams


def test_analysis_pipeline_on_synthetic_repo(tmp_path: Path) -> None:
    pkg = tmp_path / "mypkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core.py").write_text(
        "def helper(x: int) -> int:\n"
        "    return x + 1\n\n"
        "def _private(x: int) -> int:\n"
        "    return x * 2\n\n"
        "def entry(x: int) -> int:\n"
        "    return helper(x) + _private(x)\n",
        encoding="utf-8",
    )
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_core.py").write_text(
        "from mypkg.core import entry\n\n"
        "def test_entry():\n"
        "    assert entry(3) == 10\n",
        encoding="utf-8",
    )

    symbols = build_ast_index(tmp_path)
    names = {s.symbol_name for s in symbols}
    assert "entry" in names
    assert "helper" in names
    assert "_private" not in names
    assert "test_entry" not in names

    deps = build_dependency_graph(symbols)
    assert deps["mypkg/core.py::entry"].static_fan_out >= 1

    trace = run_runtime_profiler(
        tmp_path,
        python_executable=sys.executable,
        test_subdir="tests",
        timeout_sec=60,
    )
    assert trace.total_traced_calls >= 2
    assert "mypkg/core.py::entry" in trace.nodes
    assert trace.nodes["mypkg/core.py::entry"].fan_out >= 1
    assert "mypkg/core.py::helper" in trace.nodes["mypkg/core.py::entry"].callees

    cov = compute_coverage_summary(symbols, trace)
    assert cov["mypkg/core.py"].coverage_pct == 100.0

    seams = rank_seams(symbols, deps, trace, cov, max_seams=10)
    assert len(seams) >= 1
    assert seams[0].function_name == "entry"
    assert seams[0].composite_score > 0

    out = tmp_path / "seams.json"
    save_seams(seams, out)
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert len(loaded) == len(seams)
