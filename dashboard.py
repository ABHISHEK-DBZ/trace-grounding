from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from traceforge.utils.paths import PathTraversalError, resolve_within


def create_app(
    *,
    report_path: Path = Path("reports/validation_report.json"),
    tasks_dir: Path = Path("generated_tasks"),
) -> FastAPI:
    """Create the read-only TraceForge Inspector FastAPI application."""
    app = FastAPI(title="TraceForge Inspector", version="0.1.0")

    def _load_report() -> dict[str, Any]:
        if not report_path.exists():
            return {}
        try:
            data = json.loads(report_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/report")
    def get_report() -> dict[str, Any]:
        return _load_report()

    @app.get("/api/tasks")
    def list_tasks() -> list[dict[str, Any]]:
        if not tasks_dir.exists():
            return []
        items: list[dict[str, Any]] = []
        for entry in sorted(tasks_dir.iterdir()):
            if not entry.is_dir():
                continue
            ev_file = entry / "evidence.json"
            ev: dict[str, Any] = {}
            if ev_file.exists():
                try:
                    ev = json.loads(ev_file.read_text(encoding="utf-8"))
                except Exception:
                    ev = {}
            items.append(
                {
                    "task_id": entry.name,
                    "archetype": ev.get("archetype", "unknown"),
                    "target_file": ev.get("target_file", ""),
                    "contract_hash": ev.get("contract_hash", ""),
                }
            )
        return items

    @app.get("/api/tasks/{task_id}")
    def get_task_detail(task_id: str) -> dict[str, Any]:
        try:
            task_dir = resolve_within(tasks_dir, task_id)
        except PathTraversalError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not task_dir.is_dir():
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

        def _read_opt(rel: str) -> str:
            p = task_dir / rel
            return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""

        ev_raw = _read_opt("evidence.json")
        try:
            evidence = json.loads(ev_raw) if ev_raw else {}
        except Exception:
            evidence = {}

        return {
            "task_id": task_id,
            "instruction_md": _read_opt("instruction.md"),
            "solve_sh": _read_opt("solution/solve.sh"),
            "test_outputs_py": _read_opt("tests/test_outputs.py"),
            "evidence": evidence,
        }

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        rep = _load_report()
        funnel = rep.get("funnel") or {}
        tasks = rep.get("tasks") or []
        disc = rep.get("discrimination") or {}
        matrix = disc.get("matrix") or []
        matrix_ids = disc.get("task_ids") or []

        funnel_rows = "".join(
            f"<div class='bg-slate-800 p-3 rounded border border-slate-700'>"
            f"<div class='text-xs text-slate-400 uppercase'>{html.escape(label)}</div>"
            f"<div class='text-2xl font-bold text-emerald-400'>{funnel.get(key, 0)}</div>"
            f"</div>"
            for label, key in [
                ("Generated", "generated"),
                ("Audited", "audited"),
                ("Novel", "novel"),
                ("G1 nop", "gate_1_nop"),
                ("G2 oracle", "gate_2_oracle"),
                ("G3 Regr", "gate_3_regression"),
                ("G4 Stab", "gate_4_stability"),
                ("G5 Mut", "gate_5_mutation"),
                ("Passed", "passed"),
            ]
        )

        task_rows = "".join(
            f"<tr class='border-b border-slate-800'>"
            f"<td class='py-2 px-3 font-mono text-sm'>{html.escape(str(t.get('task_id', '')))}</td>"
            f"<td class='py-2 px-3 text-sm'>{html.escape(str(t.get('overall_status', 'NOT_RUN')))}</td>"
            f"<td class='py-2 px-3 text-sm text-rose-300'>{html.escape(str(t.get('failed_gate') or '-'))}</td>"
            f"<td class='py-2 px-3 text-sm'>{html.escape(str((t.get('gate_5_mutation') or {}).get('kill_rate', '-')))}</td>"
            f"<td class='py-2 px-3 text-sm'>{html.escape(str((t.get('gate_6_frontier') or {}).get('status', 'NOT_RUN')))}</td>"
            f"</tr>"
            for t in tasks
        ) or "<tr><td colspan='5' class='py-4 text-center text-slate-500'>No task verification records yet.</td></tr>"

        matrix_html = ""
        if matrix and matrix_ids:
            header = "".join(f"<th class='p-2 text-xs font-mono'>{html.escape(str(tid))}</th>" for tid in matrix_ids)
            body = ""
            for i, row in enumerate(matrix):
                tid = matrix_ids[i] if i < len(matrix_ids) else str(i)
                cells = "".join(
                    f"<td class='p-2 text-center font-mono text-xs {'bg-emerald-700/60' if v == 1 else 'bg-slate-800'}'>{v}</td>"
                    for v in row
                )
                body += f"<tr><td class='p-2 text-xs font-mono'>{html.escape(str(tid))}</td>{cells}</tr>"
            matrix_html = f"<table class='w-full border-collapse'><thead><tr><th></th>{header}</tr></thead><tbody>{body}</tbody></table>"
        else:
            matrix_html = "<p class='text-slate-500 text-sm'>No N x N discrimination matrix recorded yet.</p>"

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>TraceForge Inspector</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen p-8">
  <div class="max-w-6xl mx-auto space-y-8">
    <header class="flex items-center justify-between border-b border-slate-800 pb-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight">TraceForge Inspector</h1>
        <p class="text-sm text-slate-400">Read-Only Evidence Graph &amp; 6-Gate Verification Viewer</p>
      </div>
      <div class="text-right text-xs text-slate-400">
        <div>Run: <span class="font-mono text-slate-200">{html.escape(str(rep.get('run_id', 'none')))}</span></div>
        <div>Status: <span class="font-mono text-emerald-400">{html.escape(str(rep.get('status', 'NOT_RUN')))}</span></div>
      </div>
    </header>
    <section>
      <h2 class="text-lg font-semibold mb-3">6-Gate Survival Funnel</h2>
      <div class="grid grid-cols-3 md:grid-cols-9 gap-3">{funnel_rows}</div>
    </section>
    <section>
      <h2 class="text-lg font-semibold mb-3">Task Gate Telemetry</h2>
      <div class="bg-slate-900 rounded border border-slate-800 overflow-x-auto">
        <table class="w-full text-left">
          <thead class="bg-slate-800/70 text-xs uppercase text-slate-400">
            <tr><th class="py-2 px-3">Task ID</th><th class="py-2 px-3">Status</th><th class="py-2 px-3">Failed Gate</th><th class="py-2 px-3">Mutation Kill</th><th class="py-2 px-3">Frontier</th></tr>
          </thead>
          <tbody>{task_rows}</tbody>
        </table>
      </div>
    </section>
    <section>
      <h2 class="text-lg font-semibold mb-3">N x N Cross-Task Discrimination Matrix</h2>
      <div class="bg-slate-900 p-4 rounded border border-slate-800 overflow-x-auto">{matrix_html}</div>
    </section>
  </div>
</body>
</html>"""

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
