from __future__ import annotations

import argparse
from pathlib import Path
import sys

from traceforge.orchestrator import run_pipeline


def cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="traceforge",
        description="TraceForge: Reproducible, Evidence-Driven Coding Task Factory",
    )
    parser.add_argument("--repo", default="target_repos/click", help="Local repo path or GitHub slug/URL")
    parser.add_argument("--commit", default=None, help="Git commit SHA/ref to pin")
    parser.add_argument("--count", type=int, default=4, help="Max candidate seams to attempt")
    parser.add_argument("--target-valid", type=int, default=None, help="Stop once this many tasks pass all gates")
    parser.add_argument("--output", default="generated_tasks", help="Output directory for Harbor tasks")
    parser.add_argument("--skip-frontier", action="store_true", help="Skip Gate 6 frontier calibration (NOT_RUN)")
    parser.add_argument("--frontier-model", default=None, help="Model identifier for Gate 6 Harbor agent")
    parser.add_argument("--resume", action="store_true", help="Resume from artifacts/run_state.json")

    args = parser.parse_args(argv)
    report = run_pipeline(
        repo=args.repo,
        commit=args.commit,
        count=args.count,
        target_valid=args.target_valid,
        output_dir=Path(args.output),
        skip_frontier=args.skip_frontier,
        frontier_model=args.frontier_model,
        resume=args.resume,
    )
    print(f"TraceForge run={report.run_id} status={report.status} passed={report.funnel.passed}/{report.funnel.generated}")
    return 0 if report.status in ("PASS", "BLOCKED") else 1


if __name__ == "__main__":
    sys.exit(cli())
