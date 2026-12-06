from __future__ import annotations

from collections import defaultdict

from pydantic import BaseModel

from traceforge.analysis.ast_index import FunctionSymbol
from traceforge.analysis.runtime_profiler import RuntimeTraceResult


class FileCoverageSummary(BaseModel):
    """Function-level execution coverage summary per source file."""

    file_path: str
    total_public_symbols: int
    executed_symbols: int
    coverage_pct: float


def compute_coverage_summary(
    symbols: list[FunctionSymbol],
    trace: RuntimeTraceResult,
) -> dict[str, FileCoverageSummary]:
    """Compute per-file public symbol execution coverage from runtime trace evidence."""
    by_file_total: dict[str, set[str]] = defaultdict(set)
    for sym in symbols:
        by_file_total[sym.file_path].add(sym.symbol_name)

    by_file_executed: dict[str, set[str]] = defaultdict(set)
    for node in trace.nodes.values():
        if node.call_count > 0:
            by_file_executed[node.file_path].add(node.function_name)

    summaries: dict[str, FileCoverageSummary] = {}
    for file_path, total_names in sorted(by_file_total.items()):
        executed_names = by_file_executed.get(file_path, set()) & total_names
        total_cnt = len(total_names)
        exec_cnt = len(executed_names)
        pct = round((exec_cnt / total_cnt) * 100.0, 2) if total_cnt > 0 else 0.0
        summaries[file_path] = FileCoverageSummary(
            file_path=file_path,
            total_public_symbols=total_cnt,
            executed_symbols=exec_cnt,
            coverage_pct=pct,
        )
    return summaries
