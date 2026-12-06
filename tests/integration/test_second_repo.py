from __future__ import annotations

import pytest

from config.settings import Settings
from traceforge.analysis.ast_index import build_ast_index
from traceforge.analysis.coverage_analyzer import compute_coverage_summary
from traceforge.analysis.dependency_graph import build_dependency_graph
from traceforge.analysis.runtime_profiler import run_runtime_profiler
from traceforge.analysis.seam_ranker import rank_seams
from traceforge.repo.baseline import run_baseline_suite
from traceforge.repo.loader import load_repository
from traceforge.repo.snapshot import ensure_base_image


@pytest.mark.docker
def test_second_repo_itsdangerous_repeatability() -> None:
    """Phase 7 Repeatability Proof: Run snapshot, baseline, and runtime seam discovery on pallets/itsdangerous."""
    settings = Settings()
    settings.ensure_dirs()

    snap = load_repository("pallets/itsdangerous", settings.target_repos_dir, commit="main")
    assert len(snap.commit_sha) == 40
    assert snap.repo_name == "itsdangerous"

    image_tag = ensure_base_image(snap, settings.project_root, force_rebuild=True)
    baseline = run_baseline_suite(snap, image_tag, settings.artifacts_dir, settings.logs_dir)
    assert baseline.passed > 50

    symbols = build_ast_index(snap.local_path)
    assert len(symbols) > 10
    deps = build_dependency_graph(symbols)
    trace = run_runtime_profiler(snap.local_path, image_tag=image_tag, timeout_sec=120)
    assert trace.total_traced_calls > 100
    cov = compute_coverage_summary(symbols, trace)
    seams = rank_seams(symbols, deps, trace, cov, max_seams=10)
    assert len(seams) >= 3
    assert all("itsdangerous" in s.file_path for s in seams)
