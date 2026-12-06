from __future__ import annotations

import json
import math
from pathlib import Path

from pydantic import BaseModel

from traceforge.analysis.ast_index import FunctionSymbol
from traceforge.analysis.coverage_analyzer import FileCoverageSummary
from traceforge.analysis.dependency_graph import DependencyMetrics
from traceforge.analysis.runtime_profiler import RuntimeTraceResult


class SeamCandidate(BaseModel):
    """Ranked extension seam backed by static AST and dynamic runtime evidence."""

    file_path: str
    function_name: str
    qualname: str
    line_number: int
    end_line: int
    call_count: int
    fan_out: int
    fan_in: int
    static_fan_out: int
    static_fan_in: int
    file_coverage_pct: float
    callees: list[str]
    composite_score: float
    evidence_summary: str


def rank_seams(
    symbols: list[FunctionSymbol],
    dep_metrics: dict[str, DependencyMetrics],
    trace: RuntimeTraceResult,
    coverage: dict[str, FileCoverageSummary],
    *,
    max_seams: int = 25,
) -> list[SeamCandidate]:
    """Combine static AST, dependency graph, runtime trace, and coverage into ranked seams."""
    ranked: list[SeamCandidate] = []
    seen_keys: set[str] = set()

    for sym in symbols:
        trace_key = f"{sym.file_path}::{sym.symbol_name}"
        dep_key = f"{sym.file_path}::{sym.qualname}"
        if dep_key in seen_keys:
            continue
        seen_keys.add(dep_key)

        rt = trace.nodes.get(trace_key)
        call_count = rt.call_count if rt else 0
        fan_out = rt.fan_out if rt else 0
        fan_in = rt.fan_in if rt else 0
        callees = rt.callees if rt else []

        # Require actual runtime execution evidence for top-tier seams
        if call_count == 0:
            continue

        dep = dep_metrics.get(dep_key)
        static_out = dep.static_fan_out if dep else len(sym.calls)
        static_in = dep.static_fan_in if dep else 0
        cov_pct = coverage[sym.file_path].coverage_pct if sym.file_path in coverage else 0.0

        score = round(
            (fan_out * 3.0)
            + (fan_in * 1.5)
            + (math.log1p(call_count) * 2.0)
            + (static_out * 0.5)
            + (cov_pct * 0.02),
            4,
        )

        evidence = (
            f"Executed {call_count}x during test suite; runtime fan_out={fan_out}, "
            f"fan_in={fan_in}, static_fan_out={static_out}, file_cov={cov_pct}%."
        )

        ranked.append(
            SeamCandidate(
                file_path=sym.file_path,
                function_name=sym.symbol_name,
                qualname=sym.qualname,
                line_number=sym.line_number,
                end_line=sym.end_line,
                call_count=call_count,
                fan_out=fan_out,
                fan_in=fan_in,
                static_fan_out=static_out,
                static_fan_in=static_in,
                file_coverage_pct=cov_pct,
                callees=callees,
                composite_score=score,
                evidence_summary=evidence,
            )
        )

    ranked.sort(key=lambda s: (-s.composite_score, -s.fan_out, -s.call_count, s.file_path, s.line_number))
    return ranked[:max_seams]


def save_seams(seams: list[SeamCandidate], output_path: Path) -> None:
    """Persist ranked seams to JSON."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = [s.model_dump() for s in seams]
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
