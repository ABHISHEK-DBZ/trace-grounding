from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from traceforge.analysis.seam_ranker import SeamCandidate
from traceforge.synthesis.gemini_provider import LLMProvider
from traceforge.synthesis.schemas import ArchetypeId, TaskContract
from traceforge.utils.paths import resolve_within


class _ArchitectPayload(BaseModel):
    target_file: str
    symbol_name: str
    api_contract: str = Field(min_length=20)
    instruction_md: str = Field(min_length=20)


_SYSTEM_PROMPT = """You are Role 1: Contract Architect for TraceForge.
Given a ranked extension seam and its baseline source snippet, design a realistic, self-contained FEATURE-DEVELOPMENT task (NOT a bug fix) for the target repository.

Rules:
1. Return ONLY JSON matching keys: target_file, symbol_name, api_contract, instruction_md.
2. `target_file` must be the relative path inside `/app` (e.g., `src/click/core.py`).
3. The feature MUST be additive or opt-in (e.g., new parameter with safe default, new ParamType subclass, new Context helper/lifecycle hook, or new opt-in exception/exit-code behavior) so all existing repository tests continue to pass without regression.
4. `api_contract` must specify exact public APIs, class/function names, parameter names, defaults, return values, exceptions, and edge cases.
5. `instruction_md` must be outcome-only, referencing `/app/<target_file>` paths and exact public API signatures, with ZERO line numbers, ZERO test hints, and ZERO implementation spoilers.
"""


def read_baseline_snippet(repo_path: Path, rel_file: str, line_number: int, context_lines: int = 120) -> str:
    """Safely read a bounded source snippet, including enclosing class & __init__ if applicable."""
    full_path = resolve_within(repo_path, rel_file)
    lines = full_path.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) <= 260:
        return "\n".join(lines)

    start = max(0, line_number - 80)
    end = min(len(lines), line_number + context_lines)

    # Search backwards for enclosing `class ` definition so __init__ signature is visible
    class_header: list[str] = []
    for i in range(start, -1, -1):
        if lines[i].startswith("class "):
            if i < start:
                class_header = lines[i : min(i + 45, start)] + ["# ... (class body continues) ..."]
            break

    snippet_lines = class_header + lines[start:end]
    return "\n".join(snippet_lines)


def design_contract(
    provider: LLMProvider,
    *,
    task_id: str,
    archetype: ArchetypeId,
    seam: SeamCandidate,
    repo_path: Path,
    seed: int = 42,
) -> TaskContract:
    """Call 1: Synthesize a frozen TaskContract from seam evidence + baseline source."""
    snippet = read_baseline_snippet(repo_path, seam.file_path, seam.line_number)
    user_prompt = (
        f"Archetype: {archetype}\n"
        f"Target File: {seam.file_path}\n"
        f"Symbol: {seam.qualname}\n"
        f"Runtime Evidence: {seam.evidence_summary}\n\n"
        f"Baseline Source Snippet:\n```python\n{snippet}\n```"
    )
    payload = provider.generate_structured(
        system_prompt=_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=_ArchitectPayload,
        seed=seed,
    )
    contract = TaskContract(
        task_id=task_id,
        archetype=archetype,
        target_file=payload.target_file.lstrip("/"),
        symbol_name=payload.symbol_name,
        api_contract=payload.api_contract,
        instruction_md=payload.instruction_md,
    )
    contract.contract_hash = contract.compute_hash()
    return contract
