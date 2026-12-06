# TraceForge: Technical Explanation

## 1. System Architecture & Evidence Graph

TraceForge is a reproducible, container-isolated, evidence-driven Coding Task Factory targeting Harbor (`harbor==0.25.0`). Every generated benchmark task is backed by an immutable **Evidence Graph** (`evidence.json` + `reports/validation_report.json`):

```text
Pinned Git Snapshot (40-char SHA)
  ├── Static AST Index + Dependency Graph (ast_index.py, dependency_graph.py)
  ├── Dynamic sys.settrace Profiler (runtime_profiler.py in Docker)
  ├── Function Execution Coverage (coverage_analyzer.py)
  └── Ranked Extension Seam (seam_ranker.py -> artifacts/seams_*.json)
         │
         ▼
Strict 3-Role Isolated Synthesis (gemini-2.5-flash)
  ├── Role 1: Contract Architect -> Frozen TaskContract + instruction.md
  ├── Role 2: Isolated Test Writer -> behavioral tests/test_outputs.py (never sees solve.sh or instruction.md)
  ├── Role 3: Isolated Reference Developer -> solution/solve.sh (never sees test_outputs.py)
  └── Role 4: Static Test Auditor -> rejects source-inspection / trivial tests
         │
         ▼
Harbor v0.25.x Packaging (harbor_packager.py)
  ├── task.toml (includes 40-char base_commit)
  ├── instruction.md (only requirement doc visible to agent)
  ├── environment/Dockerfile (FROM click-base:cf19179; tests/ and solution/ excluded)
  ├── solution/solve.sh (0755, LF)
  └── tests/ (test.sh, test_outputs.py, fail_to_pass.json, pass_to_pass.json)
         │
         ▼
6-Gate Adversarial Verification + N x N Discrimination Matrix
```

---

## 2. Models, Tools, and Isolation Boundaries

| Component | Tool / Model | Purpose |
|---|---|---|
| **Runtime Environment** | WSL2 Ubuntu + Docker `29.1.3` + `uv 0.13.13` | Unified Linux environment; zero host execution of untrusted code |
| **Benchmark Harness** | `harbor==0.25.0` (`~/.venvs/harbor025`) | Official `harbor run -p <task> -a nop/oracle -k 1 -o <out> --no-delete -y` |
| **Synthesis Model** | Google Gemini (`gemini-2.5-flash` via `GEMINI_API_KEY`) | Structured JSON synthesis with Pydantic v2 validation, `raw_decode` + backslash repair, bounded retries |
| **Container Isolation** | Ephemeral `--rm --network none --memory 2g --cpus 1` | Isolates `sys.settrace`, regression suite, AST mutation checks, and N x N matrix |

---

## 3. Task Variation & Behavioral Archetypes

TraceForge rotates across four distinct behavioral archetypes defined in `config/archetypes.yaml`:
1. `cli_option_validation`: Option/parameter validation rules, mutual exclusivity, conditional defaults.
2. `context_propagation_lifecycle`: `Context` inheritance, lifecycle hooks, cleanup callbacks across nested commands.
3. `custom_parameter_type_coercion`: `ParamType` conversion, normalization, and `self.fail(...)` error handling.
4. `exception_exit_code_semantics`: Structured exception formatting, exit codes, and error propagation.

Novelty filtering (`evaluation/novelty.py`) deduplicates candidate contracts via SHA-256 contract hashes and token Jaccard similarity (`< 0.75`), and the **N x N Cross-Task Discrimination Matrix** (`evaluation/discrimination.py`) proves that each task's reference solution passes its own verifier (`1`) while remaining behaviorally independent (`0`) from other tasks' verifiers.

---

## 4. Six-Gate Verification & Official Reward Semantics

1. **Gate 1 — RED (`nop`):** Official `harbor run -a nop` must score `0.0`.
2. **Gate 2 — GREEN (`oracle`):** Official `harbor run -a oracle` must score `1.0`.
3. **Gate 3 — REGRESSION:** Apply `solve.sh` in `click-base:cf19179` and run all `2,434` baseline Click tests (`0` new regressions allowed).
4. **Gate 4 — STABILITY:** 3 consecutive fresh `harbor run -a oracle` trials must pass `3/3`.
5. **Gate 5 — AST MUTATION:** Inject up to 8 non-equivalent AST mutations (flipped comparisons, inverted booleans, off-by-one ints, binop swaps) prioritizing lines modified by `solve.sh`; require `>= 80%` mutant kill rate inside `--network none` Docker.
6. **Gate 6 — FRONTIER CALIBRATION:** `harbor run -a terminus-2 -k 3` targeting `0% < solve_rate <= 70%` (reports `NOT_RUN` when `--skip-frontier` is passed).

`tests/test.sh` enforces official reward semantics: any baseline regression failure yields `0.0`; otherwise, feature tests yield proportional reward (`passed / total`, `1.0` when all pass).
