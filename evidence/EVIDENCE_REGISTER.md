# Evidence Register — Smart Campus Program

- **Register Status:** **PARTIAL (`P1` unit tests executed; `P2` and `P3` `NOT RUN` / `UNKNOWN` — never claim all-program `PASS` from single-project tests)**
- **Gate Dependency:** Populated during implementation & verification (`M3` / Gate `G2`). Never mark `PASS` without verified execution output.

| Evidence ID | Requirement ID(s) | Planned Test ID | Project | Artifact / Command Output Ref | Collected At | SHA-256 | Verification Status |
|---|---|---|---|---|---|---|---|
| `EV-P1-001` | `P1-REQ-001..003` | `P1-TST-001..003` | `P1_Sensor_Validator` | `evidence/P1_unittest_20261201T135443.log` (`python3 -m unittest projects.P1.tests.test_validator -v`, 9 tests) | `2026-12-01T13:54:43+03:00` | `bb9ec1cdcd32a758e0e278b26d4af80d5ef2a3fc7a2a58a8db3c5b7fcf2cbe30` | **PASS** *(P1 unit only)* |
| *(none recorded)* | `P2-REQ-001..003` | `P2-TST-001..003` | `P2_Assurance_Engine` | *Pending M3* | *Pending* | *Pending* | **NOT RUN** *(UNKNOWN)* |
| *(none recorded)* | `P3-REQ-001..003` | `P3-TST-001..003` | `P3_Status_Reporter` | *Pending M3* | *Pending* | *Pending* | **NOT RUN** *(UNKNOWN)* |
