from __future__ import annotations

import json
from pathlib import Path

import pytest

from config.settings import Settings
from traceforge.analysis.seam_ranker import SeamCandidate
from traceforge.packaging.harbor_packager import package_harbor_task
from traceforge.repo.baseline import BaselineReport
from traceforge.synthesis.schemas import (
    GenerationProvenance,
    ReferenceSolutionArtifact,
    SynthesizedTask,
    TaskContract,
    TestAuditResult,
    TestSuiteArtifact,
)
from traceforge.verification.gate_runner import verify_task_six_gates


def _build_click_task(task_id: str, broken_solution: bool = False) -> SynthesizedTask:
    contract = TaskContract(
        task_id=task_id,
        archetype="custom_parameter_type_coercion",
        target_file="src/click/types.py",
        symbol_name="EvenIntParamType",
        api_contract="Add EvenIntParamType(ParamType) accepting only even integers.",
        instruction_md="In /app/src/click/types.py, add EvenIntParamType(ParamType).",
    )
    contract.contract_hash = contract.compute_hash()
    test_code = (
        "import click\n"
        "from click.testing import CliRunner\n"
        "from click.types import EvenIntParamType\n\n"
        "def test_even_int_valid():\n"
        "    @click.command()\n"
        "    @click.option('--n', type=EvenIntParamType())\n"
        "    def cli(n):\n"
        "        click.echo(f'n={n}')\n"
        "    r = CliRunner()\n"
        "    res = r.invoke(cli, ['--n', '4'])\n"
        "    assert res.exit_code == 0\n"
        "    assert 'n=4' in res.output\n\n"
        "def test_even_int_zero_and_neg():\n"
        "    @click.command()\n"
        "    @click.option('--n', type=EvenIntParamType())\n"
        "    def cli(n):\n"
        "        click.echo(f'n={n}')\n"
        "    r = CliRunner()\n"
        "    assert r.invoke(cli, ['--n', '0']).exit_code == 0\n"
        "    assert r.invoke(cli, ['--n', '-2']).exit_code == 0\n\n"
        "def test_even_int_invalid():\n"
        "    @click.command()\n"
        "    @click.option('--n', type=EvenIntParamType())\n"
        "    def cli(n):\n"
        "        click.echo(f'n={n}')\n"
        "    r = CliRunner()\n"
        "    assert r.invoke(cli, ['--n', '3']).exit_code != 0\n"
        "    assert r.invoke(cli, ['--n', 'xyz']).exit_code != 0\n"
    )
    if broken_solution:
        solve_sh = "#!/usr/bin/env bash\nset -euo pipefail\necho 'no-op broken'\n"
    else:
        solve_sh = (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            "python3 - << 'EOF'\n"
            "from pathlib import Path\n"
            "p = Path('/app/src/click/types.py')\n"
            "txt = p.read_text(encoding='utf-8')\n"
            "addition = '''\n\nclass EvenIntParamType(ParamType):\n"
            "    name = \"even_int\"\n\n"
            "    def convert(self, value, param, ctx):\n"
            "        try:\n"
            "            val = int(value)\n"
            "        except (TypeError, ValueError):\n"
            "            self.fail(f\"{value!r} is not a valid integer.\", param, ctx)\n"
            "        if val % 2 != 0:\n"
            "            self.fail(f\"{value!r} is not an even integer.\", param, ctx)\n"
            "        return val\n"
            "'''\n"
            "if 'class EvenIntParamType' not in txt:\n"
            "    p.write_text(txt + addition, encoding='utf-8')\n"
            "EOF\n"
        )
    return SynthesizedTask(
        provenance=GenerationProvenance(
            repo_name="click",
            repo_url="https://github.com/pallets/click.git",
            commit_sha="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
            generator_model="fixture",
            prompt_version="v1.0.0",
            schema_version="v1.0.0",
            seed=42,
            created_at="2026-12-06T00:00:00Z",
        ),
        seam=SeamCandidate(
            file_path="src/click/types.py",
            function_name="convert",
            qualname="IntRange.convert",
            line_number=450,
            end_line=520,
            call_count=100,
            fan_out=3,
            fan_in=2,
            static_fan_out=3,
            static_fan_in=2,
            file_coverage_pct=95.0,
            callees=[],
            composite_score=20.0,
            evidence_summary="Executed 100x",
        ),
        contract=contract,
        tests=TestSuiteArtifact(test_outputs_py=test_code, test_count=3, summary="EvenInt tests"),
        solution=ReferenceSolutionArtifact(solve_sh=solve_sh, summary="Patch"),
        audit=TestAuditResult(passed=True),
    )


@pytest.mark.docker
def test_gate_runner_good_and_broken_fixtures(tmp_path: Path) -> None:
    settings = Settings()
    baseline_file = settings.artifacts_dir / "baseline_click_cf19179.json"
    assert baseline_file.exists(), "Phase 0 baseline_click_cf19179.json must exist"
    baseline = BaselineReport(**json.loads(baseline_file.read_text(encoding="utf-8")))
    click_path = settings.target_repos_dir / "click"

    # 1. Known-good task must PASS Gates 1-5 and report NOT_RUN for Gate 6
    good_task = _build_click_task("good_even_int", broken_solution=False)
    good_dir = package_harbor_task(good_task, output_dir=tmp_path / "tasks", base_image="click-base:cf19179")
    good_report = verify_task_six_gates(
        good_dir,
        task_id="good_even_int",
        base_image="click-base:cf19179",
        repo_path=click_path,
        target_file="src/click/types.py",
        baseline=baseline,
        trials_dir=tmp_path / "trials",
        jobs_dir=tmp_path / "jobs",
        skip_frontier=True,
    )
    assert good_report.overall_status == "PASS", good_report.model_dump_json(indent=2)
    assert good_report.gate_1_nop and good_report.gate_1_nop.reward == 0.0
    assert good_report.gate_2_oracle and good_report.gate_2_oracle.reward == 1.0
    assert good_report.gate_3_regression and good_report.gate_3_regression.status == "PASS"
    assert good_report.gate_4_stability and good_report.gate_4_stability.passes == 3
    assert good_report.gate_5_mutation and good_report.gate_5_mutation.kill_rate >= 0.80
    assert good_report.gate_6_frontier and good_report.gate_6_frontier.status == "NOT_RUN"

    # 2. Deliberately broken task must FAIL at Gate 2 (oracle)
    bad_task = _build_click_task("bad_even_int", broken_solution=True)
    bad_dir = package_harbor_task(bad_task, output_dir=tmp_path / "tasks", base_image="click-base:cf19179")
    bad_report = verify_task_six_gates(
        bad_dir,
        task_id="bad_even_int",
        base_image="click-base:cf19179",
        repo_path=click_path,
        target_file="src/click/types.py",
        baseline=baseline,
        trials_dir=tmp_path / "trials",
        jobs_dir=tmp_path / "jobs",
        skip_frontier=True,
    )
    assert bad_report.overall_status == "FAIL"
    assert bad_report.failed_gate == "gate_2_oracle"
