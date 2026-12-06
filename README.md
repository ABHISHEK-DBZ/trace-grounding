# TraceForge

**From Real Codebase Behaviour to Verified AI Coding Benchmarks.**

TraceForge is a reproducible, container-isolated, evidence-driven Coding Task Factory built for **Harbor (`0.25.0`)**. It analyzes real Python repositories at pinned commit SHAs, discovers runtime-grounded extension seams via `sys.settrace`, synthesizes feature-development tasks using strict three-role LLM isolation, packages them into Harbor-compliant task directories, and validates every task through adversarial verification gates and an $N \times N$ cross-task discrimination matrix.

---

## Table of Contents

- [Problem Statement](#problem-statement)
- [TraceForge Solution](#traceforge-solution)
- [Key Differentiators](#key-differentiators)
- [System Architecture](#system-architecture)
- [The Evidence Graph](#the-evidence-graph)
- [Gemini Three-Role Synthesis Workflow](#gemini-three-role-synthesis-workflow)
- [Repository Intelligence Methodology](#repository-intelligence-methodology)
- [Harbor Packaging and Verification](#harbor-packaging-and-verification)
- [Five Validated Sample Tasks](#five-validated-sample-tasks)
- [Actual Measured Results](#actual-measured-results)
- [Installation Instructions](#installation-instructions)
- [Environment Configuration](#environment-configuration)
- [One-Command Execution](#one-command-execution)
- [Task Package Structure](#task-package-structure)
- [Validation Instructions](#validation-instructions)
- [Reports and Evidence](#reports-and-evidence)
- [Dashboard Instructions](#dashboard-instructions)
- [Demo Walkthrough](#demo-walkthrough)
- [Security and Isolation](#security-and-isolation)
- [Technology Stack](#technology-stack)
- [Limitations](#limitations)
- [License and Attribution](#license-and-attribution)

---

## Problem Statement

LLM-generated coding benchmarks frequently suffer from three systemic flaws: tasks are invented from static file reads without runtime grounding, behavioral tests leak implementation details when written alongside the reference patch, and unverified tasks pass on unpatched baselines or fail to catch buggy mutations.

## TraceForge Solution

TraceForge replaces ad-hoc prompt generation with an **evidence-backed, gate-locked pipeline**. Every candidate task is anchored to a live runtime execution seam, synthesized across three context-isolated Gemini roles plus a static Test Auditor, packaged into Harbor `0.25.0` format, and filtered through No-Op, Oracle, Full Regression, 3-Run Stability, AST Mutation (`>= 80%`), and $N \times N$ Discrimination checks inside ephemeral `--network none` Docker containers.

## Key Differentiators

- **Runtime-Grounded Seam Discovery:** Uses `sys.settrace` over the target repository's live test suite rather than static AST parsing alone.
- **Strict 3-Role Context Isolation + Auditor:** Test Writer never sees `solve.sh` or `instruction.md`; Reference Developer never sees `test_outputs.py`.
- **Full Provenance (Evidence Graph):** Every task records its pinned 40-char commit SHA, runtime trace metrics, contract hash, model/prompt/schema versions, and per-gate telemetry.
- **Adversarial Verification:** Enforces AST mutation testing (`8/8` killed on all 5 accepted tasks) and real $5 \times 5$ cross-task discrimination (`5/5` diagonal pass, `20/20` off-diagonal independence).

---

## System Architecture

```mermaid
flowchart LR
    A["Pinned Git Snapshot<br/>(40-char SHA)"] --> B["Repository Intelligence<br/>AST + DepGraph + sys.settrace + Coverage"]
    B --> C["Ranked Extension Seams<br/>(artifacts/seams_*.json)"]
    C --> D["3-Role Isolated Synthesis<br/>Architect / Test Writer / Ref Dev"]
    D --> E["Test Auditor & Novelty<br/>(Static Hygiene + Dedup)"]
    E --> F["Harbor 0.25.0 Packager<br/>(task.toml + fail_to_pass/pass_to_pass)"]
    F --> G["Adversarial Gates 1-5<br/>NOP / Oracle / Regression / 3x Stab / AST Mut"]
    G --> H["5x5 Discrimination Matrix<br/>& Validation Reports"]
    H --> I["Read-Only FastAPI Inspector<br/>(dashboard.py)"]
```

---

## The Evidence Graph

Every accepted task in [generated_tasks/](generated_tasks/) carries an immutable `evidence.json` linking:
`Repository Snapshot (Pinned SHA)` $\rightarrow$ `Static & Dynamic Evidence` $\rightarrow$ `Ranked Seam` $\rightarrow$ `Frozen Contract Hash` $\rightarrow$ `Test Audit & Novelty` $\rightarrow$ `Harbor Package` $\rightarrow$ `Gate Telemetry` $\rightarrow$ `5x5 Discrimination Matrix`.

---

## Gemini Three-Role Synthesis Workflow

1. **Contract Architect** ([contract_architect.py](src/traceforge/synthesis/contract_architect.py)): Receives seam metadata + baseline source snippet (including enclosing class and `__init__`) $\rightarrow$ outputs frozen `TaskContract` and outcome-only `instruction.md`.
2. **Isolated Test Writer** ([test_writer.py](src/traceforge/synthesis/test_writer.py)): Receives *only* `api_contract` + baseline snippet $\rightarrow$ outputs behavioral `tests/test_outputs.py`.
3. **Isolated Reference Developer** ([reference_developer.py](src/traceforge/synthesis/reference_developer.py)): Receives *only* `instruction.md` + baseline snippet $\rightarrow$ outputs `solution/solve.sh`.
4. **Test Auditor** ([test_auditor.py](src/traceforge/synthesis/test_auditor.py)): Statically rejects source-inspection anti-patterns (`open('/app/...')`, `inspect.getsource`, `ast.parse`, trivial `assert True`) before container execution.

---

## Repository Intelligence Methodology

- **AST Index** ([ast_index.py](src/traceforge/analysis/ast_index.py)): Extracts public functions/methods, signatures, and call targets while excluding `tests/` and private symbols.
- **Dependency Graph** ([dependency_graph.py](src/traceforge/analysis/dependency_graph.py)): Computes static fan-in and fan-out.
- **Dynamic Runtime Profiler** ([runtime_profiler.py](src/traceforge/analysis/runtime_profiler.py)): Executes the repository's `pytest` suite under `sys.settrace` inside Docker (`--network none`), capturing live caller $\rightarrow$ callee edges and call counts.
- **Coverage & Seam Ranker** ([coverage_analyzer.py](src/traceforge/analysis/coverage_analyzer.py), [seam_ranker.py](src/traceforge/analysis/seam_ranker.py)): Ranks extension seams into [seams_click_cf19179.json](artifacts/seams_click_cf19179.json).

---

## Harbor Packaging and Verification

[harbor_packager.py](src/traceforge/packaging/harbor_packager.py) emits Harbor `0.25.0`-compatible task directories with `tests/test.sh` enforcing official reward semantics: any baseline regression failure yields `0.0`, and feature tests yield proportional reward (`passed / total`, `1.0` when all pass).

Verification gates in [gate_runner.py](src/traceforge/verification/gate_runner.py):
1. **Gate 1 — NOP (`nop`):** Must score `0.0`.
2. **Gate 2 — Oracle (`oracle`):** Must score `1.0`.
3. **Gate 3 — Regression:** Full `2,434`-test Click baseline must pass with `0` new regressions.
4. **Gate 4 — Stability:** `3/3` consecutive fresh `oracle` trials must pass.
5. **Gate 5 — AST Mutation:** `>= 80%` kill rate across up to 8 non-equivalent AST mutants in `--network none` Docker.
6. **Gate 6 — Frontier Calibration:** Targets `0% < solve_rate <= 70%` via `terminus-2` (`NOT_RUN` when `--skip-frontier` is passed).

---

## Five Validated Sample Tasks

All five tasks target `pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`:

| Task ID | Archetype | Target File | Seam | Mutation Kill |
|---|---|---|---|---|
| [click_cf19179_002](generated_tasks/click_cf19179_002) | `context_propagation_lifecycle` | `src/click/types.py` | `Path.convert` | `8/8` (`100%`) |
| [click_cf19179_003](generated_tasks/click_cf19179_003) | `custom_parameter_type_coercion` | `src/click/core.py` | `Context.invoke` | `8/8` (`100%`) |
| [click_cf19179_011](generated_tasks/click_cf19179_011) | `custom_parameter_type_coercion` | `src/click/types.py` | `UUIDParameterType.convert` | `8/8` (`100%`) |
| [click_cf19179_013](generated_tasks/click_cf19179_013) | `cli_option_validation` | `src/click/types.py` | `StringParamType.convert` | `8/8` (`100%`) |
| [click_cf19179_054](generated_tasks/click_cf19179_054) | `context_propagation_lifecycle` | `src/click/formatting.py` | `HelpFormatter.write_usage` | `8/8` (`100%`) |

---

## Actual Measured Results

From [validation_report.json](reports/validation_report.json) and [REPORT.md](reports/REPORT.md):

| Metric | Observed Result |
|---|---|
| Target Repository & Commit | `pallets/click` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) |
| Harbor & Generator | `harbor==0.25.0`, `gemini-2.5-flash` |
| Baseline Suite | `2,434 passed, 0 failed, 0 errors` (`24 skipped, 1 xfailed`) |
| Generated Candidates | `54` |
| Audited / Novel | `49` / `49` |
| Gate 1 (`nop = 0.0`) | `42` |
| Gate 2 (`oracle = 1.0`) | `7` |
| Gate 3 (Zero Regressions) | `7` |
| Gate 4 (`3/3` Stability) | `7` |
| Gate 5 (AST Mutation `>= 80%`) | `5` (`8/8` killed per accepted task) |
| Gate 6 (Frontier Calibration) | `NOT_RUN` (`--skip-frontier`) |
| Final Validated Tasks | `5` |
| $5 \times 5$ Discrimination Matrix | `5/5` diagonal pass (`100%`), `20/20` off-diagonal independent (`100%`) |

---

## Installation Instructions

Run inside Linux / WSL2 Ubuntu with Docker Engine active:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"

# Isolated Harbor 0.25.0 environment
uv venv --python 3.12 ~/.venvs/harbor025
uv pip install --python ~/.venvs/harbor025/bin/python "harbor~=0.25.0"
```

## Environment Configuration

```bash
cp .env.example .env
# Edit .env and set GEMINI_API_KEY and GEMINI_MODEL=gemini-2.5-flash
```

## One-Command Execution

```bash
.venv/bin/python -m traceforge.main \
  --repo pallets/click \
  --commit cf19179 \
  --count 12 \
  --target-valid 5 \
  --output generated_tasks \
  --skip-frontier
```

## Task Package Structure

```text
generated_tasks/<task_id>/
├── task.toml                  # Harbor v0.25.x config with 40-char base_commit
├── instruction.md             # Only requirement document visible to evaluated agent
├── evidence.json              # Full Evidence Graph provenance
├── environment/
│   └── Dockerfile             # FROM click-base:cf19179 (no tests/ or solution/)
├── solution/
│   └── solve.sh               # Isolated reference implementation (0755)
└── tests/
    ├── test.sh                # Regression + proportional feature reward runner (0755)
    ├── test_outputs.py        # Isolated behavioral pytest suite
    ├── fail_to_pass.json      # Feature test nodeids
    └── pass_to_pass.json      # Baseline regression metadata
```

## Validation Instructions

```bash
# Run unit tests
.venv/bin/pytest tests/unit/ -v

# Run official Harbor 0.25.0 NOP & Oracle checks on a task
~/.venvs/harbor025/bin/harbor run -p generated_tasks/click_cf19179_002 -a nop -k 1 -o /tmp/nop_out --no-delete -y
~/.venvs/harbor025/bin/harbor run -p generated_tasks/click_cf19179_002 -a oracle -k 1 -o /tmp/oracle_out --no-delete -y
```

## Reports and Evidence

- [reports/REPORT.md](reports/REPORT.md) — Human-readable survival funnel, task table, and $5 \times 5$ matrix
- [reports/validation_report.json](reports/validation_report.json) — Full machine-readable Evidence Graph & gate telemetry
- [reports/metrics.csv](reports/metrics.csv) — Tabular per-task gate metrics
- [reports/compliance_audit.md](reports/compliance_audit.md) — Hackathon guideline compliance audit
- [reports/FINAL_PRE_DEMO_AUDIT.md](reports/FINAL_PRE_DEMO_AUDIT.md) — 12-point pre-demo verification audit

## Dashboard Instructions

```bash
.venv/bin/uvicorn dashboard:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` for the read-only 6-Gate Survival Funnel, Task Telemetry, and $5 \times 5$ Discrimination Matrix viewer.

## Demo Walkthrough

See [DEMO_SCRIPT.md](DEMO_SCRIPT.md) for the step-by-step presentation script and terminal/UI commands.

## Security and Isolation

- **Zero Host Execution:** LLM-generated `solve.sh`, `test.sh`, and `test_outputs.py` run exclusively inside ephemeral Docker containers (`--rm --network none`).
- **Path & Command Safety:** All workspace paths are validated with `Path.resolve()` (`resolve_within`), and subprocesses use argument arrays (`shell=False`).
- **Secret Hygiene:** `GEMINI_API_KEY` is read from `.env` / environment variables only, redacted in logs, and excluded via [.gitignore](.gitignore).

## Technology Stack

- **Orchestration & Analysis:** Python 3.12, `ast`, `sys.settrace`, Pydantic v2, PyYAML, `uv`
- **Synthesis:** Google Gemini (`gemini-2.5-flash`) with `responseSchema` & bounded retries
- **Containers & Harness:** Docker Engine (`29.1.3`), Harbor (`0.25.0`)
- **UI & Testing:** FastAPI, Uvicorn, Tailwind CDN, `pytest`

## Limitations

- **Frontier Calibration (`NOT_RUN`):** Gate 6 (`terminus-2` solve-rate band `0% < r <= 70%`) was skipped via `--skip-frontier` and is explicitly reported as `NOT_RUN`, not `PASS`.
- **Walkthrough Video:** Not yet recorded; [DEMO_SCRIPT.md](DEMO_SCRIPT.md) provides the verified recording script.

## License and Attribution

- TraceForge is released under the [MIT License](LICENSE).
- Target benchmark tasks are derived from [pallets/click](https://github.com/pallets/click) (BSD-3-Clause License).
