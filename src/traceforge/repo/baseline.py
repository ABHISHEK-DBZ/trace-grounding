from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from traceforge.repo.loader import RepoSnapshot
from traceforge.utils.logging import get_logger
from traceforge.utils.subprocess import run_command

logger = get_logger(__name__)


class BaselineReport(BaseModel):
    """Recorded baseline test execution for a pinned repository snapshot."""

    repo_name: str
    commit_sha: str
    image_tag: str
    returncode: int
    passed: int = 0
    failed: int = 0
    errors: int = 0
    skipped: int = 0
    xfailed: int = 0
    xpassed: int = 0
    duration_sec: Optional[float] = None
    failing_nodeids: list[str] = []
    recorded_at: str
    log_path: Optional[str] = None


def parse_pytest_summary(output: str) -> dict[str, int | float | None]:
    """Parse pytest summary counts from stdout/stderr without assuming fixed totals."""
    counts: dict[str, int | float | None] = {
        "passed": 0,
        "failed": 0,
        "errors": 0,
        "skipped": 0,
        "xfailed": 0,
        "xpassed": 0,
        "duration_sec": None,
    }
    for key, pattern in (
        ("passed", r"(\d+)\s+passed"),
        ("failed", r"(\d+)\s+failed"),
        ("errors", r"(\d+)\s+errors?"),
        ("skipped", r"(\d+)\s+skipped"),
        ("xfailed", r"(\d+)\s+xfailed"),
        ("xpassed", r"(\d+)\s+xpassed"),
    ):
        matches = re.findall(pattern, output)
        if matches:
            counts[key] = int(matches[-1])

    dur_matches = re.findall(r"in\s+([\d.]+)s", output)
    if dur_matches:
        counts["duration_sec"] = float(dur_matches[-1])
    return counts


def extract_failing_nodeids(output: str) -> list[str]:
    """Extract FAILED / ERROR nodeids from pytest output."""
    nodeids: list[str] = []
    for line in output.splitlines():
        m = re.match(r"^(?:FAILED|ERROR)\s+(\S+)", line.strip())
        if m:
            nodeids.append(m.group(1))
    return nodeids


def run_baseline_suite(
    snapshot: RepoSnapshot,
    image_tag: str,
    artifacts_dir: Path,
    logs_dir: Path,
    timeout_sec: int = 300,
) -> BaselineReport:
    """Run the repository's existing pytest suite inside an isolated container."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Running baseline pytest suite in container %s", image_tag)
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
            image_tag,
            "pytest",
            "-q",
            "--tb=no",
        ],
        timeout_sec=timeout_sec,
        check=False,
    )

    combined = f"{res.stdout}\n{res.stderr}".strip()
    log_file = logs_dir / f"baseline_{snapshot.repo_name}_{snapshot.short_sha}.log"
    log_file.write_text(combined, encoding="utf-8")

    parsed = parse_pytest_summary(combined)
    failing = extract_failing_nodeids(combined)

    report = BaselineReport(
        repo_name=snapshot.repo_name,
        commit_sha=snapshot.commit_sha,
        image_tag=image_tag,
        returncode=res.returncode,
        passed=int(parsed["passed"] or 0),
        failed=int(parsed["failed"] or 0),
        errors=int(parsed["errors"] or 0),
        skipped=int(parsed["skipped"] or 0),
        xfailed=int(parsed["xfailed"] or 0),
        xpassed=int(parsed["xpassed"] or 0),
        duration_sec=parsed["duration_sec"] if isinstance(parsed["duration_sec"], float) else None,
        failing_nodeids=failing,
        recorded_at=datetime.now(timezone.utc).isoformat(),
        log_path=str(log_file),
    )

    out_json = artifacts_dir / f"baseline_{snapshot.repo_name}_{snapshot.short_sha}.json"
    out_json.write_text(json.dumps(report.model_dump(), indent=2), encoding="utf-8")
    logger.info(
        "Baseline recorded (%s): passed=%d failed=%d errors=%d skipped=%d",
        out_json.name,
        report.passed,
        report.failed,
        report.errors,
        report.skipped,
    )
    return report
