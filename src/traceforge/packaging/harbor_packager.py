from __future__ import annotations

import ast
import json
import os
import stat
from pathlib import Path

from traceforge.synthesis.schemas import SynthesizedTask
from traceforge.utils.paths import normalize_lf, resolve_within


def _toml_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def extract_feature_test_nodeids(test_outputs_py: str) -> list[str]:
    """Extract pytest nodeids from test_outputs.py for fail_to_pass.json."""
    try:
        tree = ast.parse(test_outputs_py)
    except SyntaxError:
        return []
    nodeids: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            nodeids.append(f"/tests/test_outputs.py::{node.name}")
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test_"):
                    nodeids.append(f"/tests/test_outputs.py::{node.name}::{item.name}")
    return nodeids


def build_task_toml(task: SynthesizedTask) -> str:
    """Render Harbor v0.25.x compatible task.toml with full 40-char base_commit."""
    tags = [
        "python",
        task.provenance.repo_name.lower(),
        task.contract.archetype,
    ]
    tags_toml = ", ".join(f'"{_toml_escape(t)}"' for t in tags)
    base_commit = _toml_escape(task.provenance.commit_sha)
    return (
        'version = "1.0"\n\n'
        "[metadata]\n"
        'author_name = "TraceForge"\n'
        'author_email = "traceforge@example.com"\n'
        'difficulty = "medium"\n'
        'category = "software-engineering"\n'
        f'base_commit = "{base_commit}"\n'
        f"tags = [{tags_toml}]\n\n"
        "[verifier]\n"
        "timeout_sec = 300.0\n\n"
        "[agent]\n"
        "timeout_sec = 300.0\n\n"
        "[environment]\n"
        "build_timeout_sec = 300.0\n"
        "cpus = 1\n"
        'memory = "2G"\n'
        'storage = "4G"\n'
    )


def build_test_sh() -> str:
    """Render tests/test.sh implementing official regression + proportional feature rewards."""
    return (
        "#!/usr/bin/env bash\n"
        "set -uo pipefail\n"
        "mkdir -p /logs/verifier\n\n"
        "# 1. Run existing baseline regression suite (any failure -> reward 0.0)\n"
        "if [ -d /app/tests ]; then\n"
        "  if ! pytest -q --tb=no /app/tests > /logs/verifier/regression.log 2>&1; then\n"
        "    echo 0.0 > /logs/verifier/reward.txt\n"
        "    exit 0\n"
        "  fi\n"
        "fi\n\n"
        "# 2. Run feature tests and compute proportional reward (passed / total)\n"
        "pytest -q --tb=short /tests/test_outputs.py > /logs/verifier/pytest.log 2>&1\n"
        "python3 - << 'EOF'\n"
        "import re, pathlib\n"
        "log = pathlib.Path('/logs/verifier/pytest.log').read_text(encoding='utf-8', errors='replace')\n"
        "def _cnt(pat):\n"
        "    m = re.findall(pat, log)\n"
        "    return int(m[-1]) if m else 0\n"
        "passed = _cnt(r'(\\d+)\\s+passed')\n"
        "failed = _cnt(r'(\\d+)\\s+failed')\n"
        "errors = _cnt(r'(\\d+)\\s+errors?')\n"
        "total = passed + failed + errors\n"
        "reward = round(passed / total, 4) if total > 0 else 0.0\n"
        "pathlib.Path('/logs/verifier/reward.txt').write_text(f'{reward}\\n', encoding='utf-8')\n"
        "EOF\n"
    )


def package_harbor_task(
    task: SynthesizedTask,
    *,
    output_dir: Path,
    base_image: str,
) -> Path:
    """Emit an official Harbor v0.25.x compatible task directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    task_dir = resolve_within(output_dir, task.contract.task_id)

    env_dir = task_dir / "environment"
    sol_dir = task_dir / "solution"
    tests_dir = task_dir / "tests"
    for d in (env_dir, sol_dir, tests_dir):
        d.mkdir(parents=True, exist_ok=True)

    (task_dir / "task.toml").write_text(build_task_toml(task), encoding="utf-8")
    (task_dir / "instruction.md").write_text(
        normalize_lf(task.contract.instruction_md).rstrip() + "\n",
        encoding="utf-8",
    )
    (env_dir / "Dockerfile").write_text(
        f"FROM {base_image}\nWORKDIR /app\n",
        encoding="utf-8",
    )

    solve_path = sol_dir / "solve.sh"
    solve_path.write_text(
        normalize_lf(task.solution.solve_sh).rstrip() + "\n",
        encoding="utf-8",
    )
    os.chmod(solve_path, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)

    test_sh_path = tests_dir / "test.sh"
    test_sh_path.write_text(build_test_sh(), encoding="utf-8")
    os.chmod(test_sh_path, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)

    (tests_dir / "test_outputs.py").write_text(
        normalize_lf(task.tests.test_outputs_py).rstrip() + "\n",
        encoding="utf-8",
    )

    fail_to_pass = extract_feature_test_nodeids(task.tests.test_outputs_py)
    (tests_dir / "fail_to_pass.json").write_text(
        json.dumps(fail_to_pass, indent=2),
        encoding="utf-8",
    )

    pass_to_pass = {
        "repo_name": task.provenance.repo_name,
        "base_commit": task.provenance.commit_sha,
        "regression_paths": ["/app/tests"],
    }
    (tests_dir / "pass_to_pass.json").write_text(
        json.dumps(pass_to_pass, indent=2),
        encoding="utf-8",
    )

    evidence = {
        "task_id": task.contract.task_id,
        "provenance": task.provenance.model_dump(),
        "seam": task.seam.model_dump(),
        "archetype": task.contract.archetype,
        "target_file": task.contract.target_file,
        "contract_hash": task.contract.contract_hash,
        "audit": task.audit.model_dump(),
        "novelty": task.novelty.model_dump() if task.novelty else None,
    }
    (task_dir / "evidence.json").write_text(
        json.dumps(evidence, indent=2),
        encoding="utf-8",
    )
    return task_dir
