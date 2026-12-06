from __future__ import annotations

from collections import defaultdict

from pydantic import BaseModel

from traceforge.analysis.ast_index import FunctionSymbol


class DependencyMetrics(BaseModel):
    """Static call-graph fan-in / fan-out metrics for a symbol."""

    qualname: str
    file_path: str
    static_fan_out: int
    static_fan_in: int


def build_dependency_graph(symbols: list[FunctionSymbol]) -> dict[str, DependencyMetrics]:
    """Compute static fan-in and fan-out across extracted symbols."""
    by_name: dict[str, list[FunctionSymbol]] = defaultdict(list)
    for sym in symbols:
        by_name[sym.symbol_name].append(sym)

    fan_in_counts: dict[str, int] = defaultdict(int)
    for sym in symbols:
        for callee_name in sym.calls:
            if callee_name in by_name:
                fan_in_counts[callee_name] += 1

    metrics: dict[str, DependencyMetrics] = {}
    for sym in symbols:
        key = f"{sym.file_path}::{sym.qualname}"
        metrics[key] = DependencyMetrics(
            qualname=sym.qualname,
            file_path=sym.file_path,
            static_fan_out=len(sym.calls),
            static_fan_in=fan_in_counts.get(sym.symbol_name, 0),
        )
    return metrics
