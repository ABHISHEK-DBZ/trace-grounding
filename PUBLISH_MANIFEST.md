# TraceForge Publishing Manifest

This manifest classifies every file and directory in the workspace into **MUST PUBLISH**, **OPTIONAL**, and **MUST EXCLUDE** prior to publishing to `https://github.com/ABHISHEK-DBZ/trace-grounding.git` (`main`).

---

## A. MUST PUBLISH

- **Root & Packaging:**
  - `README.md`
  - `LICENSE`
  - `.gitignore`
  - `.env.example`
  - `pyproject.toml`
  - `Dockerfile.base`
  - `PUBLISH_MANIFEST.md`
  - `dashboard.py`
- **Documentation:**
  - `PRD.md`
  - `PLAN.md`
  - `ARCHITECTURE.md`
  - `DECISIONS.md`
  - `TECHNICAL_EXPLANATION.md`
  - `DEMO_SCRIPT.md`
- **Source, Config & Tests:**
  - `src/` (`src/traceforge/...`)
  - `config/` (`config/settings.py`, `config/archetypes.yaml`)
  - `tests/` (`tests/unit/...`, `tests/integration/...`)
- **Five Validated Benchmark Task Packages (`generated_tasks/`):**
  - `generated_tasks/click_cf19179_002/`
  - `generated_tasks/click_cf19179_003/`
  - `generated_tasks/click_cf19179_011/`
  - `generated_tasks/click_cf19179_013/`
  - `generated_tasks/click_cf19179_054/`
- **Reports & Curated Evidence:**
  - `reports/REPORT.md`
  - `reports/validation_report.json`
  - `reports/metrics.csv`
  - `reports/compliance_audit.md`
  - `reports/FINAL_PRE_DEMO_AUDIT.md`
  - `artifacts/baseline_click_cf19179.json`
  - `artifacts/seams_click_cf19179.json`

## B. OPTIONAL (Excluded Here to Keep Repo Focused)
- `walkthrough.md` (covered by `TECHNICAL_EXPLANATION.md` and `DEMO_SCRIPT.md`)

## C. MUST EXCLUDE (Enforced via `.gitignore`)
- `.env`, `*.env.local`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `credentials.json`, `service-account*.json`
- `.venv/`, `.venv*/`, `venv/`, `env/`
- `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`
- `logs/`, `trials/`, `jobs/`, `*.log`, `tmp/`, `temporary/`
- `target_repos/` (target repositories are cloned from their pinned commit SHA at runtime)
- `artifacts/run_state.json`, `artifacts/baseline_itsdangerous_*`, `artifacts/secret_scan.py`
- The 44 rejected/unvalidated candidate directories under `generated_tasks/`
