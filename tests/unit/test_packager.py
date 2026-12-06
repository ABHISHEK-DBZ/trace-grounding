from __future__ import annotations

import stat
import tomllib
from pathlib import Path

from traceforge.analysis.seam_ranker import SeamCandidate
from traceforge.packaging.harbor_packager import package_harbor_task
from traceforge.synthesis.schemas import (
    GenerationProvenance,
    ReferenceSolutionArtifact,
    SynthesizedTask,
    TaskContract,
    TestAuditResult,
    TestSuiteArtifact,
)


def _sample_task(task_id: str = "click_sample_001") -> SynthesizedTask:
    contract = TaskContract(
        task_id=task_id,
        archetype="cli_option_validation",
        target_file="src/click/core.py",
        symbol_name="Option",
        api_contract="Support a sample behavioral contract.",
        instruction_md="Update /app/src/click/core.py to support the sample feature.",
    )
    contract.contract_hash = contract.compute_hash()
    return SynthesizedTask(
        provenance=GenerationProvenance(
            repo_name="click",
            repo_url="https://github.com/pallets/click.git",
            commit_sha="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
            generator_model="mock-gemini",
            prompt_version="v1.0.0",
            schema_version="v1.0.0",
            seed=42,
            created_at="2026-12-06T00:00:00Z",
        ),
        seam=SeamCandidate(
            file_path="src/click/core.py",
            function_name="Option",
            qualname="Option",
            line_number=100,
            end_line=150,
            call_count=50,
            fan_out=3,
            fan_in=2,
            static_fan_out=3,
            static_fan_in=2,
            file_coverage_pct=90.0,
            callees=[],
            composite_score=20.0,
            evidence_summary="Executed 50x",
        ),
        contract=contract,
        tests=TestSuiteArtifact(
            test_outputs_py="def test_ok():\n    assert 1 == 1\n",
            test_count=1,
            summary="Sample test",
        ),
        solution=ReferenceSolutionArtifact(
            solve_sh="#!/usr/bin/env bash\nset -euo pipefail\necho ok\n",
            summary="Sample solution",
        ),
        audit=TestAuditResult(passed=True),
    )


def test_package_harbor_task_layout_and_permissions(tmp_path: Path) -> None:
    task = _sample_task()
    task_dir = package_harbor_task(
        task,
        output_dir=tmp_path,
        base_image="click-base:cf19179",
    )

    assert (task_dir / "task.toml").is_file()
    assert (task_dir / "instruction.md").is_file()
    assert (task_dir / "environment" / "Dockerfile").is_file()
    assert (task_dir / "solution" / "solve.sh").is_file()
    assert (task_dir / "tests" / "test.sh").is_file()
    assert (task_dir / "tests" / "test_outputs.py").is_file()
    assert (task_dir / "tests" / "fail_to_pass.json").is_file()
    assert (task_dir / "tests" / "pass_to_pass.json").is_file()
    assert (task_dir / "evidence.json").is_file()

    parsed = tomllib.loads((task_dir / "task.toml").read_text(encoding="utf-8"))
    assert parsed["version"] == "1.0"
    assert parsed["metadata"]["base_commit"] == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
    assert "verifier" in parsed and "agent" in parsed and "environment" in parsed

    dockerfile_txt = (task_dir / "environment" / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM click-base:cf19179" in dockerfile_txt
    assert "tests" not in dockerfile_txt
    assert "solution" not in dockerfile_txt

    test_sh = (task_dir / "tests" / "test.sh").read_text(encoding="utf-8")
    assert "/logs/verifier/reward.txt" in test_sh
    assert "\r\n" not in test_sh

    for script in (task_dir / "solution" / "solve.sh", task_dir / "tests" / "test.sh"):
        mode = script.stat().st_mode
        assert mode & stat.S_IXUSR
