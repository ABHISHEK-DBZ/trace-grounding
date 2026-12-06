from __future__ import annotations

import json
from pathlib import Path

from config.settings import Settings
from traceforge.evaluation.discrimination import DiscriminationMatrixResult, MatrixCell
from traceforge.orchestrator import run_pipeline
from traceforge.repo.baseline import BaselineReport
from traceforge.reporting.metrics import compute_survival_funnel
from traceforge.reporting.report import ValidationReport, export_reports
from traceforge.verification.gate_runner import GateVerificationReport
from traceforge.verification.harbor_adapter import TrialOutcome


def test_survival_funnel_and_report_export(tmp_path: Path) -> None:
    baseline = BaselineReport(
        repo_name="click",
        commit_sha="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        image_tag="click-base:cf19179",
        returncode=0,
        passed=2410,
        failed=24,
        recorded_at="2026-12-06T00:00:00Z",
    )
    g_pass = GateVerificationReport(
        task_id="t1",
        overall_status="PASS",
        gate_1_nop=TrialOutcome(agent="nop", trial_name="n1", status="PASS", reward=0.0, returncode=0),
        gate_2_oracle=TrialOutcome(agent="oracle", trial_name="o1", status="PASS", reward=1.0, returncode=0),
    )
    funnel = compute_survival_funnel(
        generated_count=1,
        audited_count=1,
        novel_count=1,
        gate_reports=[g_pass],
    )
    assert funnel.passed == 1
    assert funnel.gate_1_nop == 1

    matrix = DiscriminationMatrixResult(
        task_ids=["t1"],
        matrix=[[1]],
        cells=[
            MatrixCell(
                solution_task_id="t1",
                verifier_task_id="t1",
                passed=1,
                classification="DIAGONAL_PASS",
                explanation="Pass",
            )
        ],
        diagonal_pass_rate=1.0,
        off_diagonal_independence_rate=1.0,
    )
    rep = ValidationReport(
        run_id="run_test",
        status="PASS",
        repo_name="click",
        repo_url="https://github.com/pallets/click.git",
        commit_sha="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        base_image="click-base:cf19179",
        generator_model="mock",
        prompt_version="v1.0.0",
        schema_version="v1.0.0",
        baseline=baseline,
        funnel=funnel,
        tasks=[g_pass],
        discrimination=matrix,
    )
    paths = export_reports(rep, tmp_path)
    assert paths["json"].is_file()
    assert paths["markdown"].is_file()
    assert paths["csv"].is_file()
    loaded = json.loads(paths["json"].read_text(encoding="utf-8"))
    assert loaded["run_id"] == "run_test"
    assert "N x N Cross-Task Discrimination Matrix" in paths["markdown"].read_text(encoding="utf-8")


def test_orchestrator_reports_blocked_without_gemini_key(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    settings = Settings(
        target_repos_dir=Path("target_repos").resolve(),
        generated_tasks_dir=tmp_path / "gen",
        artifacts_dir=Path("artifacts").resolve(),
        reports_dir=tmp_path / "reports",
        logs_dir=tmp_path / "logs",
        gemini_api_key=None,
    )
    rep = run_pipeline(
        repo="target_repos/click",
        commit="cf19179",
        count=1,
        output_dir=tmp_path / "gen",
        skip_frontier=True,
        resume=True,
        settings=settings,
    )
    assert rep.status == "BLOCKED"
    assert (tmp_path / "reports" / "validation_report.json").is_file()
