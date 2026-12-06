# TraceForge Validation Report (`run_20261206_114702_dce3b3`)

- **Status:** `PASS`
- **Repository:** `click` (`https://github.com/pallets/click.git`)
- **Pinned Commit SHA:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Base Image:** `click-base:cf19179`
- **Generator Model:** `gemini-2.5-flash` (prompt `v1.0.0`, schema `v1.0.0`)

## Baseline Suite
- Passed: `2434`, Failed: `0`, Errors: `0`, Skipped: `24`

## 6-Gate Survival Funnel
| Stage | Count |
|---|---|
| Generated | 54 |
| Audited | 49 |
| Novel | 49 |
| Gate 1 (nop = 0.0) | 42 |
| Gate 2 (oracle = 1.0) | 7 |
| Gate 3 (Zero Regressions) | 7 |
| Gate 4 (3/3 Stability) | 7 |
| Gate 5 (Mutation >= 80%) | 5 |
| Gate 6 (Frontier Checked) | 0 |
| **Passed** | **5** |

## Task Results
| Task ID | Status | Failed Gate | Mutation Kill | Frontier |
|---|---|---|---|---|
| `click_cf19179_001` | `FAIL` | `gate_1_nop` | - | `NOT_RUN` |
| `click_cf19179_002` | `PASS` | `-` | 100% | `NOT_RUN` |
| `click_cf19179_003` | `PASS` | `-` | 100% | `NOT_RUN` |
| `click_cf19179_004` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_005` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_006` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_007` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_008` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_010` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_011` | `PASS` | `-` | 100% | `NOT_RUN` |
| `click_cf19179_012` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_013` | `PASS` | `-` | 100% | `NOT_RUN` |
| `click_cf19179_014` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_015` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_016` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_017` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_018` | `FAIL` | `gate_1_nop` | - | `NOT_RUN` |
| `click_cf19179_019` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_020` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_021` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_022` | `FAIL` | `gate_1_nop` | - | `NOT_RUN` |
| `click_cf19179_023` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_024` | `FAIL` | `gate_5_mutation` | 12% | `NOT_RUN` |
| `click_cf19179_025` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_026` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_027` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_028` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_029` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_030` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_031` | `FAIL` | `gate_1_nop` | - | `NOT_RUN` |
| `click_cf19179_032` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_033` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_034` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_035` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_036` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_038` | `FAIL` | `gate_1_nop` | - | `NOT_RUN` |
| `click_cf19179_039` | `FAIL` | `gate_1_nop` | - | `NOT_RUN` |
| `click_cf19179_040` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_041` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_043` | `FAIL` | `gate_5_mutation` | 50% | `NOT_RUN` |
| `click_cf19179_044` | `FAIL` | `gate_1_nop` | - | `NOT_RUN` |
| `click_cf19179_045` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_046` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_047` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_048` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_051` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_052` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_053` | `FAIL` | `gate_2_oracle` | - | `NOT_RUN` |
| `click_cf19179_054` | `PASS` | `-` | 100% | `NOT_RUN` |

## N x N Cross-Task Discrimination Matrix
- Diagonal Pass Rate: `100%`
- Off-Diagonal Independence Rate: `100%`

| Solution \\ Verifier | click_cf19179_002 | click_cf19179_003 | click_cf19179_011 | click_cf19179_013 | click_cf19179_054 |
|---|---|---|---|---|---|
| `click_cf19179_002` | 1 | 0 | 0 | 0 | 0 |
| `click_cf19179_003` | 0 | 1 | 0 | 0 | 0 |
| `click_cf19179_011` | 0 | 0 | 1 | 0 | 0 |
| `click_cf19179_013` | 0 | 0 | 0 | 1 | 0 |
| `click_cf19179_054` | 0 | 0 | 0 | 0 | 1 |

## Notes
- click_cf19179_009 failed Test Auditor: ["SyntaxError in test_outputs.py: unmatched ')' (<unknown>, line 4)"]
- click_cf19179_037 failed Test Auditor: ['SyntaxError in test_outputs.py: invalid syntax (<unknown>, line 4)']
- click_cf19179_042 failed Test Auditor: ["SyntaxError in test_outputs.py: unmatched ')' (<unknown>, line 4)"]
- click_cf19179_049 failed Test Auditor: ['SyntaxError in test_outputs.py: invalid syntax (<unknown>, line 5)']
- click_cf19179_050 failed Test Auditor: ['SyntaxError in test_outputs.py: invalid syntax (<unknown>, line 5)']
