# Evidence Register — Smart Campus Program

- **Register Status:** **PARTIAL (`P3` unit tests executed on `feat/p3-status-reporter`; `P1` and `P2` `NOT RUN` / `UNKNOWN` on this branch — never claim all-program `PASS` from single-project tests)**
- **Gate Dependency:** Populated during implementation & verification (`M3` / Gate `G2`). Never mark `PASS` without verified execution output.

| Evidence ID | Requirement ID(s) | Planned Test ID | Project | Artifact / Command Output Ref | Collected At | SHA-256 | Verification Status |
|---|---|---|---|---|---|---|---|
| *(none recorded on this branch)* | `P1-REQ-001..003` | `P1-TST-001..003` | `P1_Sensor_Validator` | *Executed on `feat/p1-validator`; not present on `feat/p3-status-reporter`* | *Pending merge* | *Pending* | **NOT RUN** *(UNKNOWN on branch)* |
| *(none recorded on this branch)* | `P2-REQ-001..003` | `P2-TST-001..003` | `P2_Assurance_Engine` | *Executed on `feat/p2-assurance`; not present on `feat/p3-status-reporter`* | *Pending merge* | *Pending* | **NOT RUN** *(UNKNOWN on branch)* |
| `EV-P3-001` | `P3-REQ-001..003` | `P3-TST-001..003` | `P3_Status_Reporter` | `evidence/P3_unittest_20261201T140349.log` (`python3 -m unittest projects.P3.tests.test_reporter -v`, 8 tests) | `2026-12-01T14:03:49+03:00` | `57fd4ef655345a78ce0a72f032ab77571b36683bc6c1c8adb09af64b2d1a6a91` | **PASS** *(P3 unit only)* |
