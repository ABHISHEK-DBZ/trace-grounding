from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from traceforge.utils.subprocess import run_command

PairClassification = Literal[
    "DIAGONAL_PASS",
    "DIAGONAL_FAIL",
    "INDEPENDENT",
    "COMPATIBLE_OVERLAP",
]


class MatrixCell(BaseModel):
    """Single cell (solution_task -> verifier_task) in the N x N matrix."""

    solution_task_id: str
    verifier_task_id: str
    passed: int  # 1 or 0
    classification: PairClassification
    explanation: str


class DiscriminationMatrixResult(BaseModel):
    """Full N x N cross-task discrimination matrix and summary."""

    task_ids: list[str]
    matrix: list[list[int]]
    cells: list[MatrixCell]
    diagonal_pass_rate: float
    off_diagonal_independence_rate: float


def run_discrimination_matrix(
    task_dirs: list[Path],
    *,
    base_image: str,
    timeout_sec: int = 120,
) -> DiscriminationMatrixResult:
    """Run every task's solve.sh against every task's test_outputs.py inside Docker."""
    task_ids = [d.name for d in task_dirs]
    n = len(task_dirs)
    matrix: list[list[int]] = [[0] * n for _ in range(n)]
    cells: list[MatrixCell] = []

    for i, sol_task in enumerate(task_dirs):
        sol_dir = (sol_task / "solution").resolve()
        for j, ver_task in enumerate(task_dirs):
            tests_dir = (ver_task / "tests").resolve()
            res = run_command(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--network",
                    "none",
                    "--memory",
                    "1g",
                    "--cpus",
                    "1",
                    "-v",
                    f"{sol_dir}:/sol:ro",
                    "-v",
                    f"{tests_dir}:/tests:ro",
                    base_image,
                    "bash",
                    "-c",
                    "bash /sol/solve.sh >/dev/null 2>&1 && pytest -q /tests/test_outputs.py",
                ],
                timeout_sec=timeout_sec,
                check=False,
            )
            passed = 1 if res.ok else 0
            matrix[i][j] = passed

            if i == j:
                cls: PairClassification = "DIAGONAL_PASS" if passed == 1 else "DIAGONAL_FAIL"
                exp = (
                    "Reference solution passes its own verifier"
                    if passed == 1
                    else f"Reference solution failed its own verifier (rc={res.returncode})"
                )
            else:
                if passed == 0:
                    cls = "INDEPENDENT"
                    exp = f"{task_ids[i]} solution does not satisfy {task_ids[j]} verifier"
                else:
                    cls = "COMPATIBLE_OVERLAP"
                    exp = (
                        f"{task_ids[i]} solution also satisfies {task_ids[j]} verifier "
                        "(compatible or overlapping behavior)"
                    )

            cells.append(
                MatrixCell(
                    solution_task_id=task_ids[i],
                    verifier_task_id=task_ids[j],
                    passed=passed,
                    classification=cls,
                    explanation=exp,
                )
            )

    diag_passes = sum(matrix[k][k] for k in range(n))
    diag_rate = round(diag_passes / n, 4) if n > 0 else 0.0

    off_total = n * (n - 1)
    off_indep = sum(1 for c in cells if c.classification == "INDEPENDENT")
    indep_rate = round(off_indep / off_total, 4) if off_total > 0 else 1.0

    return DiscriminationMatrixResult(
        task_ids=task_ids,
        matrix=matrix,
        cells=cells,
        diagonal_pass_rate=diag_rate,
        off_diagonal_independence_rate=indep_rate,
    )
