from __future__ import annotations

from pathlib import Path

from traceforge.synthesis.contract_architect import read_baseline_snippet
from traceforge.synthesis.gemini_provider import LLMProvider
from traceforge.synthesis.schemas import ReferenceSolutionArtifact

_SYSTEM_PROMPT = """You are Role 3: Isolated Reference Developer for TraceForge.
You receive ONLY instruction.md and the baseline source snippet. You NEVER see test_outputs.py.

Rules:
1. Return ONLY JSON matching keys: solve_sh, summary.
2. `solve_sh` must be a self-contained bash script starting with `#!/usr/bin/env bash` and `set -euo pipefail`.
3. It must cleanly patch `/app/<target_file>` (e.g. via `python3 - << 'EOF'`) using exact, verified string/AST edits, raising an AssertionError if the target anchor is missing, and preserving all existing repository behavior.
"""


def write_isolated_solution(
    provider: LLMProvider,
    *,
    target_file: str,
    instruction_md: str,
    repo_path: Path,
    line_number: int = 1,
    seed: int = 42,
) -> ReferenceSolutionArtifact:
    """Call 3: Generate reference solve.sh from ONLY instruction_md + baseline source."""
    snippet = read_baseline_snippet(repo_path, target_file, line_number)
    user_prompt = (
        f"Target File in Container: /app/{target_file}\n\n"
        f"Task Instruction:\n{instruction_md}\n\n"
        f"Baseline Source Snippet:\n```python\n{snippet}\n```"
    )
    return provider.generate_structured(
        system_prompt=_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=ReferenceSolutionArtifact,
        seed=seed,
    )
