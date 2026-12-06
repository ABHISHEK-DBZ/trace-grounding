from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from dashboard import create_app


def test_dashboard_empty_state(tmp_path: Path) -> None:
    app = create_app(
        report_path=tmp_path / "missing_report.json",
        tasks_dir=tmp_path / "missing_tasks",
    )
    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert client.get("/").status_code == 200
    assert client.get("/api/report").json() == {}
    assert client.get("/api/tasks").json() == []


def test_dashboard_with_real_report_and_task(tmp_path: Path) -> None:
    rep_file = tmp_path / "validation_report.json"
    rep_file.write_text(
        json.dumps(
            {
                "run_id": "run_123",
                "status": "PASS",
                "funnel": {"generated": 1, "passed": 1},
                "tasks": [{"task_id": "click_001", "overall_status": "PASS"}],
                "discrimination": {"task_ids": ["click_001"], "matrix": [[1]]},
            }
        ),
        encoding="utf-8",
    )
    tdir = tmp_path / "tasks" / "click_001"
    (tdir / "solution").mkdir(parents=True)
    (tdir / "tests").mkdir(parents=True)
    (tdir / "instruction.md").write_text("Do X", encoding="utf-8")
    (tdir / "solution" / "solve.sh").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    (tdir / "tests" / "test_outputs.py").write_text("def test_x(): assert True\n", encoding="utf-8")
    (tdir / "evidence.json").write_text(
        json.dumps({"archetype": "cli_option_validation", "target_file": "src/click/core.py"}),
        encoding="utf-8",
    )

    app = create_app(report_path=rep_file, tasks_dir=tmp_path / "tasks")
    client = TestClient(app)

    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "click_001" in r_home.text

    r_tasks = client.get("/api/tasks")
    assert r_tasks.status_code == 200
    assert len(r_tasks.json()) == 1

    r_detail = client.get("/api/tasks/click_001")
    assert r_detail.status_code == 200
    assert r_detail.json()["instruction_md"] == "Do X"
