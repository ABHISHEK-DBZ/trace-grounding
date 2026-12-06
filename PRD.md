# Product Requirements Document (PRD): TraceForge

**Project Name:** TraceForge  
**Tagline:** *From Real Codebase Behaviour to Verified AI Coding Benchmarks.*  
**Target Compatibility:** Harbor (`v0.25.x+`, verified against installed `harbor 0.28.0`)  
**Challenge:** Innodata AI Hackathon — Challenge 01: Coding Task Factory  
**Version:** 2.0.0  

---

## 1. Product Goals & Vision

TraceForge is a reproducible, container-isolated, evidence-backed Coding Task Factory that analyzes real Python repositories at pinned commit SHAs, discovers runtime-grounded extension seams, generates realistic feature-development tasks via strict role isolation, packages them into Harbor tasks, and proves task validity, novelty, cross-task discrimination, and difficulty calibration.

Reproducibility means TraceForge preserves, inspects, and replays the exact recorded inputs, seeds (where supported), model/prompt/schema versions, and artifact hashes—without falsely promising identical LLM outputs across every run.

### Central Differentiator — The Evidence Graph
Every task carries full provenance across the end-to-end chain:
```text
Repository Snapshot (Pinned SHA)
  -> Runtime & Static Evidence (AST + sys.settrace + coverage + dependency graph)
  -> Ranked Extension Seam
  -> Frozen Task Contract (schema + prompt + model version)
  -> Isolated Tests + Isolated Reference Solution + Test Audit
  -> Harbor Package
  -> 6-Gate Adversarial Verification (logs, regression, stability, mutation kill rate)
  -> N x N Discrimination & Frontier Calibration
```

---

## 2. Target Users
- **AI Evaluation Researchers:** Generating uncontaminated, difficulty-calibrated coding benchmarks.
- **Software Reliability & DevOps Engineers:** Running reproducible containerized verification funnels (`nop`, `oracle`, regression, mutation, frontier agents).
- **Hackathon & Benchmark Reviewers:** Inspecting provenance, survival funnels, and `N x N` discrimination matrices via JSON/Markdown reports and a read-only FastAPI dashboard.

---

## 3. Functional Requirements

### 3.1 Repository Snapshot & Baseline (`src/traceforge/repo/`)
- Clone or load a local/remote Git repository, pin to an exact commit SHA (default: `pallets/click` at `cf19179`), and support arbitrary `--repo` and `--commit` flags (e.g., `pallets/itsdangerous`) for cross-repo repeatability.
- Never allow commit SHA drift between synthesis and verification.
- Build and cache a base Docker image (`Dockerfile.base`, e.g., `click-base:cf19179`) with the repository installed in editable mode (`pip install -e .`) and `pytest` available.

### 3.2 Static + Dynamic Codebase Analysis (`src/traceforge/analysis/`)
1. **Static AST Index (`ast_index.py`):** Parse Python source modules (excluding tests) to extract functions, classes, signatures, docstrings, and line ranges.
2. **Dependency Graph (`dependency_graph.py`):** Build module/function import and call relationships.
3. **Dynamic Runtime Profiler (`runtime_profiler.py`):** Execute the repository's existing `pytest` suite under `sys.settrace` / `sys.setprofile` to record live caller -> callee edges, call counts, and fan-out.
4. **Coverage Analyzer (`coverage_analyzer.py`):** Measure test coverage over target modules to identify well-exercised vs. extensible seams.
5. **Seam Ranker (`seam_ranker.py`):** Filter private/dunder methods and test files, rank extension seams using runtime + static evidence, and persist structured `artifacts/seams.json`.

### 3.3 Gemini-Powered Contract-First Synthesis (`src/traceforge/synthesis/`)
- **Provider Abstraction (`gemini_provider.py`):** Read `GEMINI_API_KEY` and `GEMINI_MODEL` exclusively from environment variables. Enforce Pydantic v2 structured output validation, Markdown-fence stripping, bounded retries, and redacted structured logging.
- **4 Behavioral Archetypes (`config/archetypes.yaml`):**
  1. `cli_option_validation`
  2. `context_propagation_lifecycle`
  3. `custom_parameter_type_coercion`
  4. `exception_exit_code_semantics`
- **Strict 3-Role Isolation + Audit:**
  1. **Contract Architect (`contract_architect.py`):** Receives seam evidence + baseline snippet -> outputs frozen `TaskContract` JSON (`target_file`, `api_contract`, outcome-only `instruction.md` with `/app` paths and zero line numbers or test hints).
  2. **Isolated Test Writer (`test_writer.py`):** Receives ONLY `api_contract` + baseline snippet (NEVER sees `solve.sh` or `instruction.md`) -> outputs behavioral `tests/test_outputs.py` (`pytest` / `CliRunner`, forbidding regex/grep/AST checks on source code).
  3. **Isolated Reference Developer (`reference_developer.py`):** Receives ONLY `instruction.md` + baseline snippet (NEVER sees `test_outputs.py`) -> outputs self-contained `solution/solve.sh` patching `/app/<target_file>`.
  4. **Test Auditor (`test_auditor.py`):** Validates `test_outputs.py` statically against forbidden patterns (source-code regex/grep, trivial assertions, hardcoded answers) before container verification.

### 3.4 Harbor Packaging (`src/traceforge/packaging/harbor_packager.py`)
- Emit Harbor (`v0.25.x+`) task directories (`generated_tasks/<task_id>/`):
  - `task.toml` (`version = "1.0"`, `[metadata]`, `[verifier]`, `[agent]`, `[environment]`)
  - `instruction.md`
  - `environment/Dockerfile` (`FROM <base_image>`)
  - `solution/solve.sh` (`chmod 0755`, LF line endings)
  - `tests/test.sh` (`chmod 0755`, LF line endings) — explicitly `mkdir -p /logs/verifier` and write `1` (pass) or `0` (fail) to `/logs/verifier/reward.txt`.
  - `tests/test_outputs.py`
  - `evidence.json` (Evidence Graph provenance record)

### 3.5 6-Gate Adversarial Verification (`src/traceforge/verification/`)
1. **Gate 1 — RED (`nop`):** `harbor trials start -p <task_dir> --agent nop` -> must score `0.0`.
2. **Gate 2 — GREEN (`oracle`):** `harbor trials start -p <task_dir> --agent oracle` -> must score `1.0`.
3. **Gate 3 — REGRESSION (`regression.py`):** Apply `solve.sh` inside base container (`--rm --network none`) and run full existing `pytest` suite -> zero regressions allowed.
4. **Gate 4 — STABILITY (`stability.py`):** Run 3 consecutive fresh `oracle` trials -> 3/3 deterministic passes required.
5. **Gate 5 — AST MUTATION (`mutation.py`):** Inject 6–8 AST mutations (flipped comparisons, inverted booleans, off-by-one integer constants) into patched target file; run `test_outputs.py` in Docker (`--rm --network none`) -> require `>= 80%` mutant kill rate.
6. **Gate 6 — FRONTIER CALIBRATION (`difficulty.py`):** Run `harbor run -p <task_dir> -a terminus-2 -k 3` and retain tasks in `0% < solve_rate <= 70%` (supports `--skip-frontier` for rapid local runs).

### 3.6 Novelty, Discrimination & Reporting (`src/traceforge/evaluation/`, `src/traceforge/reporting/`)
- **Novelty (`novelty.py`):** Deduplicate tasks against existing generated tasks and target repo tests using signature/AST/token similarity checks.
- **N x N Cross-Task Discrimination (`discrimination.py`):** Run every valid task's `solve.sh` against every other valid task's `test.sh` inside Docker (`--rm --network none`), verifying diagonal passes (`1`), failing behaviorally independent off-diagonal pairs, and classifying/explaining any compatible task pairs without artificially forcing off-diagonals to fail.
- **Reports (`report.py`, `metrics.py`):** Export `reports/validation_report.json`, `reports/REPORT.md`, and `reports/metrics.csv`.
- **Inspector UI (`dashboard.py`):** Read-only FastAPI + HTML/Tailwind dashboard displaying the 6-Gate Survival Funnel, N x N Discrimination Matrix, Evidence Graph provenance, and task file viewer.

---

## 4. Non-Functional Requirements & Security Boundaries
- **Zero Host Execution:** Never execute `solve.sh`, `test.sh`, or `test_outputs.py` on the host OS. All untrusted execution runs inside ephemeral Docker containers (`--rm`, `--network none` for test verification, strict timeouts).
- **Path & Command Safety:** Validate all paths with `Path.resolve()` inside workspace bounds; use `subprocess.run([...])` argument arrays only (no shell interpolation).
- **Secret Hygiene:** `GEMINI_API_KEY` and `GEMINI_MODEL` read from environment variables only; `.env` excluded in `.gitignore`.
- **Resumable State:** Persist pipeline progress in `artifacts/run_state.json`.
- **Honest Reporting:** Distinguish `PASS`, `FAIL`, `BLOCKED`, and `NOT_RUN` explicitly from real tool output.

---

## 5. Explicit Non-Goals
- No host-side execution of LLM-generated code or tests.
- No fabricated or mocked pass metrics in production reports.
- No interactive write/edit operations in `dashboard.py` (strictly read-only inspector).
- No modification of the user's source repository working tree outside pinned snapshots.

---

## 6. Acceptance Criteria
1. All 4 foundational docs (`PRD.md`, `PLAN.md`, `ARCHITECTURE.md`, `DECISIONS.md`) exist and are consistent before `src/` code is written.
2. Phase 0–7 unit and integration tests pass 100% at each phase gate.
3. Single-command CLI (`python -m traceforge.main ...`) produces Harbor-valid tasks, Evidence Graphs, 6-gate funnel, N x N matrix, and `validation_report.json` / `REPORT.md`.
4. Second repository (`pallets/itsdangerous`) runs cleanly with `--repo` and `--commit`.
5. `dashboard.py` serves HTTP 200 on all endpoints with zero errors.
