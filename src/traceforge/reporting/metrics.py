from __future__ import annotations

from pydantic import BaseModel

from traceforge.verification.gate_runner import GateVerificationReport


class SurvivalFunnel(BaseModel):
    """6-Gate Survival Funnel counts."""

    generated: int = 0
    audited: int = 0
    novel: int = 0
    gate_1_nop: int = 0
    gate_2_oracle: int = 0
    gate_3_regression: int = 0
    gate_4_stability: int = 0
    gate_5_mutation: int = 0
    gate_6_frontier_checked: int = 0
    passed: int = 0


def compute_survival_funnel(
    *,
    generated_count: int,
    audited_count: int,
    novel_count: int,
    gate_reports: list[GateVerificationReport],
) -> SurvivalFunnel:
    """Compute exact survival counts across all 6 gates."""
    funnel = SurvivalFunnel(
        generated=generated_count,
        audited=audited_count,
        novel=novel_count,
    )
    for r in gate_reports:
        if r.gate_1_nop and r.gate_1_nop.status == "PASS":
            funnel.gate_1_nop += 1
        if r.gate_2_oracle and r.gate_2_oracle.status == "PASS":
            funnel.gate_2_oracle += 1
        if r.gate_3_regression and r.gate_3_regression.status == "PASS":
            funnel.gate_3_regression += 1
        if r.gate_4_stability and r.gate_4_stability.status == "PASS":
            funnel.gate_4_stability += 1
        if r.gate_5_mutation and r.gate_5_mutation.status == "PASS":
            funnel.gate_5_mutation += 1
        if r.gate_6_frontier and r.gate_6_frontier.status in ("PASS", "FAIL"):
            funnel.gate_6_frontier_checked += 1
        if r.overall_status == "PASS":
            funnel.passed += 1
    return funnel
