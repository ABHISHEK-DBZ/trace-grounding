from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from config.settings import Settings
from traceforge.analysis.seam_ranker import SeamCandidate
from traceforge.packaging.harbor_packager import package_harbor_task
from traceforge.synthesis.schemas import (
    GenerationProvenance,
    ReferenceSolutionArtifact,
    SynthesizedTask,
    TaskContract,
    TestSuiteArtifact,
)
from traceforge.synthesis.test_auditor import audit_test_suite
from traceforge.utils.subprocess import run_command


@pytest.mark.docker
def test_mandatory_click_vertical_slice(tmp_path: Path) -> None:
    """Phase 3 Mandatory Vertical Slice: Click Seam -> Harbor Package -> Real Docker Harbor nop/oracle."""
    settings = Settings()
    seams_file = settings.artifacts_dir / "seams.json"
    assert seams_file.exists(), "Phase 1 artifacts/seams.json must exist"
    seams = [SeamCandidate(**s) for s in json.loads(seams_file.read_text(encoding="utf-8"))]
    assert len(seams) >= 1

    # Pick a real Click seam from Phase 1 runtime evidence (IntRange or Path or utils.echo)
    seam = next((s for s in seams if "types.py" in s.file_path), seams[0])

    # Build a realistic behavioral extension on Click's IntRange / types.py
    contract = TaskContract(
        task_id="click_vertical_slice_001",
        archetype="custom_parameter_type_coercion",
        target_file="src/click/types.py",
        symbol_name="EvenIntParamType",
        api_contract=(
            "Add `EvenIntParamType(ParamType)` to `click.types` (with `name = 'even_int'`). "
            "Its `convert(self, value, param, ctx)` method converts valid integer inputs that are even "
            "(value % 2 == 0) to `int`, and calls `self.fail(f'{value!r} is not an even integer.', param, ctx)` "
            "for odd integers or non-integer inputs."
        ),
        instruction_md=(
            "In `/app/src/click/types.py`, implement `EvenIntParamType(ParamType)` with `name = 'even_int'` "
            "and `convert(self, value, param, ctx)` that accepts even integers (including string representations "
            "like `'4'` or `'-2'`) and rejects odd integers or non-integers via `self.fail(...)`."
        ),
    )
    contract.contract_hash = contract.compute_hash()

    test_code = (
        "import click\n"
        "from click.testing import CliRunner\n"
        "from click.types import EvenIntParamType\n\n"
        "def test_even_int_accepts_even():\n"
        "    @click.command()\n"
        "    @click.option('--count', type=EvenIntParamType())\n"
        "    def cli(count):\n"
        "        click.echo(f'count={count}')\n\n"
        "    runner = CliRunner()\n"
        "    res = runner.invoke(cli, ['--count', '4'])\n"
        "    assert res.exit_code == 0\n"
        "    assert 'count=4' in res.output\n\n"
        "    res_neg = runner.invoke(cli, ['--count', '-2'])\n"
        "    assert res_neg.exit_code == 0\n"
        "    assert 'count=-2' in res_neg.output\n\n"
        "def test_even_int_rejects_odd_and_invalid():\n"
        "    @click.command()\n"
        "    @click.option('--count', type=EvenIntParamType())\n"
        "    def cli(count):\n"
        "        click.echo(f'count={count}')\n\n"
        "    runner = CliRunner()\n"
        "    res_odd = runner.invoke(cli, ['--count', '3'])\n"
        "    assert res_odd.exit_code != 0\n\n"
        "    res_bad = runner.invoke(cli, ['--count', 'abc'])\n"
        "    assert res_bad.exit_code != 0\n"
    )
    audit = audit_test_suite(test_code)
    assert audit.passed, f"Audit failed: {audit.violations}"

    solve_code = (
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

    task = SynthesizedTask(
        provenance=GenerationProvenance(
            repo_name="click",
            repo_url="https://github.com/pallets/click.git",
            commit_sha="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
            generator_model="vertical-slice-fixture",
            prompt_version="v1.0.0",
            schema_version="v1.0.0",
            seed=42,
            created_at="2026-12-06T00:00:00Z",
        ),
        seam=seam,
        contract=contract,
        tests=TestSuiteArtifact(test_outputs_py=test_code, test_count=2, summary="EvenInt tests"),
        solution=ReferenceSolutionArtifact(solve_sh=solve_code, summary="Adds EvenIntParamType"),
        audit=audit,
    )

    task_dir = package_harbor_task(task, output_dir=tmp_path / "tasks", base_image="click-base:cf19179")
    trials_dir = tmp_path / "trials"

    nop_res = run_command(
        [
            "harbor",
            "trials",
            "start",
            "-p",
            str(task_dir),
            "--agent",
            "nop",
            "--trials-dir",
            str(trials_dir),
            "--trial-name",
            "vs_nop",
        ],
        timeout_sec=180,
    )
    assert nop_res.ok, nop_res.stderr
    assert (trials_dir / "vs_nop" / "verifier" / "reward.txt").read_text().strip() == "0"

    oracle_res = run_command(
        [
            "harbor",
            "trials",
            "start",
            "-p",
            str(task_dir),
            "--agent",
            "oracle",
            "--trials-dir",
            str(trials_dir),
            "--trial-name",
            "vs_oracle",
        ],
        timeout_sec=180,
    )
    assert oracle_res.ok, oracle_res.stderr
    assert (trials_dir / "vs_oracle" / "verifier" / "reward.txt").read_text().strip() == "1"
