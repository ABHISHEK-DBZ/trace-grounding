from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from config.settings import Settings
from traceforge.analysis.ast_index import build_ast_index
from traceforge.analysis.coverage_analyzer import compute_coverage_summary
from traceforge.analysis.dependency_graph import build_dependency_graph
from traceforge.analysis.runtime_profiler import run_runtime_profiler
from traceforge.analysis.seam_ranker import SeamCandidate, rank_seams, save_seams
from traceforge.evaluation.discrimination import run_discrimination_matrix
from traceforge.evaluation.novelty import check_novelty
from traceforge.packaging.harbor_packager import package_harbor_task
from traceforge.repo.baseline import BaselineReport, run_baseline_suite
from traceforge.repo.loader import load_repository
from traceforge.repo.snapshot import ensure_base_image
from traceforge.reporting.metrics import compute_survival_funnel
from traceforge.reporting.report import ValidationReport, export_reports
from traceforge.synthesis.contract_architect import design_contract
from traceforge.synthesis.gemini_provider import (
    GeminiProvider,
    LLMGenerationError,
    LLMProvider,
    MissingCredentialError,
)
from traceforge.synthesis.reference_developer import write_isolated_solution
from traceforge.synthesis.schemas import (
    ArchetypeId,
    GenerationProvenance,
    SynthesizedTask,
    TaskContract,
)
from traceforge.synthesis.test_auditor import audit_test_suite
from traceforge.synthesis.test_writer import write_isolated_tests
from traceforge.utils.logging import get_logger
from traceforge.verification.gate_runner import GateVerificationReport, verify_task_six_gates

logger = get_logger(__name__)

_ARCHETYPES: tuple[ArchetypeId, ...] = (
    "cli_option_validation",
    "context_propagation_lifecycle",
    "custom_parameter_type_coercion",
    "exception_exit_code_semantics",
)


class RunState(BaseModel):
    """Resumable pipeline execution state persisted to artifacts/run_state.json."""

    run_id: str
    repo_name: str
    commit_sha: str
    status: str = "RUNNING"
    seams_path: Optional[str] = None
    completed_tasks: dict[str, dict] = {}


def _save_run_state(state: RunState, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state.model_dump(), indent=2), encoding="utf-8")


def run_pipeline(
    *,
    repo: str,
    commit: Optional[str] = None,
    count: int = 4,
    target_valid: Optional[int] = None,
    output_dir: Optional[Path] = None,
    skip_frontier: bool = True,
    frontier_model: Optional[str] = None,
    resume: bool = False,
    settings: Optional[Settings] = None,
    provider: Optional[LLMProvider] = None,
) -> ValidationReport:
    """Execute the full TraceForge pipeline from snapshot to verified reports."""
    cfg = settings or Settings()
    cfg.ensure_dirs()
    tasks_out = output_dir or cfg.generated_tasks_dir
    tasks_out.mkdir(parents=True, exist_ok=True)

    snapshot = load_repository(repo, cfg.target_repos_dir, commit=commit)
    base_image = ensure_base_image(snapshot, cfg.project_root)

    baseline_path = cfg.artifacts_dir / f"baseline_{snapshot.repo_name}_{snapshot.short_sha}.json"
    if resume and baseline_path.exists():
        baseline = BaselineReport(**json.loads(baseline_path.read_text(encoding="utf-8")))
    else:
        baseline = run_baseline_suite(snapshot, base_image, cfg.artifacts_dir, cfg.logs_dir)

    state_path = cfg.artifacts_dir / "run_state.json"
    if resume and state_path.exists():
        state = RunState(**json.loads(state_path.read_text(encoding="utf-8")))
    else:
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        state = RunState(
            run_id=f"run_{ts}_{uuid.uuid4().hex[:6]}",
            repo_name=snapshot.repo_name,
            commit_sha=snapshot.commit_sha,
        )
        _save_run_state(state, state_path)

    # Phase 1: Repository intelligence & seam discovery
    seams_path = cfg.artifacts_dir / f"seams_{snapshot.repo_name}_{snapshot.short_sha}.json"
    if resume and seams_path.exists():
        seams = [SeamCandidate(**s) for s in json.loads(seams_path.read_text(encoding="utf-8"))]
    else:
        seams = []
    if len(seams) < count:
        symbols = build_ast_index(snapshot.local_path)
        deps = build_dependency_graph(symbols)
        trace = run_runtime_profiler(snapshot.local_path, image_tag=base_image)
        cov = compute_coverage_summary(symbols, trace)
        seams = rank_seams(symbols, deps, trace, cov, max_seams=max(count * 2, 40))
        save_seams(seams, seams_path)
        state.seams_path = str(seams_path)
        _save_run_state(state, state_path)

    llm = provider or GeminiProvider(api_key=cfg.gemini_api_key, model=cfg.gemini_model)
    notes: list[str] = []

    if isinstance(llm, GeminiProvider):
        try:
            llm.validate_credentials()
        except MissingCredentialError as exc:
            state.status = "BLOCKED"
            _save_run_state(state, state_path)
            notes.append(str(exc))
            funnel = compute_survival_funnel(
                generated_count=0, audited_count=0, novel_count=0, gate_reports=[]
            )
            report = ValidationReport(
                run_id=state.run_id,
                status="BLOCKED",
                repo_name=snapshot.repo_name,
                repo_url=snapshot.repo_url,
                commit_sha=snapshot.commit_sha,
                base_image=base_image,
                generator_model=llm.model_name,
                prompt_version=cfg.prompt_version,
                schema_version=cfg.schema_version,
                baseline=baseline,
                funnel=funnel,
                tasks=[],
                discrimination=None,
                notes=notes,
            )
            export_reports(report, cfg.reports_dir)
            return report

    generated_count = 0
    audited_count = 0
    novel_count = 0
    existing_contracts: list[TaskContract] = []
    gate_reports: list[GateVerificationReport] = []
    passed_task_dirs: list[Path] = []

    for idx, seam in enumerate(seams[:count], start=1):
        task_id = f"{snapshot.repo_name}_{snapshot.short_sha}_{idx:03d}"
        archetype = _ARCHETYPES[(idx - 1) % len(_ARCHETYPES)]

        if resume and task_id in state.completed_tasks:
            cached_rep = GateVerificationReport(**state.completed_tasks[task_id])
            gate_reports.append(cached_rep)
            generated_count += 1
            audited_count += 1
            novel_count += 1
            if cached_rep.overall_status == "PASS":
                passed_task_dirs.append(tasks_out / task_id)
            continue

        try:
            contract = design_contract(
                llm,
                task_id=task_id,
                archetype=archetype,
                seam=seam,
                repo_path=snapshot.local_path,
                seed=cfg.default_seed + idx,
            )
            generated_count += 1

            tests_art = write_isolated_tests(
                llm,
                archetype=archetype,
                target_file=contract.target_file,
                symbol_name=contract.symbol_name,
                api_contract=contract.api_contract,
                repo_path=snapshot.local_path,
                line_number=seam.line_number,
                seed=cfg.default_seed + idx,
            )
            sol_art = write_isolated_solution(
                llm,
                target_file=contract.target_file,
                instruction_md=contract.instruction_md,
                repo_path=snapshot.local_path,
                line_number=seam.line_number,
                seed=cfg.default_seed + idx,
            )
        except LLMGenerationError as exc:
            logger.warning("%s synthesis failed: %s", task_id, exc)
            notes.append(f"{task_id} synthesis failed: {exc}")
            continue

        audit = audit_test_suite(tests_art.test_outputs_py)
        if not audit.passed:
            notes.append(f"{task_id} failed Test Auditor: {audit.violations}")
            continue
        audited_count += 1

        novelty = check_novelty(contract, existing_contracts)
        if not novelty.is_novel:
            notes.append(f"{task_id} failed Novelty check: {novelty.reason}")
            continue
        novel_count += 1
        existing_contracts.append(contract)

        syn_task = SynthesizedTask(
            provenance=GenerationProvenance(
                repo_name=snapshot.repo_name,
                repo_url=snapshot.repo_url,
                commit_sha=snapshot.commit_sha,
                generator_model=llm.model_name,
                prompt_version=cfg.prompt_version,
                schema_version=cfg.schema_version,
                seed=cfg.default_seed + idx,
                created_at=datetime.now(timezone.utc).isoformat(),
            ),
            seam=seam,
            contract=contract,
            tests=tests_art,
            solution=sol_art,
            audit=audit,
            novelty=novelty,
        )
        task_dir = package_harbor_task(syn_task, output_dir=tasks_out, base_image=base_image)
        gate_rep = verify_task_six_gates(
            task_dir,
            task_id=task_id,
            base_image=base_image,
            repo_path=snapshot.local_path,
            target_file=contract.target_file,
            baseline=baseline,
            trials_dir=cfg.artifacts_dir / "trials",
            jobs_dir=cfg.artifacts_dir / "jobs",
            skip_frontier=skip_frontier,
            frontier_model=frontier_model,
            mutation_threshold=cfg.mutation_kill_threshold,
        )
        gate_reports.append(gate_rep)
        state.completed_tasks[task_id] = gate_rep.model_dump()
        _save_run_state(state, state_path)

        if gate_rep.overall_status == "PASS":
            passed_task_dirs.append(task_dir)
            if target_valid is not None and len(passed_task_dirs) >= target_valid:
                logger.info("Reached target_valid=%d passing tasks; stopping synthesis loop", target_valid)
                break

    discrimination = (
        run_discrimination_matrix(passed_task_dirs, base_image=base_image)
        if passed_task_dirs
        else None
    )
    funnel = compute_survival_funnel(
        generated_count=generated_count,
        audited_count=audited_count,
        novel_count=novel_count,
        gate_reports=gate_reports,
    )
    overall = "PASS" if funnel.passed > 0 else "FAIL"
    state.status = overall
    _save_run_state(state, state_path)

    report = ValidationReport(
        run_id=state.run_id,
        status=overall,
        repo_name=snapshot.repo_name,
        repo_url=snapshot.repo_url,
        commit_sha=snapshot.commit_sha,
        base_image=base_image,
        generator_model=llm.model_name,
        prompt_version=cfg.prompt_version,
        schema_version=cfg.schema_version,
        baseline=baseline,
        funnel=funnel,
        tasks=gate_reports,
        discrimination=discrimination,
        notes=notes,
    )
    export_reports(report, cfg.reports_dir)
    return report
