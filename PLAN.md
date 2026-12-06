# Implementation Plan: TraceForge (Phases 0 to 7)

**Execution Model:** Gate-Locked Sequential Phases inside the **unified WSL2 Ubuntu environment** (`<repo-root>`). Implement ONLY ONE phase at a time, write and run unit + integration tests immediately, and report explicit status (`PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`) from actual command outputs.

---

## Status Definitions
| Status | Meaning |
|---|---|
| `PASS` | Required check genuinely succeeded |
| `FAIL` | Check executed and failed |
| `BLOCKED` | Check could not execute due to an external/configuration blocker (e.g., missing `GEMINI_API_KEY`) |
| `NOT_RUN` | Check was intentionally skipped (e.g., `--skip-frontier`) or not yet attempted |

---

## Phase Verification Matrix

| Phase | Required Verification |
|---|---|
| **Phase 0** | Environment checks, Docker `hello-world` smoke, Harbor-Docker integration, Click baseline test suite recorded |
| **Phase 1** | AST tests, real `sys.settrace` runtime traces on Click, coverage, and explainable seam evidence (`artifacts/seams.json`) |
| **Phase 2** | Pydantic v2 schema tests, 3-role + auditor isolation tests, mock tests, and live Gemini integration when `GEMINI_API_KEY` is configured (`BLOCKED` otherwise) |
| **Phase 3** | Harbor task validation (`harbor lint` / schema) and **complete single-task vertical slice** in Docker |
| **Phase 4** | All 6 gates (`nop`, `oracle`, regression, 3x stability, AST mutation `>= 80%`, frontier calibration / `NOT_RUN` if `--skip-frontier`) with known-good and broken fixtures |
| **Phase 5** | Orchestration tests, resumable `run_state.json`, actual N x N matrix (preserving compatibility), novelty, and JSON/Markdown/CSV reports |
| **Phase 6** | FastAPI endpoint tests and actual report rendering (read-only) |
| **Phase 7** | Full Click run, second-repository repeatability (`pallets/itsdangerous`), and clean `README.md` |

---

## Phase 0: Foundation & Repository Baseline
- **Files:** `PRD.md`, `PLAN.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `pyproject.toml`, `.gitignore`, `.env.example`, `Dockerfile.base`, `config/settings.py`, `config/archetypes.yaml`, `src/traceforge/utils/{logging,paths,subprocess}.py`, `src/traceforge/repo/{loader,snapshot,baseline}.py`, `tests/unit/test_phase0_utils.py`
- **Dependencies:** WSL2 Ubuntu (`python3`, `uv`, `harbor`, `docker`), `git`, `pallets/click` at `cf19179`.
- **Unit & Integration Tests:** `pytest tests/unit/test_phase0_utils.py`
- **Smoke Commands:**
  - `docker info && docker context show && docker run --rm hello-world`
  - `harbor --version && docker run --rm click-base:cf19179 pytest --version`
  - Run baseline `pytest` inside `click-base:cf19179` and record actual pass/fail/skip counts in `artifacts/baseline_click.json`.
- **Failure Handling:** Stop on any Docker/Harbor/path error, diagnose root cause, fix, and re-run.
- **Completion Criteria:** Unified WSL2 Docker + Harbor verified, baseline Click test counts recorded, all Phase 0 unit tests `PASS`.

## Phase 1: Repository Intelligence (`src/traceforge/analysis/`)
- **Files:** `ast_index.py`, `dependency_graph.py`, `runtime_profiler.py`, `coverage_analyzer.py`, `seam_ranker.py`, `tests/unit/test_analysis.py`, `tests/integration/test_analysis_click.py`
- **Dependencies:** Phase 0, `target_repos/click`, `coverage`.
- **Unit & Integration Tests:** `pytest tests/unit/test_analysis.py tests/integration/test_analysis_click.py`
- **Smoke Commands:** Run seam discovery against `target_repos/click` -> `artifacts/seams.json`.
- **Expected Results:** Valid repo-relative source paths, line numbers, filtered external noise, coverage metrics, and explainable seam rankings.
- **Completion Criteria:** Both unit and real Click integration tests `PASS`.

## Phase 2: Gemini Synthesis & Role Isolation (`src/traceforge/synthesis/`, `evaluation/novelty.py`)
- **Files:** `schemas.py`, `gemini_provider.py`, `contract_architect.py`, `test_writer.py`, `reference_developer.py`, `test_auditor.py`, `novelty.py`, `tests/unit/test_synthesis.py`, `tests/integration/test_gemini_live.py`
- **Dependencies:** Phase 1, `GEMINI_API_KEY`, `GEMINI_MODEL`.
- **Unit & Integration Tests:** `pytest tests/unit/test_synthesis.py` (mocked Gemini); `pytest tests/integration/test_gemini_live.py` (live Gemini if key set, else `BLOCKED`).
- **Expected Results:** Strict 3-role + auditor isolation, Pydantic v2 validation, fence stripping, bounded retries, novelty checks.
- **Completion Criteria:** Unit tests `PASS`; live test `PASS` (or explicitly `BLOCKED` if `GEMINI_API_KEY` unset).

## Phase 3: Harbor Packaging & Mandatory Vertical Slice (`src/traceforge/packaging/`)
- **Files:** `harbor_packager.py`, `tests/unit/test_packager.py`, `tests/integration/test_vertical_slice.py`
- **Dependencies:** Phase 2, `harbor` CLI, Docker.
- **Verification:** `pytest tests/unit/test_packager.py` + `harbor lint` + **1 complete real Click vertical slice** (Click -> Runtime Evidence -> Ranked Seam -> Contract -> Isolated Tests + Reference Solution -> Harbor Package -> Real Docker Execution).
- **Completion Criteria:** Harbor layout, TOML, `0755` scripts, `/logs/verifier/reward.txt`, and vertical slice `PASS`.

## Phase 4: Six-Gate Adversarial Verification (`src/traceforge/verification/`, `evaluation/difficulty.py`)
- **Files:** `harbor_adapter.py`, `regression.py`, `stability.py`, `mutation.py`, `difficulty.py`, `gate_runner.py`, `tests/unit/test_verification.py`, `tests/integration/test_gate_runner.py`
- **Dependencies:** Phase 3, `harbor`, Docker.
- **Verification:** Known-good and deliberately broken fixtures tested across Gates 1–5 (and Gate 6 or `NOT_RUN` with `--skip-frontier`).
- **Completion Criteria:** Valid fixture passes Gates 1–5; broken fixture fails at expected gate.

## Phase 5: Orchestration, N x N Discrimination & Reporting (`src/traceforge/evaluation/`, `reporting/`, `orchestrator.py`, `main.py`)
- **Files:** `discrimination.py`, `metrics.py`, `report.py`, `orchestrator.py`, `main.py`, `tests/unit/test_orchestrator.py`
- **Dependencies:** Phases 0–4.
- **Verification:** `pytest tests/unit/test_orchestrator.py`; end-to-end CLI generating `artifacts/run_state.json`, `reports/validation_report.json`, `reports/REPORT.md`, `reports/metrics.csv`.
- **Completion Criteria:** Resumable pipeline, survival funnel, actual N x N matrix with pair classification `PASS`.

## Phase 6: Read-Only FastAPI Inspector (`dashboard.py`)
- **Files:** `dashboard.py`, `tests/unit/test_dashboard.py`
- **Dependencies:** `fastapi`, `uvicorn`, `httpx`, Phase 5 reports.
- **Verification:** `pytest tests/unit/test_dashboard.py` + live HTTP 200 check.
- **Completion Criteria:** Read-only dashboard renders actual report data with zero errors.

## Phase 7: Full Verification, Second Repo & README
- **Files:** `README.md`
- **Verification:** Full Click run, second repo (`pallets/itsdangerous` at resolved full SHA), full `pytest tests/` suite.
- **Completion Criteria:** All deterministic tests `PASS`, second repo repeatability verified, limitations documented honestly.
