from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel

from traceforge.repo.baseline import BaselineReport, extract_failing_nodeids, parse_pytest_summary
from traceforge.utils.logging import get_logger
from traceforge.utils.subprocess import run_command
from traceforge.verification.harbor_adapter import StatusType

logger = get_logger(__name__)


class RegressionGateResult(BaseModel):
    """Gate 3 result comparing post-solve.sh pytest failures against recorded baseline."""

    status: StatusType
    passed: int = 0
    failed: int = 0
    errors: int = 0
    new_failures: list[str] = []
    detail: str = ""


def run_regression_gate(
    task_dir: Path,
    *,
    base_image: str,
    baseline: BaselineReport,
    timeout_sec: int = 300,
) -> RegressionGateResult:
    """Apply solve.sh inside an ephemeral --network none container and run full pytest."""
    sol_dir = (task_dir / "solution").resolve()
    res = run_command(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--memory",
            "2g",
            "--cpus",
            "1",
            "-v",
            f"{sol_dir}:/sol:ro",
            base_image,
            "bash",
            "-c",
            "bash /sol/solve.sh && pytest -q --tb=no",
        ],
        timeout_sec=timeout_sec,
        check=False,
    )
    combined = f"{res.stdout}\n{res.stderr}".strip()
    parsed = parse_pytest_summary(combined)
    current_failures = extract_failing_nodeids(combined)
    baseline_set = set(baseline.failing_nodeids)
    new_failures = [f for f in current_failures if f not in baseline_set]

    errors = int(parsed["errors"] or 0)
    passed_gate = (len(new_failures) == 0) and (errors == 0) and (not res.timed_out)
    # If solve.sh itself failed before pytest ran, passed count will be 0 and returncode != 0
    if int(parsed["passed"] or 0) == 0 and res.returncode != 0:
        passed_gate = False

    return RegressionGateResult(
        status="PASS" if passed_gate else "FAIL",
        passed=int(parsed["passed"] or 0),
        failed=int(parsed["failed"] or 0),
        errors=errors,
        new_failures=new_failures,
        detail=(
            "Zero new regressions"
            if passed_gate
            else f"New failures: {new_failures[:5]} (rc={res.returncode})"
        ),
    )
