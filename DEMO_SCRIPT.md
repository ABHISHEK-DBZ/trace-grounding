# TraceForge Demo & Walkthrough Video Script

**Target Duration:** 3–5 minutes  
**Environment:** WSL2 Ubuntu (`<repo-root>`)

---

## 1. Environment & Baseline Proof (0:00 – 0:45)
Show unified WSL2 environment, Harbor `0.25.0`, Docker `29.1.3`, and the pinned Click baseline:
```bash
~/.venvs/harbor025/bin/harbor --version
docker --version
cat artifacts/baseline_click_cf19179.json
```
Highlight: `click` pinned at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, `2434 passed, 0 failed`.

## 2. Dynamic Runtime Seam Discovery (0:45 – 1:30)
Show `artifacts/seams_click_cf19179.json`:
```bash
head -n 35 artifacts/seams_click_cf19179.json
```
Explain how `sys.settrace` over Click's live `pytest` suite ranks seams by runtime `call_count`, `fan_out`, `fan_in`, and coverage.

## 3. 3-Role Isolated Synthesis & Harbor Packaging (1:30 – 2:30)
Inspect one validated task in `generated_tasks/`:
```bash
ls -la generated_tasks/click_cf19179_002/
cat generated_tasks/click_cf19179_002/task.toml
cat generated_tasks/click_cf19179_002/tests/fail_to_pass.json
```
Show `base_commit`, `instruction.md` (outcome-only), `solution/solve.sh`, and `tests/test_outputs.py`.

## 4. Official Harbor 0.25.0 NOP & Oracle Execution (2:30 – 3:30)
Run live `harbor 0.25.0` on a generated task:
```bash
~/.venvs/harbor025/bin/harbor run -p generated_tasks/click_cf19179_002 -a nop -k 1 -o /tmp/demo_nop --no-delete -y
~/.venvs/harbor025/bin/harbor run -p generated_tasks/click_cf19179_002 -a oracle -k 1 -o /tmp/demo_oracle --no-delete -y
```
Show `reward.txt` (`0.0` for `nop`, `1.0` for `oracle`).

## 5. Validation Report, 5x5 Matrix & Inspector UI (3:30 – 4:30)
Show `reports/REPORT.md` and launch the read-only FastAPI inspector:
```bash
cat reports/REPORT.md
.venv/bin/uvicorn dashboard:app --host 127.0.0.1 --port 8000
```
Open `http://127.0.0.1:8000` in browser to show the 6-Gate Survival Funnel, Task Telemetry, and N x N Discrimination Matrix.
