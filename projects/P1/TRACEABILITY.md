# Traceability Matrix — P1 Sensor Validator

- **Project:** `P1_Sensor_Validator`
- **Traceability Direction:** Forward (`requirement -> source -> design -> test -> evidence`)
- **Execution Status:** `P1` unit tests executed (`python3 -m unittest projects.P1.tests.test_validator -v`, 9 tests `OK` at `2026-12-01T13:54:43+03:00`).

| Requirement ID | Source ID | Requirement Summary | HLD Component | LLD Function(s) | Planned Test ID | Test Status | Evidence Ref |
|---|---|---|---|---|---|---|---|
| `P1-REQ-001` | `SC-LAB-v6-FAZ1B-P1-REQ-001` (Smart Campus lab guideline v6, Faz 1B requirements table; local: `drive-archive/Smart_Campus_Program/01_PROJECTS/P1_Sensor_Validator/REQUIREMENTS.md`; v1.0; Drive ID: `UNKNOWN`) | Read JSON `{sensor_id, temperature, unit}`; classify malformed as `FAIL` and missing field as `UNKNOWN` | `P1-C1` JSON Ingestion & Schema Parser | `parse_sensor_payload`, `validate_sensor_reading` | `P1-TST-001` | **PASS** | `evidence/P1_unittest_20261201T135443.log` (`EV-P1-001`) |
| `P1-REQ-002` | `SC-LAB-v6-FAZ1B-P1-REQ-002` (Smart Campus lab guideline v6, Faz 1B requirements table; local: `drive-archive/Smart_Campus_Program/01_PROJECTS/P1_Sensor_Validator/REQUIREMENTS.md`; v1.0; Drive ID: `UNKNOWN`) | Validate temperature `-20..60` C inclusive (`FAIL` if out-of-range or unsupported unit) | `P1-C2` Range & Unit Validator | `validate_temperature_bounds`, `validate_sensor_reading` | `P1-TST-002` | **PASS** | `evidence/P1_unittest_20261201T135443.log` (`EV-P1-001`) |
| `P1-REQ-003` | `SC-LAB-v6-FAZ1B-P1-REQ-003` (Smart Campus lab guideline v6, Faz 1B requirements table; local: `drive-archive/Smart_Campus_Program/01_PROJECTS/P1_Sensor_Validator/REQUIREMENTS.md`; v1.0; Drive ID: `UNKNOWN`) | Emit `PASS` / `FAIL` / `UNKNOWN` with `reason_code` and `reason` conforming to `p1_validation_result` v1.0.0 | `P1-C3` Result & Reason Emitter | `build_p1_result`, `validate_sensor_reading` | `P1-TST-003` | **PASS** | `evidence/P1_unittest_20261201T135443.log` (`EV-P1-001`) |
