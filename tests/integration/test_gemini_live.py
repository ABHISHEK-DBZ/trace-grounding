from __future__ import annotations

import os
from pathlib import Path

import pytest

from config.settings import Settings
from traceforge.analysis.seam_ranker import SeamCandidate
from traceforge.synthesis.contract_architect import design_contract
from traceforge.synthesis.gemini_provider import GeminiProvider


@pytest.mark.live_gemini
def test_live_gemini_contract_generation() -> None:
    if not os.environ.get("GEMINI_API_KEY"):
        pytest.skip("BLOCKED: GEMINI_API_KEY is unset; live Gemini test cannot run.")

    settings = Settings()
    click_path = settings.target_repos_dir / "click"
    provider = GeminiProvider(api_key=settings.gemini_api_key, model=settings.gemini_model)
    seam = SeamCandidate(
        file_path="src/click/types.py",
        function_name="convert",
        qualname="IntRange.convert",
        line_number=450,
        end_line=520,
        call_count=100,
        fan_out=3,
        fan_in=2,
        static_fan_out=3,
        static_fan_in=2,
        file_coverage_pct=95.0,
        callees=[],
        composite_score=20.0,
        evidence_summary="Executed 100x in Click tests",
    )
    contract = design_contract(
        provider,
        task_id="live_smoke_001",
        archetype="custom_parameter_type_coercion",
        seam=seam,
        repo_path=click_path,
    )
    assert contract.api_contract
    assert contract.instruction_md
