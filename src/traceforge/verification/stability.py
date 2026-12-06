from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel

from traceforge.verification.harbor_adapter import StatusType, TrialOutcome, run_harbor_trial


class StabilityGateResult(BaseModel):
    """Gate 4 result requiring N consecutive deterministic oracle passes."""

    status: StatusType
    runs: int
    passes: int
    trials: list[TrialOutcome] = []
    detail: str = ""


def run_stability_gate(
    task_dir: Path,
    *,
    trials_dir: Path,
    task_id: str,
    runs: int = 3,
    timeout_sec: int = 300,
) -> StabilityGateResult:
    """Run `runs` consecutive fresh oracle trials and require 100% passes."""
    outcomes: list[TrialOutcome] = []
    passes = 0
    for idx in range(1, runs + 1):
        outcome = run_harbor_trial(
            task_dir,
            agent="oracle",
            trials_dir=trials_dir,
            trial_name=f"{task_id}_stab_{idx}",
            timeout_sec=timeout_sec,
        )
        outcomes.append(outcome)
        if outcome.status == "PASS" and outcome.reward == 1.0:
            passes += 1

    ok = passes == runs
    return StabilityGateResult(
        status="PASS" if ok else "FAIL",
        runs=runs,
        passes=passes,
        trials=outcomes,
        detail=f"{passes}/{runs} oracle stability passes",
    )
