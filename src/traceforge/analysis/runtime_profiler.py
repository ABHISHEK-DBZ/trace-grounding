from __future__ import annotations

import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Optional

from pydantic import BaseModel

from traceforge.utils.logging import get_logger
from traceforge.utils.subprocess import run_command

logger = get_logger(__name__)


class RuntimeNodeStats(BaseModel):
    """Runtime call statistics for a single repo function."""

    file_path: str
    function_name: str
    line_number: int
    call_count: int
    fan_out: int
    fan_in: int
    callees: list[str]


class RuntimeTraceResult(BaseModel):
    """Aggregated dynamic call-graph output from pytest execution."""

    repo_root: str
    total_traced_calls: int
    unique_functions: int
    nodes: dict[str, RuntimeNodeStats]


_TRACE_HARNESS_CODE = r'''
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
import pytest

repo_root = Path(sys.argv[1]).resolve()
out_file = Path(sys.argv[2])
test_subdir = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else ""

call_counts = defaultdict(int)
edges = defaultdict(set)
fan_in_sets = defaultdict(set)
node_lines = {}
seen_files_cache = {}

def _classify_file(filename: str):
    cached = seen_files_cache.get(filename)
    if cached is not None:
        return cached
    if not filename or filename.startswith("<"):
        seen_files_cache[filename] = False
        return False
    try:
        p = Path(filename).resolve()
        rel = p.relative_to(repo_root)
    except Exception:
        seen_files_cache[filename] = False
        return False
    parts = rel.parts
    if any(part.startswith(".") or part in ("tests", "test", "__pycache__", "build", "dist", "docs") for part in parts):
        seen_files_cache[filename] = False
        return False
    if rel.name.startswith("test_") or rel.name == "conftest.py":
        seen_files_cache[filename] = False
        return False
    rel_posix = rel.as_posix()
    seen_files_cache[filename] = rel_posix
    return rel_posix

def _trace(frame, event, arg):
    if event != "call":
        return None
    code = frame.f_code
    name = code.co_name
    if name.startswith("_") or name.startswith("<"):
        return None
    rel_path = _classify_file(code.co_filename)
    if not rel_path:
        return None

    callee_key = f"{rel_path}::{name}"
    call_counts[callee_key] += 1
    if callee_key not in node_lines:
        node_lines[callee_key] = code.co_firstlineno

    caller = frame.f_back
    if caller is not None:
        c_code = caller.f_code
        c_name = c_code.co_name
        if not c_name.startswith("_") and not c_name.startswith("<"):
            c_rel = _classify_file(c_code.co_filename)
            if c_rel:
                caller_key = f"{c_rel}::{c_name}"
                if caller_key != callee_key:
                    edges[caller_key].add(callee_key)
                    fan_in_sets[callee_key].add(caller_key)
    return None

pytest_args = ["-q", "--tb=no"]
if test_subdir:
    pytest_args.append(str(repo_root / test_subdir))
else:
    pytest_args.append(str(repo_root))

os.chdir(str(repo_root))
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))
sys.settrace(_trace)
try:
    pytest.main(pytest_args)
finally:
    sys.settrace(None)

nodes = {}
for key, count in call_counts.items():
    file_path, func_name = key.split("::", 1)
    callees = sorted(edges.get(key, set()))
    nodes[key] = {
        "file_path": file_path,
        "function_name": func_name,
        "line_number": node_lines.get(key, 1),
        "call_count": count,
        "fan_out": len(callees),
        "fan_in": len(fan_in_sets.get(key, set())),
        "callees": callees,
    }

payload = {
    "repo_root": str(repo_root),
    "total_traced_calls": sum(call_counts.values()),
    "unique_functions": len(nodes),
    "nodes": nodes,
}
out_file.parent.mkdir(parents=True, exist_ok=True)
out_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
'''


def run_runtime_profiler(
    repo_path: Path,
    *,
    image_tag: Optional[str] = None,
    python_executable: str = sys.executable,
    test_subdir: str = "",
    timeout_sec: int = 180,
) -> RuntimeTraceResult:
    """Execute pytest under sys.settrace inside Docker (preferred) or local Python."""
    with tempfile.TemporaryDirectory(prefix="traceforge_trace_") as tmp:
        tmp_dir = Path(tmp)
        harness_file = tmp_dir / "run_trace.py"
        out_file = tmp_dir / "trace_out.json"
        harness_file.write_text(_TRACE_HARNESS_CODE, encoding="utf-8")

        if image_tag:
            logger.info("Running sys.settrace runtime profiler in Docker %s", image_tag)
            cmd = [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--memory",
                "2g",
                "--cpus",
                "1",
                "-v",
                f"{tmp_dir}:/trace_tmp",
                image_tag,
                "python",
                "/trace_tmp/run_trace.py",
                "/app",
                "/trace_tmp/trace_out.json",
                test_subdir,
            ]
        else:
            logger.info("Running sys.settrace runtime profiler via %s", python_executable)
            cmd = [
                python_executable,
                str(harness_file),
                str(repo_path.resolve()),
                str(out_file),
                test_subdir,
            ]

        res = run_command(cmd, timeout_sec=timeout_sec, check=False)
        if not out_file.exists():
            raise RuntimeError(
                f"Runtime profiler did not produce output (rc={res.returncode}):\n"
                f"{res.stdout[-500:]}\n{res.stderr[-500:]}"
            )

        data = json.loads(out_file.read_text(encoding="utf-8"))
        return RuntimeTraceResult(**data)
