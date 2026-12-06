# TraceForge — Final Pre-Demo Audit

**Audit Date:** 2026-12-06  
**Mode:** Read-Only Verification (no modules modified, no new generation run)  

---

## 12-Point Verification Matrix

| # | Requirement | Status | Exact Artifact / Command Evidence | Discrepancy / Note | Needs Correction? |
|---|---|---|---|---|---|
| 1 | **Harbor 0.25.0 & Docker WSL2 Integration** | **PASS** | `~/.venvs/harbor025/bin/harbor --version` -> `0.25.0`; `docker --version` -> `Docker version 29.1.3` | None | No |
| 2 | **Click Full Base Commit SHA & Clean Baseline** | **PASS** | `artifacts/baseline_click_cf19179.json`: `commit_sha = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"`, `passed = 2434, failed = 0, errors = 0, skipped = 24, xfailed = 1` | None | No |
| 3 | **All 5 Final Task Packages & Required Files** | **PASS** | `generated_tasks/click_cf19179_{002,003,011,013,054}` each contain all 9 required files (`task.toml`, `instruction.md`, `environment/Dockerfile`, `solution/solve.sh`, `tests/test.sh`, `tests/test_outputs.py`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`, `evidence.json`) | `generated_tasks/` holds 49 audited candidate dirs total; only the 5 `PASS` dirs are in the final benchmark set | No (expected from `Audited = 49, Passed = 5`) |
| 4 | **Full 40-char `base_commit` in Every `task.toml`** | **PASS** | `tomllib.loads` verified `metadata.base_commit == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"` in all 5 tasks | None | No |
| 5 | **`fail_to_pass.json` & `pass_to_pass.json` in Every Task** | **PASS** | `fail_to_pass.json` has `3, 4, 3, 3, 3` feature nodeids respectively; `pass_to_pass.json` matches `base_commit` in all 5 tasks | None | No |
| 6 | **Actual NOP `0.0` & Oracle `1.0` Results** | **PASS** | `reports/validation_report.json` & `artifacts/run_state.json`: all 5 tasks have `gate_1_nop.reward == 0.0` and `gate_2_oracle.reward == 1.0` | None | No |
| 7 | **3-Run Stability & Individual Mutation Results** | **PASS** | `reports/validation_report.json`: all 5 tasks have `gate_3_regression.passed == 2434` (`new_failures=[]`), `gate_4_stability.passes == 3`, and `gate_5_mutation` = `8/8` (`1.0`) | Gate 6 (`gate_6_frontier`) is `NOT_RUN` (`--skip-frontier`) | No |
| 8 | **Real 5x5 Discrimination Matrix** | **PASS** | `reports/validation_report.json` & `reports/REPORT.md`: `task_ids = ['click_cf19179_002', 'click_cf19179_003', 'click_cf19179_011', 'click_cf19179_013', 'click_cf19179_054']`, `diagonal_pass_rate = 1.0`, `off_diagonal_independence_rate = 1.0` | None | No |
| 9 | **Gemini Live Generation & 3-Role Isolation Evidence** | **PASS** | `evidence.json` in all 5 tasks records `generator_model = "gemini-2.5-flash"`; `tests/unit/test_synthesis.py` verifies prompt isolation (`5 passed`) | None | No |
| 10 | **Final Docs (`README.md`, `TECHNICAL_EXPLANATION.md`, `DEMO_SCRIPT.md`)** | **PASS** | All 3 files exist at project root and match observed architecture/paths | None | No |
| 11 | **`.env` / API-Key Exclusion from Git** | **PASS** (gitignore) / **NOT_RUN** (git repo) | `.gitignore` includes `.env` on line 1 | Project root is not yet initialized as a `.git` repository (`is_git_repo: False`). If initializing Git before submission, run `git init` and verify `git status` does not list `.env` | Optional (`git init` if submitting via Git) |
| 12 | **Dashboard Endpoints & Report Rendering** | **PASS** | FastAPI `TestClient(app)` returned HTTP `200` on `/health`, `/`, `/api/report`, `/api/tasks`, `/api/tasks/click_cf19179_002` | Live `uvicorn` daemon not left running; start before recording | No |

---

## Cross-Check Summary (`REPORT.md` vs `validation_report.json` vs `run_state.json` vs `generated_tasks/`)
- **Zero contradictions found:**
  - `validation_report.json` (`status="PASS"`, `funnel.passed=5`), `REPORT.md`, and `run_state.json` all agree on the exact same 5 passing task IDs (`click_cf19179_002`, `click_cf19179_003`, `click_cf19179_011`, `click_cf19179_013`, `click_cf19179_054`).
  - Gate 6 (`gate_6_frontier`) is consistently recorded as `NOT_RUN` across all 5 tasks.

---

## Final Demo-Ready Commands & Screens for Presenter

### 1. Terminal Commands (Run in WSL2 Ubuntu at `<repo-root>`)
```bash
# Screen 1: Harbor 0.25.0, Docker, and Clean Click Baseline
~/.venvs/harbor025/bin/harbor --version
docker --version
cat artifacts/baseline_click_cf19179.json

# Screen 2: Dynamic sys.settrace Seam Discovery
head -n 35 artifacts/seams_click_cf19179.json

# Screen 3: Inspect Validated Official Task Package
ls -la generated_tasks/click_cf19179_002/
cat generated_tasks/click_cf19179_002/task.toml
cat generated_tasks/click_cf19179_002/tests/fail_to_pass.json

# Screen 4: Live Official Harbor 0.25.0 NOP (0.0) & Oracle (1.0)
~/.venvs/harbor025/bin/harbor run -p generated_tasks/click_cf19179_002 -a nop -k 1 -o /tmp/demo_nop --no-delete -y
~/.venvs/harbor025/bin/harbor run -p generated_tasks/click_cf19179_002 -a oracle -k 1 -o /tmp/demo_oracle --no-delete -y

# Screen 5: Survival Funnel & 5x5 Discrimination Matrix Report
cat reports/REPORT.md

# Screen 6: Start Read-Only FastAPI Inspector UI
.venv/bin/uvicorn dashboard:app --host 127.0.0.1 --port 8000
```

### 2. Browser Screen
- Open `http://127.0.0.1:8000` to display the **6-Gate Survival Funnel**, **Task Gate Telemetry**, and **5x5 N x N Cross-Task Discrimination Matrix**.
