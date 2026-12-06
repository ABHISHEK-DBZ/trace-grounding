from __future__ import annotations

import re

from traceforge.synthesis.schemas import NoveltyResult, TaskContract


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z_][a-zA-Z0-9_]{2,}", text.lower()))


def jaccard_similarity(a: str, b: str) -> float:
    ta = _tokenize(a)
    tb = _tokenize(b)
    if not ta or not tb:
        return 0.0
    return round(len(ta & tb) / len(ta | tb), 4)


def check_novelty(
    candidate: TaskContract,
    existing_contracts: list[TaskContract],
    *,
    similarity_threshold: float = 0.75,
) -> NoveltyResult:
    """Verify a candidate contract is not a duplicate of existing synthesized tasks."""
    max_sim = 0.0
    matched_id: str | None = None

    for prev in existing_contracts:
        if prev.task_id == candidate.task_id:
            continue
        if prev.contract_hash and prev.contract_hash == candidate.contract_hash:
            return NoveltyResult(
                is_novel=False,
                max_similarity=1.0,
                matched_task_id=prev.task_id,
                reason=f"Exact contract hash match with {prev.task_id}",
            )
        sim = jaccard_similarity(
            f"{candidate.archetype} {candidate.symbol_name} {candidate.api_contract}",
            f"{prev.archetype} {prev.symbol_name} {prev.api_contract}",
        )
        if sim > max_sim:
            max_sim = sim
            matched_id = prev.task_id

    if max_sim >= similarity_threshold:
        return NoveltyResult(
            is_novel=False,
            max_similarity=max_sim,
            matched_task_id=matched_id,
            reason=f"Similarity {max_sim:.2f} >= threshold {similarity_threshold:.2f} with {matched_id}",
        )

    return NoveltyResult(
        is_novel=True,
        max_similarity=max_sim,
        matched_task_id=matched_id,
        reason="Novel task contract",
    )
