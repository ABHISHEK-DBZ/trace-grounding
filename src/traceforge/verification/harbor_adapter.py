from __future__ import annotations

from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel

from config.settings import Settings
from traceforge.utils.logging import get_logger
from traceforge.utils.subprocess import run_command

logger = get_logger(__name__)

StatusType = Literal["PASS", "FAIL", "BLOCKED", "NOT_RUN"]


class TrialOutcome(BaseModel):
    """Outcome of a single Harbor trial or official `harbor run` check."""

    agent: str
    trial_name: str
    status: StatusType
    reward: Optional[float] = None
    returncode: int
    detail: str = ""


def _default_harbor_bin() -> str:
    return Settings().harbor_bin


def run_harbor_trial(
    task_dir: Path,
    *,
    agent: str,
    trials_dir: Path,
    trial_name: str,
    harbor_bin: Optional[str] = None,
    timeout_sec: int = 300,
) -> TrialOutcome:
    """Execute `harbor run -p <task_dir> -a <agent> -k 1 -o <out_dir> --no-delete -y`."""
    hb = harbor_bin or _default_harbor_bin()
    out_dir = trials_dir / trial_name
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_command(
        [
            hb,
            "run",
            "-p",
            str(task_dir.resolve()),
            "-a",
            agent,
            "-k",
            "1",
            "-o",
            str(out_dir.resolve()),
            "--no-delete",
            "-y",
        ],
        timeout_sec=timeout_sec,
        check=False,
    )
    reward_files = sorted(out_dir.rglob("reward.txt"))
    if not reward_files:
        return TrialOutcome(
            agent=agent,
            trial_name=trial_name,
            status="FAIL",
            reward=None,
            returncode=res.returncode,
            detail=f"reward.txt missing: {res.stderr[-400:]}",
        )
    raw = reward_files[-1].read_text(encoding="utf-8").strip()
    try:
        reward = float(raw)
    except ValueError:
        return TrialOutcome(
            agent=agent,
            trial_name=trial_name,
            status="FAIL",
            reward=None,
            returncode=res.returncode,
            detail=f"Invalid reward.txt content: {raw!r}",
        )
    return TrialOutcome(
        agent=agent,
        trial_name=trial_name,
        status="PASS" if res.ok else "FAIL",
        reward=reward,
        returncode=res.returncode,
        detail=f"reward={reward}",
    )
