from __future__ import annotations

import hashlib
from typing import Literal

from pydantic import BaseModel, Field

from traceforge.analysis.seam_ranker import SeamCandidate

ArchetypeId = Literal[
    "cli_option_validation",
    "context_propagation_lifecycle",
    "custom_parameter_type_coercion",
    "exception_exit_code_semantics",
]


class TaskContract(BaseModel):
    """Frozen behavioral contract produced by Call 1 (Contract Architect)."""

    task_id: str
    archetype: ArchetypeId
    target_file: str
    symbol_name: str
    api_contract: str = Field(min_length=20)
    instruction_md: str = Field(min_length=20)
    contract_hash: str = ""

    def compute_hash(self) -> str:
        payload = f"{self.archetype}|{self.target_file}|{self.symbol_name}|{self.api_contract}|{self.instruction_md}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class TestSuiteArtifact(BaseModel):
    """Behavioral pytest suite produced by Call 2 (Isolated Test Writer)."""

    test_outputs_py: str = Field(min_length=20)
    test_count: int = Field(ge=1)
    summary: str = ""


class ReferenceSolutionArtifact(BaseModel):
    """Self-contained solve.sh patch produced by Call 3 (Isolated Reference Developer)."""

    solve_sh: str = Field(min_length=15)
    summary: str = ""


class TestAuditResult(BaseModel):
    """Result from Role 4 (Test Auditor) checking behavioral test hygiene."""

    passed: bool
    violations: list[str] = []
    checked_patterns: list[str] = []


class NoveltyResult(BaseModel):
    """Novelty & deduplication check result."""

    is_novel: bool
    max_similarity: float
    matched_task_id: str | None = None
    reason: str = ""


class GenerationProvenance(BaseModel):
    """Full provenance metadata for reproducibility."""

    repo_name: str
    repo_url: str
    commit_sha: str
    generator_model: str
    prompt_version: str
    schema_version: str
    seed: int
    created_at: str


class SynthesizedTask(BaseModel):
    """Complete synthesized task bundle prior to Harbor packaging."""

    provenance: GenerationProvenance
    seam: SeamCandidate
    contract: TaskContract
    tests: TestSuiteArtifact
    solution: ReferenceSolutionArtifact
    audit: TestAuditResult
    novelty: NoveltyResult | None = None
