# Architectural Decisions Record (DECISIONS.md)

## ADR-001: Unified WSL2 Ubuntu Execution Environment
- **Context:** During Phase 0 environment discovery, `docker` (`29.1.3`, context `default`) was found inside WSL2 Ubuntu, whereas `uv` and `harbor` were initially only on Windows. Routing only TraceForge's own `docker` calls through `wsl -d Ubuntu -- docker ...` would not redirect Docker commands issued internally by Harbor.
- **Decision:** Standardize on WSL2 Ubuntu as the unified Linux execution environment for Python orchestration, `uv`, `harbor`, `docker`, and TraceForge, operating on the single canonical project directory (`<repo-root>`). Use native Linux `subprocess.run([...])` argument arrays without Windows-to-WSL routing shims.
- **Rationale:** Ensures Harbor, Docker, and TraceForge share the exact same Linux environment and Docker socket with zero path-translation mismatches.

## ADR-002: Harbor v0.25.x+ Compatibility with Installed Harbor 0.28.0
- **Context:** The target specification references Harbor `v0.25.x`, and `harbor 0.28.0` is installed.
- **Decision:** Emit Harbor `version = "1.0"` `task.toml` manifests and `/logs/verifier/reward.txt` (`1`/`0`) contracts compatible with both `v0.25.x` and `0.28.0`, and wrap all Harbor CLI invocations inside `harbor_adapter.py` after verifying exact CLI flags via `harbor --help`.
- **Rationale:** Prevents schema or CLI flag drift across Harbor minor versions.

## ADR-003: Gemini Provider Abstraction with Strict Pydantic v2 Validation
- **Context:** Task synthesis requires structured JSON outputs across 3 isolated roles (`ContractArchitect`, `TestWriter`, `ReferenceDeveloper`).
- **Decision:** Build `gemini_provider.py` using `GEMINI_API_KEY` and `GEMINI_MODEL` from environment variables, enforcing Pydantic v2 validation, Markdown-fence stripping, bounded retries, and redacted logging.
- **Rationale:** Decouples synthesis from any single SDK quirk and ensures malformed LLM responses never corrupt downstream packaging.

## ADR-004: 3-Role Context Isolation + Static Test Auditor
- **Context:** Giving the test writer access to `solve.sh` (or vice versa) causes tautological tests that pass even on trivial or wrong implementations.
- **Decision:** Enforce programmatic prompt separation (3 distinct calls with disjoint inputs) plus a static `test_auditor.py` that rejects `re.search` / `open(...)` / `ast.parse` source-inspection anti-patterns.
- **Rationale:** Ensures tests validate behavioral contracts rather than implementation details.

## ADR-005: AST Mutation Testing (Gate 5) Inside Ephemeral `--network none` Containers
- **Context:** Passing `oracle` (`1.0`) and failing `nop` (`0.0`) does not prove a test suite is thorough.
- **Decision:** Inject 6–8 targeted AST mutations (flipped comparisons, inverted booleans, off-by-one integer constants) into the patched file and execute `test_outputs.py` inside `--rm --network none` containers, requiring `>= 80%` kill rate.
- **Rationale:** Provides quantitative proof of behavioral test strength without risking host contamination.
