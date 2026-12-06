from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel

from traceforge.evaluation.discrimination import DiscriminationMatrixResult
from traceforge.repo.baseline import BaselineReport
from traceforge.reporting.metrics import SurvivalFunnel
from traceforge.verification.gate_runner import GateVerificationReport


class ValidationReport(BaseModel):
    """Top-level TraceForge validation report persisted to JSON, Markdown, and CSV."""

    run_id: str
    status: str
    repo_name: str
    repo_url: str
    commit_sha: str
    base_image: str
    generator_model: str
    prompt_version: str
    schema_version: str
    baseline: BaselineReport
    funnel: SurvivalFunnel
    tasks: list[GateVerificationReport]
    discrimination: Optional[DiscriminationMatrixResult] = None
    notes: list[str] = []


def export_reports(report: ValidationReport, reports_dir: Path) -> dict[str, Path]:
    """Write validation_report.json, REPORT.md, and metrics.csv."""
    reports_dir.mkdir(parents=True, exist_ok=True)

    json_path = reports_dir / "validation_report.json"
    json_path.write_text(json.dumps(report.model_dump(), indent=2), encoding="utf-8")

    csv_path = reports_dir / "metrics.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            [
                "task_id",
                "overall_status",
                "failed_gate",
                "g1_nop_reward",
                "g2_oracle_reward",
                "g3_regression",
                "g4_stability_passes",
                "g5_mutation_kill_rate",
                "g6_frontier_status",
                "g6_solve_rate",
            ]
        )
        for t in report.tasks:
            writer.writerow(
                [
                    t.task_id,
                    t.overall_status,
                    t.failed_gate or "",
                    t.gate_1_nop.reward if t.gate_1_nop else "",
                    t.gate_2_oracle.reward if t.gate_2_oracle else "",
                    t.gate_3_regression.status if t.gate_3_regression else "",
                    t.gate_4_stability.passes if t.gate_4_stability else "",
                    t.gate_5_mutation.kill_rate if t.gate_5_mutation else "",
                    t.gate_6_frontier.status if t.gate_6_frontier else "",
                    t.gate_6_frontier.solve_rate if (t.gate_6_frontier and t.gate_6_frontier.solve_rate is not None) else "",
                ]
            )

    md_lines = [
        f"# TraceForge Validation Report (`{report.run_id}`)",
        "",
        f"- **Status:** `{report.status}`",
        f"- **Repository:** `{report.repo_name}` (`{report.repo_url}`)",
        f"- **Pinned Commit SHA:** `{report.commit_sha}`",
        f"- **Base Image:** `{report.base_image}`",
        f"- **Generator Model:** `{report.generator_model}` (prompt `{report.prompt_version}`, schema `{report.schema_version}`)",
        "",
        "## Baseline Suite",
        f"- Passed: `{report.baseline.passed}`, Failed: `{report.baseline.failed}`, Errors: `{report.baseline.errors}`, Skipped: `{report.baseline.skipped}`",
        "",
        "## 6-Gate Survival Funnel",
        "| Stage | Count |",
        "|---|---|",
        f"| Generated | {report.funnel.generated} |",
        f"| Audited | {report.funnel.audited} |",
        f"| Novel | {report.funnel.novel} |",
        f"| Gate 1 (nop = 0.0) | {report.funnel.gate_1_nop} |",
        f"| Gate 2 (oracle = 1.0) | {report.funnel.gate_2_oracle} |",
        f"| Gate 3 (Zero Regressions) | {report.funnel.gate_3_regression} |",
        f"| Gate 4 (3/3 Stability) | {report.funnel.gate_4_stability} |",
        f"| Gate 5 (Mutation >= 80%) | {report.funnel.gate_5_mutation} |",
        f"| Gate 6 (Frontier Checked) | {report.funnel.gate_6_frontier_checked} |",
        f"| **Passed** | **{report.funnel.passed}** |",
        "",
        "## Task Results",
        "| Task ID | Status | Failed Gate | Mutation Kill | Frontier |",
        "|---|---|---|---|---|",
    ]
    for t in report.tasks:
        mut = f"{t.gate_5_mutation.kill_rate:.0%}" if t.gate_5_mutation else "-"
        g6 = t.gate_6_frontier.status if t.gate_6_frontier else "NOT_RUN"
        md_lines.append(
            f"| `{t.task_id}` | `{t.overall_status}` | `{t.failed_gate or '-'}` | {mut} | `{g6}` |"
        )

    if report.discrimination:
        d = report.discrimination
        md_lines.extend(
            [
                "",
                "## N x N Cross-Task Discrimination Matrix",
                f"- Diagonal Pass Rate: `{d.diagonal_pass_rate:.0%}`",
                f"- Off-Diagonal Independence Rate: `{d.off_diagonal_independence_rate:.0%}`",
                "",
                "| Solution \\\\ Verifier | " + " | ".join(d.task_ids) + " |",
                "|---|" + "|".join(["---"] * len(d.task_ids)) + "|",
            ]
        )
        for idx, tid in enumerate(d.task_ids):
            row_vals = " | ".join(str(v) for v in d.matrix[idx])
            md_lines.append(f"| `{tid}` | {row_vals} |")

    if report.notes:
        md_lines.extend(["", "## Notes"] + [f"- {n}" for n in report.notes])

    md_path = reports_dir / "REPORT.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {"json": json_path, "markdown": md_path, "csv": csv_path}
