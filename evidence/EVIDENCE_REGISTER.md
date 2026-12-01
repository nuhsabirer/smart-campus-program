# Evidence Register — Smart Campus Program

- **Register Status:** **LOCAL PASS (`P1`, `P2`, `P3` unit tests + `P1 -> P2 -> P3` integration tests executed locally; Remote CI `NOT RUN` / `UNKNOWN`)**
- **Gate Dependency:** Populated during implementation & verification (`M3` / Gate `G2`). Never mark `PASS` without verified execution output.

| Evidence ID | Requirement ID(s) | Planned Test ID | Project | Artifact / Command Output Ref | Collected At | SHA-256 | Verification Status |
|---|---|---|---|---|---|---|---|
| `EV-P1-001` | `P1-REQ-001..003` | `P1-TST-001..003` | `P1_Sensor_Validator` | `evidence/P1_unittest_20261201T135443.log` (`python3 -m unittest projects.P1.tests.test_validator -v`, 9 tests) | `2026-12-01T13:54:43+03:00` | `bb9ec1cdcd32a758e0e278b26d4af80d5ef2a3fc7a2a58a8db3c5b7fcf2cbe30` | **LOCAL PASS** |
| `EV-P2-001` | `P2-REQ-001..003` | `P2-TST-001..003` | `P2_Assurance_Engine` | `evidence/P2_unittest_20261201T135906.log` (`python3 -m unittest projects.P2.tests.test_assurance -v`, 9 tests) | `2026-12-01T13:59:06+03:00` | `981fde9acdfa10865b6fd419cc0bfd4f638ebb698609bc7e96647dd1bd479f78` | **LOCAL PASS** |
| `EV-P3-001` | `P3-REQ-001..003` | `P3-TST-001..003` | `P3_Status_Reporter` | `evidence/P3_unittest_20261201T140349.log` (`python3 -m unittest projects.P3.tests.test_reporter -v`, 8 tests) | `2026-12-01T14:03:49+03:00` | `57fd4ef655345a78ce0a72f032ab77571b36683bc6c1c8adb09af64b2d1a6a91` | **LOCAL PASS** |
| `EV-INT-001` | `P1-REQ-001..003`, `P2-REQ-001..003`, `P3-REQ-001..003` | `P1..P3` + Integration | `P1 -> P2 -> P3 Pipeline` | `evidence/INTEGRATION_unittest_20261201T141030.log` (`python3 -m unittest ... -v`, 31 tests) | `2026-12-01T14:10:30+03:00` | `8e36113df98551e54c24e70f5eaefa48634a2e5245fafa622f486fb54e1b7067` | **LOCAL PASS** *(CI `NOT RUN`)* |
| `EV-CI-001` | `P1..P3-REQ` | GitHub Actions CI | `.github/workflows/ci-assurance.yml` | *Pending remote push & PR* | *Pending* | *Pending* | **NOT RUN** *(UNKNOWN)* |
