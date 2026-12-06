from __future__ import annotations

import json
from pathlib import Path

import pytest

from config.settings import Settings
from traceforge.analysis.ast_index import build_ast_index
from traceforge.analysis.coverage_analyzer import compute_coverage_summary
from traceforge.analysis.dependency_graph import build_dependency_graph
from traceforge.analysis.runtime_profiler import run_runtime_profiler
from traceforge.analysis.seam_ranker import rank_seams, save_seams


@pytest.mark.docker
def test_real_click_analysis_and_seam_discovery() -> None:
    settings = Settings()
    click_path = settings.target_repos_dir / "click"
    assert click_path.exists(), "target_repos/click must exist from Phase 0"

    symbols = build_ast_index(click_path)
    assert len(symbols) > 50
    assert all(not s.file_path.startswith("tests/") for s in symbols)
    assert all(not s.symbol_name.startswith("_") for s in symbols)

    deps = build_dependency_graph(symbols)
    trace = run_runtime_profiler(
        click_path,
        image_tag="click-base:cf19179",
        timeout_sec=180,
    )
    assert trace.total_traced_calls > 1000
    assert trace.unique_functions > 20
    for node in trace.nodes.values():
        assert node.file_path.startswith("src/click/")
        assert not node.function_name.startswith("_")
        assert (click_path / node.file_path).exists()

    cov = compute_coverage_summary(symbols, trace)
    assert any(c.coverage_pct > 0 for c in cov.values())

    seams = rank_seams(symbols, deps, trace, cov, max_seams=25)
    assert len(seams) >= 10
    for seam in seams:
        assert (click_path / seam.file_path).exists()
        assert seam.line_number >= 1
        assert seam.call_count > 0
        assert seam.evidence_summary

    seams_file = settings.artifacts_dir / "seams.json"
    save_seams(seams, seams_file)
    loaded = json.loads(seams_file.read_text(encoding="utf-8"))
    assert len(loaded) == len(seams)
