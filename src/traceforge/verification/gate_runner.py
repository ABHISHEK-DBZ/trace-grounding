from __future__ import annotations

from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from traceforge.evaluation.difficulty import FrontierCalibrationResult, run_frontier_calibration
from traceforge.repo.baseline import BaselineReport
from traceforge.verification.harbor_adapter import StatusType, TrialOutcome, run_harbor_trial
from traceforge.verification.mutation import MutationGateResult, run_mutation_gate
from traceforge.verification.regression import RegressionGateResult, run_regression_gate
from traceforge.verification.stability import StabilityGateResult, run_stability_gate


class GateVerificationReport(BaseModel):
    """Complete 6-gate adversarial verification report for one task."""

    task_id: str
    overall_status: StatusType
    failed_gate: Optional[str] = None
    gate_1_nop: Optional[TrialOutcome] = None
    gate_2_oracle: Optional[TrialOutcome] = None
    gate_3_regression: Optional[RegressionGateResult] = None
    gate_4_stability: Optional[StabilityGateResult] = None
    gate_5_mutation: Optional[MutationGateResult] = None
    gate_6_frontier: Optional[FrontierCalibrationResult] = None


def verify_task_six_gates(
    task_dir: Path,
    *,
    task_id: str,
    base_image: str,
    repo_path: Path,
    target_file: str,
    baseline: BaselineReport,
    trials_dir: Path,
    jobs_dir: Path,
    skip_frontier: bool = True,
    frontier_model: Optional[str] = None,
    mutation_threshold: float = 0.80,
) -> GateVerificationReport:
    """Run Gates 1-6 sequentially, halting immediately on FAIL."""
    # Gate 1: RED (nop must score 0.0)
    g1 = run_harbor_trial(
        task_dir,
        agent="nop",
        trials_dir=trials_dir,
        trial_name=f"{task_id}_g1_nop",
    )
    if g1.reward != 0.0:
        g1.status = "FAIL"
        return GateVerificationReport(
            task_id=task_id,
            overall_status="FAIL",
            failed_gate="gate_1_nop",
            gate_1_nop=g1,
        )
    g1.status = "PASS"

    # Gate 2: GREEN (oracle must score 1.0)
    g2 = run_harbor_trial(
        task_dir,
        agent="oracle",
        trials_dir=trials_dir,
        trial_name=f"{task_id}_g2_oracle",
    )
    if g2.reward != 1.0:
        g2.status = "FAIL"
        return GateVerificationReport(
            task_id=task_id,
            overall_status="FAIL",
            failed_gate="gate_2_oracle",
            gate_1_nop=g1,
            gate_2_oracle=g2,
        )
    g2.status = "PASS"

    # Gate 3: REGRESSION
    g3 = run_regression_gate(task_dir, base_image=base_image, baseline=baseline)
    if g3.status != "PASS":
        return GateVerificationReport(
            task_id=task_id,
            overall_status="FAIL",
            failed_gate="gate_3_regression",
            gate_1_nop=g1,
            gate_2_oracle=g2,
            gate_3_regression=g3,
        )

    # Gate 4: STABILITY (3 consecutive oracle passes)
    g4 = run_stability_gate(task_dir, trials_dir=trials_dir, task_id=task_id, runs=3)
    if g4.status != "PASS":
        return GateVerificationReport(
            task_id=task_id,
            overall_status="FAIL",
            failed_gate="gate_4_stability",
            gate_1_nop=g1,
            gate_2_oracle=g2,
            gate_3_regression=g3,
            gate_4_stability=g4,
        )

    # Gate 5: AST MUTATION (>= 80% kill rate)
    g5 = run_mutation_gate(
        task_dir,
        base_image=base_image,
        repo_path=repo_path,
        target_file=target_file,
        threshold=mutation_threshold,
    )
    if g5.status != "PASS":
        return GateVerificationReport(
            task_id=task_id,
            overall_status="FAIL",
            failed_gate="gate_5_mutation",
            gate_1_nop=g1,
            gate_2_oracle=g2,
            gate_3_regression=g3,
            gate_4_stability=g4,
            gate_5_mutation=g5,
        )

    # Gate 6: FRONTIER CALIBRATION (NOT_RUN if skipped, BLOCKED if unconfigured)
    g6 = run_frontier_calibration(
        task_dir,
        jobs_dir=jobs_dir,
        model=frontier_model,
        skip_frontier=skip_frontier,
    )
    if g6.status == "FAIL":
        return GateVerificationReport(
            task_id=task_id,
            overall_status="FAIL",
            failed_gate="gate_6_frontier",
            gate_1_nop=g1,
            gate_2_oracle=g2,
            gate_3_regression=g3,
            gate_4_stability=g4,
            gate_5_mutation=g5,
            gate_6_frontier=g6,
        )

    return GateVerificationReport(
        task_id=task_id,
        overall_status="PASS",
        gate_1_nop=g1,
        gate_2_oracle=g2,
        gate_3_regression=g3,
        gate_4_stability=g4,
        gate_5_mutation=g5,
        gate_6_frontier=g6,
    )
