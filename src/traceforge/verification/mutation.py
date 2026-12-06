from __future__ import annotations

import ast
import copy
import difflib
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel

from traceforge.utils.logging import get_logger
from traceforge.utils.paths import resolve_within
from traceforge.utils.subprocess import run_command
from traceforge.verification.harbor_adapter import StatusType

logger = get_logger(__name__)


@dataclass
class MutantCandidate:
    """A single AST-mutated source variant."""

    mutant_id: int
    description: str
    line_number: int
    source_code: str


class MutationGateResult(BaseModel):
    """Gate 5 AST mutation testing result."""

    status: StatusType
    total_mutants: int = 0
    killed_mutants: int = 0
    kill_rate: float = 0.0
    threshold: float = 0.80
    detail: str = ""


def _changed_line_numbers(original_src: str, patched_src: str) -> set[int]:
    orig_lines = original_src.splitlines()
    patch_lines = patched_src.splitlines()
    sm = difflib.SequenceMatcher(None, orig_lines, patch_lines)
    changed: set[int] = set()
    for tag, _, _, j1, j2 in sm.get_opcodes():
        if tag in ("replace", "insert"):
            for ln in range(j1 + 1, j2 + 1):
                changed.add(ln)
    return changed


_CMP_FLIPS = {
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Lt: ast.GtE,
    ast.GtE: ast.Lt,
    ast.LtE: ast.Gt,
    ast.Gt: ast.LtE,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
}


def generate_ast_mutants(
    original_src: str,
    patched_src: str,
    *,
    max_mutants: int = 8,
) -> list[MutantCandidate]:
    """Generate non-equivalent AST mutants, prioritizing lines changed by solve.sh."""
    tree = ast.parse(patched_src)
    changed_lines = _changed_line_numbers(original_src, patched_src)

    # Collect candidate mutation descriptors: (priority, lineno, node_path_idx, kind, desc)
    candidates: list[tuple[int, int, int, str, str]] = []
    all_nodes = list(ast.walk(tree))
    for idx, node in enumerate(all_nodes):
        lineno = getattr(node, "lineno", 0)
        prio = 0 if (not changed_lines or lineno in changed_lines) else 1

        if isinstance(node, ast.Compare) and node.ops:
            op_type = type(node.ops[0])
            if op_type in _CMP_FLIPS:
                candidates.append((prio, lineno, idx, "cmp", f"Flip {op_type.__name__} at line {lineno}"))
        elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
            candidates.append((prio, lineno, idx, "bool", f"Invert bool {node.value} at line {lineno}"))
        elif isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            candidates.append((prio, lineno, idx, "int", f"Off-by-one int {node.value} at line {lineno}"))
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mod)):
            candidates.append((prio, lineno, idx, "binop", f"Swap {type(node.op).__name__} at line {lineno}"))

    candidates.sort(key=lambda c: (c[0], c[1], c[2]))

    mutants: list[MutantCandidate] = []
    seen_sources: set[str] = {patched_src}
    for prio, lineno, target_idx, kind, desc in candidates:
        if len(mutants) >= max_mutants:
            break
        mutated_tree = copy.deepcopy(tree)
        nodes = list(ast.walk(mutated_tree))
        if target_idx >= len(nodes):
            continue
        target = nodes[target_idx]

        if kind == "cmp" and isinstance(target, ast.Compare) and target.ops:
            new_op = _CMP_FLIPS[type(target.ops[0])]()
            target.ops[0] = new_op
        elif kind == "bool" and isinstance(target, ast.Constant) and isinstance(target.value, bool):
            target.value = not target.value
        elif kind == "int" and isinstance(target, ast.Constant) and isinstance(target.value, int):
            target.value = target.value + 1 if target.value == 0 else target.value - 1
        elif kind == "binop" and isinstance(target, ast.BinOp):
            if isinstance(target.op, ast.Add):
                target.op = ast.Sub()
            elif isinstance(target.op, ast.Sub):
                target.op = ast.Add()
            elif isinstance(target.op, ast.Mod):
                target.op = ast.FloorDiv()

        try:
            mutated_code = ast.unparse(mutated_tree)
        except Exception:
            continue
        if mutated_code in seen_sources:
            continue
        seen_sources.add(mutated_code)
        mutants.append(
            MutantCandidate(
                mutant_id=len(mutants) + 1,
                description=desc,
                line_number=lineno,
                source_code=mutated_code,
            )
        )
    return mutants


def run_mutation_gate(
    task_dir: Path,
    *,
    base_image: str,
    repo_path: Path,
    target_file: str,
    threshold: float = 0.80,
    max_mutants: int = 8,
    timeout_sec: int = 120,
) -> MutationGateResult:
    """Apply solve.sh in container, generate AST mutants, and verify kill rate >= threshold."""
    orig_path = resolve_within(repo_path, target_file)
    original_src = orig_path.read_text(encoding="utf-8", errors="replace")

    sol_dir = (task_dir / "solution").resolve()
    tests_dir = (task_dir / "tests").resolve()

    extract_res = run_command(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "-v",
            f"{sol_dir}:/sol:ro",
            base_image,
            "bash",
            "-c",
            f"bash /sol/solve.sh >/dev/null && cat /app/{target_file}",
        ],
        timeout_sec=timeout_sec,
        check=False,
    )
    if not extract_res.ok or not extract_res.stdout:
        return MutationGateResult(
            status="FAIL",
            threshold=threshold,
            detail=f"Failed to extract patched {target_file}: {extract_res.stderr[-300:]}",
        )

    patched_src = extract_res.stdout
    mutants = generate_ast_mutants(original_src, patched_src, max_mutants=max_mutants)
    if not mutants:
        return MutationGateResult(
            status="FAIL",
            threshold=threshold,
            detail="No non-equivalent AST mutants could be generated",
        )

    killed = 0
    with tempfile.TemporaryDirectory(prefix="traceforge_mut_") as tmp:
        tmp_dir = Path(tmp)
        for m in mutants:
            mut_file = tmp_dir / f"mutant_{m.mutant_id}.py"
            mut_file.write_text(m.source_code, encoding="utf-8")
            res = run_command(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--network",
                    "none",
                    "--memory",
                    "1g",
                    "--cpus",
                    "1",
                    "-v",
                    f"{mut_file}:/app/{target_file}:ro",
                    "-v",
                    f"{tests_dir}:/tests:ro",
                    base_image,
                    "pytest",
                    "-q",
                    "/tests/test_outputs.py",
                ],
                timeout_sec=timeout_sec,
                check=False,
            )
            if res.returncode != 0:
                killed += 1

    total = len(mutants)
    rate = round(killed / total, 4) if total > 0 else 0.0
    passed = rate >= threshold
    return MutationGateResult(
        status="PASS" if passed else "FAIL",
        total_mutants=total,
        killed_mutants=killed,
        kill_rate=rate,
        threshold=threshold,
        detail=f"Killed {killed}/{total} mutants ({rate:.0%}, threshold {threshold:.0%})",
    )
