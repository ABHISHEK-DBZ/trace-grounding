from __future__ import annotations

from pathlib import Path

from traceforge.evaluation.difficulty import run_frontier_calibration
from traceforge.verification.mutation import generate_ast_mutants


def test_generate_ast_mutants_prioritizes_changed_lines() -> None:
    orig = "def unchanged(a):\n    return a == 1\n"
    patched = (
        "def unchanged(a):\n"
        "    return a == 1\n\n"
        "def added(x):\n"
        "    if x % 2 != 0:\n"
        "        return False\n"
        "    return True\n"
    )
    mutants = generate_ast_mutants(orig, patched, max_mutants=6)
    assert len(mutants) >= 4
    # First mutants should target lines >= 4 (added function)
    assert all(m.line_number >= 4 for m in mutants[:3])


def test_frontier_calibration_skip_and_blocked(tmp_path: Path, monkeypatch) -> None:
    res_skip = run_frontier_calibration(tmp_path, jobs_dir=tmp_path / "jobs", skip_frontier=True)
    assert res_skip.status == "NOT_RUN"

    for var in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    res_blocked = run_frontier_calibration(tmp_path, jobs_dir=tmp_path / "jobs", skip_frontier=False)
    assert res_blocked.status == "BLOCKED"
