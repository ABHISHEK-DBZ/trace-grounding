from __future__ import annotations

from pathlib import Path

import pytest

from traceforge.analysis.seam_ranker import SeamCandidate
from traceforge.evaluation.discrimination import run_discrimination_matrix
from traceforge.packaging.harbor_packager import package_harbor_task
from traceforge.synthesis.schemas import (
    GenerationProvenance,
    ReferenceSolutionArtifact,
    SynthesizedTask,
    TaskContract,
    TestAuditResult,
    TestSuiteArtifact,
)


def _make_task(task_id: str, class_name: str, test_code: str, solve_sh: str) -> SynthesizedTask:
    contract = TaskContract(
        task_id=task_id,
        archetype="custom_parameter_type_coercion",
        target_file="src/click/types.py",
        symbol_name=class_name,
        api_contract=f"Add {class_name} to click.types.",
        instruction_md=f"Add {class_name} to /app/src/click/types.py.",
    )
    contract.contract_hash = contract.compute_hash()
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
            qualname="ParamType.convert",
            line_number=1,
            end_line=10,
            call_count=10,
            fan_out=1,
            fan_in=1,
            static_fan_out=1,
            static_fan_in=1,
            file_coverage_pct=90.0,
            callees=[],
            composite_score=10.0,
            evidence_summary="Executed 10x",
        ),
        contract=contract,
        tests=TestSuiteArtifact(test_outputs_py=test_code, test_count=1, summary="test"),
        solution=ReferenceSolutionArtifact(solve_sh=solve_sh, summary="solve"),
        audit=TestAuditResult(passed=True),
    )


@pytest.mark.docker
def test_nxn_discrimination_matrix_real_docker(tmp_path: Path) -> None:
    t1 = _make_task(
        "task_even",
        "EvenIntParamType",
        "from click.types import EvenIntParamType\ndef test_e():\n    assert EvenIntParamType().convert('4', None, None) == 4\n",
        "#!/usr/bin/env bash\nset -euo pipefail\npython3 -c \"from pathlib import Path; p=Path('/app/src/click/types.py'); p.write_text(p.read_text()+'\\nclass EvenIntParamType(ParamType):\\n    name=\\'even\\'\\n    def convert(self,v,p,c): return int(v)\\n')\"\n",
    )
    t2 = _make_task(
        "task_odd",
        "OddIntParamType",
        "from click.types import OddIntParamType\ndef test_o():\n    assert OddIntParamType().convert('3', None, None) == 3\n",
        "#!/usr/bin/env bash\nset -euo pipefail\npython3 -c \"from pathlib import Path; p=Path('/app/src/click/types.py'); p.write_text(p.read_text()+'\\nclass OddIntParamType(ParamType):\\n    name=\\'odd\\'\\n    def convert(self,v,p,c): return int(v)\\n')\"\n",
    )
    d1 = package_harbor_task(t1, output_dir=tmp_path, base_image="click-base:cf19179")
    d2 = package_harbor_task(t2, output_dir=tmp_path, base_image="click-base:cf19179")

    res = run_discrimination_matrix([d1, d2], base_image="click-base:cf19179")
    assert res.matrix == [[1, 0], [0, 1]]
    assert res.diagonal_pass_rate == 1.0
    assert res.off_diagonal_independence_rate == 1.0
