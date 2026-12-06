from __future__ import annotations

from pathlib import Path

from traceforge.synthesis.contract_architect import read_baseline_snippet
from traceforge.synthesis.gemini_provider import LLMProvider
from traceforge.synthesis.schemas import ArchetypeId, TestSuiteArtifact

_SYSTEM_PROMPT = """You are Role 2: Isolated Behavioral Test Writer for TraceForge.
You receive ONLY the API contract and baseline source snippet. You NEVER see solve.sh or instruction.md.

Rules:
1. Return ONLY JSON matching keys: test_outputs_py, test_count, summary.
2. Write 3-5 thorough behavioral pytest tests (using CliRunner for CLI behavior) covering normal behavior, boundary/edge cases, and error/exception paths so code mutations fail.
3. CRITICAL: Every test function MUST test ONLY the NEW/EXTENDED behavior specified in `api_contract`, so that ALL tests FAIL on the unpatched baseline (nop = 0.0) and ALL tests PASS once implemented (oracle = 1.0). Do NOT include tests that already pass on the unpatched baseline.
4. Explicitly FORBID reading /app source files, regex/grep on source code, inspect.getsource, or ast.parse.
5. Ensure `test_outputs_py` is valid Python with standard imports from the target package.
"""


def write_isolated_tests(
    provider: LLMProvider,
    *,
    archetype: ArchetypeId,
    target_file: str,
    symbol_name: str,
    api_contract: str,
    repo_path: Path,
    line_number: int = 1,
    seed: int = 42,
) -> TestSuiteArtifact:
    """Call 2: Generate behavioral pytest suite from ONLY api_contract + baseline source."""
    snippet = read_baseline_snippet(repo_path, target_file, line_number)
    user_prompt = (
        f"Archetype: {archetype}\n"
        f"Target File: {target_file}\n"
        f"Symbol: {symbol_name}\n\n"
        f"API Contract:\n{api_contract}\n\n"
        f"Baseline Source Snippet:\n```python\n{snippet}\n```"
    )
    return provider.generate_structured(
        system_prompt=_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=TestSuiteArtifact,
        seed=seed,
    )
