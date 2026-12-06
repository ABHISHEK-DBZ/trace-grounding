# Architecture: TraceForge

## 1. System Overview

TraceForge is structured as a modular Python package (`src/traceforge/`) with strict boundaries between **Repository Snapshotting**, **Static & Dynamic Analysis**, **Role-Isolated LLM Synthesis**, **Harbor Packaging**, **Containerized Adversarial Verification**, **Cross-Task Evaluation**, and **Reporting / Inspection**.

```text
+-----------------------------------------------------------------------------+
|                        TraceForge Orchestrator (main.py)                    |
|                     Resumable State: artifacts/run_state.json               |
+------+-------------------+-------------------+-------------------+----------+
       |                   |                   |                   |
       v                   v                   v                   v
+-------------+     +-------------+     +-------------+     +-------------+
| 1. Repo &   |     | 2. Analysis |     | 3. 3-Role   |     | 4. Harbor   |
| Snapshot    | --> | AST + Trace | --> | Isolated    | --> | Packager    |
| (Pinned SHA)|     | + Coverage  |     | Synthesis   |     | (v0.25.x+)  |
+-------------+     +-------------+     +-------------+     +-------------+
                                                                   |
       +-----------------------------------------------------------+
       v
+-----------------------------------------------------------------------------+
|                5. Containerized 6-Gate Adversarial Verifier                 |
|  G1: nop (0.0) -> G2: oracle (1.0) -> G3: Regression -> G4: 3x Stability   |
|  -> G5: AST Mutation (>=80% kill) -> G6: Frontier Calibration (0% < r <=70%)|
+----------------------------------+------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------------+
|         6. N x N Discrimination Matrix & Reporting & Read-Only UI           |
|  validation_report.json | REPORT.md | metrics.csv | dashboard.py (FastAPI)  |
+-----------------------------------------------------------------------------+
```

---

## 2. The Evidence Graph Schema

Every generated task carries an immutable `evidence.json` (and is aggregated into `reports/validation_report.json`) linking:
- `task_id`: Unique deterministic identifier (e.g., `click_cf19179_001`)
- `provenance`:
  - `repo_url`, `repo_name`, `commit_sha` (full 40-char SHA)
  - `generator_model`, `prompt_version`, `schema_version`
  - `created_at` (ISO-8601 UTC)
- `seam`:
  - `file_path`, `symbol_name`, `line_number`
  - `call_count`, `fan_out`, `fan_in`, `coverage_pct`, `composite_score`
- `archetype`: One of the 4 defined behavioral archetypes
- `contract_hash`: SHA-256 of frozen `TaskContract`
- `audit`: `TestAuditResult` (passed/failed, forbidden pattern checks)
- `novelty`: `NoveltyResult` (similarity score, duplicate check)
- `gates`:
  - `gate_1_nop`: `{status, score, log_path}`
  - `gate_2_oracle`: `{status, score, log_path}`
  - `gate_3_regression`: `{status, total_tests, failed_tests, duration_sec}`
  - `gate_4_stability`: `{status, runs, passes}`
  - `gate_5_mutation`: `{status, total_mutants, killed_mutants, kill_rate}`
  - `gate_6_frontier`: `{status, agent, model, k, solve_rate}`

---

## 3. Role Isolation Model (Synthesis)

To prevent test-to-solution leakage:
1. **Contract Architect** sees ONLY `SeamCandidate` + baseline source snippet -> produces `TaskContract` (`target_file`, `api_contract`, `instruction_md`).
2. **Isolated Test Writer** sees ONLY `api_contract` + baseline source snippet -> produces `tests/test_outputs.py`. Never sees `instruction_md` or `solve.sh`.
3. **Isolated Reference Developer** sees ONLY `instruction_md` + baseline source snippet -> produces `solution/solve.sh`. Never sees `test_outputs.py`.
4. **Test Auditor** inspects `test_outputs.py` statically to reject source-grep/regex/AST-inspection tests or trivial assertions.

---

## 4. Container Isolation & Execution Boundary

- **Unified WSL2 Ubuntu Execution Environment:** Python orchestration, `uv`, `harbor`, `docker` CLI, Docker Engine (`29.1.3`), and TraceForge all run natively inside WSL2 Ubuntu against the single canonical project directory (`<repo-root>`).
- **Container Runtime:**
  - Base image (`<repo>-base:<short_sha>`) caches Python + `pytest` + editable repo install.
  - All untrusted scripts run inside `docker run --rm --network none --memory 2g --cpus 1 ...` with explicit timeouts.
  - Harbor trials (`nop`, `oracle`, `terminus-2`) run in isolated Harbor containers from the same WSL2 Linux environment.

---

## 5. Resumable State Persistence

`artifacts/run_state.json` tracks:
- `run_id`, `repo`, `commit_sha`, `status`
- `seams_discovered`: boolean + path
- `tasks`: map of `task_id -> {stage, status, gate_results}`
Allowing interrupted runs to resume from the last completed phase or gate without re-running expensive LLM calls or already-passed container trials.
