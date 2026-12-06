from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from traceforge.utils.subprocess import run_command
from traceforge.verification.harbor_adapter import StatusType


class FrontierCalibrationResult(BaseModel):
    """Gate 6 empirical frontier solve-rate calibration result."""

    status: StatusType
    agent: str = "terminus-2"
    model: Optional[str] = None
    k: int = 3
    solve_rate: Optional[float] = None
    min_rate: float = 0.0
    max_rate: float = 0.70
    detail: str = ""


def run_frontier_calibration(
    task_dir: Path,
    *,
    jobs_dir: Path,
    model: Optional[str] = None,
    k: int = 3,
    skip_frontier: bool = False,
    min_rate: float = 0.0,
    max_rate: float = 0.70,
    timeout_sec: int = 600,
) -> FrontierCalibrationResult:
    """Run Gate 6 frontier calibration via `harbor run`, or return NOT_RUN / BLOCKED."""
    if skip_frontier:
        return FrontierCalibrationResult(
            status="NOT_RUN",
            model=model,
            k=k,
            min_rate=min_rate,
            max_rate=max_rate,
            detail="Skipped via --skip-frontier",
        )

    has_agent_creds = any(
        os.environ.get(var)
        for var in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY")
    )
    if not has_agent_creds or not model:
        return FrontierCalibrationResult(
            status="BLOCKED",
            model=model,
            k=k,
            min_rate=min_rate,
            max_rate=max_rate,
            detail="Frontier model or agent API credentials not configured",
        )

    jobs_dir.mkdir(parents=True, exist_ok=True)
    res = run_command(
        [
            "harbor",
            "run",
            "-p",
            str(task_dir.resolve()),
            "-a",
            "terminus-2",
            "-m",
            model,
            "-k",
            str(k),
            "--jobs-dir",
            str(jobs_dir.resolve()),
        ],
        timeout_sec=timeout_sec,
        check=False,
    )
    if not res.ok:
        return FrontierCalibrationResult(
            status="FAIL",
            model=model,
            k=k,
            min_rate=min_rate,
            max_rate=max_rate,
            detail=f"harbor run failed (rc={res.returncode}): {res.stderr[-300:]}",
        )

    # Inspect latest job summary if available
    reward_files = list(jobs_dir.rglob("reward.txt"))
    if not reward_files:
        return FrontierCalibrationResult(
            status="FAIL",
            model=model,
            k=k,
            min_rate=min_rate,
            max_rate=max_rate,
            detail="No reward.txt files produced by harbor run",
        )

    rewards = []
    for rf in reward_files[-k:]:
        try:
            rewards.append(float(rf.read_text(encoding="utf-8").strip()))
        except ValueError:
            rewards.append(0.0)
    solve_rate = round(sum(rewards) / len(rewards), 4) if rewards else 0.0
    in_band = (solve_rate > min_rate) and (solve_rate <= max_rate)
    return FrontierCalibrationResult(
        status="PASS" if in_band else "FAIL",
        model=model,
        k=k,
        solve_rate=solve_rate,
        min_rate=min_rate,
        max_rate=max_rate,
        detail=f"solve_rate={solve_rate:.0%} across {len(rewards)} trials (band >{min_rate:.0%}..{max_rate:.0%})",
    )
