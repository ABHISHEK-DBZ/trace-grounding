from __future__ import annotations

import os
from pathlib import Path
from typing import Type

import pytest
from pydantic import BaseModel

from traceforge.analysis.seam_ranker import SeamCandidate
from traceforge.evaluation.novelty import check_novelty
from traceforge.synthesis.contract_architect import design_contract
from traceforge.synthesis.gemini_provider import (
    GeminiProvider,
    LLMProvider,
    MissingCredentialError,
    extract_json_object,
    repair_json_escapes,
    strip_markdown_fences,
)
from traceforge.synthesis.reference_developer import write_isolated_solution
from traceforge.synthesis.schemas import (
    ReferenceSolutionArtifact,
    TaskContract,
    TestSuiteArtifact,
)
from traceforge.synthesis.test_auditor import audit_test_suite
from traceforge.synthesis.test_writer import write_isolated_tests


class _MockProvider(LLMProvider):
    model_name = "mock-gemini"

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str]] = []

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[BaseModel],
        seed: int = 42,
    ):
        self.calls.append((response_model.__name__, system_prompt, user_prompt))
        if response_model.__name__ == "_ArchitectPayload":
            return response_model.model_validate(
                {
                    "target_file": "mypkg/core.py",
                    "symbol_name": "entry",
                    "api_contract": "API_CONTRACT_MARKER: entry(x, clamp=False) -> int; raises ValueError if x < 0",
                    "instruction_md": "INSTRUCTION_MARKER: Update /app/mypkg/core.py so entry supports clamp and rejects negatives.",
                }
            )
        if response_model is TestSuiteArtifact:
            return TestSuiteArtifact(
                test_outputs_py=(
                    "import pytest\n"
                    "from mypkg.core import entry\n\n"
                    "def test_clamp():\n"
                    "    assert entry(5) == 5\n\n"
                    "def test_negative():\n"
                    "    with pytest.raises(ValueError):\n"
                    "        entry(-1)\n"
                ),
                test_count=2,
                summary="Behavioral tests for entry",
            )
        if response_model is ReferenceSolutionArtifact:
            return ReferenceSolutionArtifact(
                solve_sh="#!/usr/bin/env bash\nset -euo pipefail\necho patched\n",
                summary="Patches entry",
            )
        raise AssertionError(f"Unexpected model {response_model}")


def test_missing_credential_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    provider = GeminiProvider(api_key="")
    with pytest.raises(MissingCredentialError):
        provider.validate_credentials()


def test_fence_stripping_and_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    raw = "```json\n{\"a\": 1}\n```"
    assert strip_markdown_fences(raw) == '{"a": 1}'
    assert extract_json_object("Here is JSON:\n```json\n{\"a\": 1}\n```\nDone") == '{"a": 1}'
    repaired = repair_json_escapes(r'{"code": "re.match(\d+, x)"}')
    assert repaired == r'{"code": "re.match(\\d+, x)"}'

    provider = GeminiProvider(api_key="AIzaFakeKeyForUnitTestOnly12345", max_retries=2)
    responses = iter(["not json", '```json\n{"test_outputs_py": "def test_x():\\n    assert 1 == 1\\n", "test_count": 1, "summary": "ok"}\n```'])
    monkeypatch.setattr(provider, "_call_api", lambda s, u, m, seed: next(responses))
    res = provider.generate_structured(
        system_prompt="sys",
        user_prompt="usr",
        response_model=TestSuiteArtifact,
    )
    assert res.test_count == 1


def test_three_role_context_isolation(tmp_path: Path) -> None:
    (tmp_path / "mypkg").mkdir()
    (tmp_path / "mypkg" / "core.py").write_text("def entry(x: int) -> int:\n    return x\n", encoding="utf-8")
    seam = SeamCandidate(
        file_path="mypkg/core.py",
        function_name="entry",
        qualname="entry",
        line_number=1,
        end_line=2,
        call_count=10,
        fan_out=2,
        fan_in=1,
        static_fan_out=2,
        static_fan_in=1,
        file_coverage_pct=100.0,
        callees=[],
        composite_score=10.0,
        evidence_summary="Executed 10x",
    )

    provider = _MockProvider()
    contract = design_contract(
        provider,
        task_id="task_001",
        archetype="cli_option_validation",
        seam=seam,
        repo_path=tmp_path,
    )
    assert contract.contract_hash

    tests = write_isolated_tests(
        provider,
        archetype=contract.archetype,
        target_file=contract.target_file,
        symbol_name=contract.symbol_name,
        api_contract=contract.api_contract,
        repo_path=tmp_path,
    )
    sol = write_isolated_solution(
        provider,
        target_file=contract.target_file,
        instruction_md=contract.instruction_md,
        repo_path=tmp_path,
    )
    assert tests.test_count == 2
    assert "set -euo pipefail" in sol.solve_sh

    # Verify strict isolation in recorded prompts
    _, _, tw_prompt = provider.calls[1]
    assert "API_CONTRACT_MARKER" in tw_prompt
    assert "INSTRUCTION_MARKER" not in tw_prompt
    assert "solve.sh" not in tw_prompt

    _, _, rd_prompt = provider.calls[2]
    assert "INSTRUCTION_MARKER" in rd_prompt
    assert "API_CONTRACT_MARKER" not in rd_prompt
    assert "test_clamp" not in rd_prompt


def test_auditor_rejects_source_inspection_and_trivial_tests() -> None:
    bad_source_read = (
        "def test_bad():\n"
        "    txt = open('/app/src/click/core.py').read()\n"
        "    assert 'def echo' in txt\n"
    )
    res1 = audit_test_suite(bad_source_read)
    assert not res1.passed
    assert any("open()" in v for v in res1.violations)

    bad_trivial = "def test_trivial():\n    assert True\n"
    res2 = audit_test_suite(bad_trivial)
    assert not res2.passed

    good = (
        "from click.testing import CliRunner\n"
        "def test_ok():\n"
        "    assert 1 + 1 == 2\n"
    )
    res3 = audit_test_suite(good)
    assert res3.passed


def test_novelty_deduplication() -> None:
    c1 = TaskContract(
        task_id="t1",
        archetype="cli_option_validation",
        target_file="src/click/core.py",
        symbol_name="Option.process_value",
        api_contract="Validate mutually exclusive option flags and raise UsageError on conflict.",
        instruction_md="Update /app/src/click/core.py to validate mutually exclusive flags.",
    )
    c1.contract_hash = c1.compute_hash()

    c2 = TaskContract(
        task_id="t2",
        archetype="cli_option_validation",
        target_file="src/click/core.py",
        symbol_name="Option.process_value",
        api_contract="Validate mutually exclusive option flags and raise UsageError on conflict.",
        instruction_md="Update /app/src/click/core.py to validate mutually exclusive flags.",
    )
    c2.contract_hash = c2.compute_hash()

    dup = check_novelty(c2, [c1])
    assert not dup.is_novel

    c3 = TaskContract(
        task_id="t3",
        archetype="custom_parameter_type_coercion",
        target_file="src/click/types.py",
        symbol_name="IntRange.convert",
        api_contract="Support inclusive/exclusive bounds formatting and step alignment coercion.",
        instruction_md="Update /app/src/click/types.py for step alignment coercion.",
    )
    c3.contract_hash = c3.compute_hash()
    nov = check_novelty(c3, [c1])
    assert nov.is_novel
