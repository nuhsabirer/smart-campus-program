# Traceability Matrix — P2 Assurance Engine

- **Project:** `P2_Assurance_Engine`
- **Traceability Direction:** Forward (`requirement -> source -> design -> test -> evidence`)
- **Execution Status:** Design Phase Only — **All tests `NOT RUN`**; no evidence recorded yet.

| Requirement ID | Source ID | Requirement Summary | HLD Component | LLD Function(s) | Planned Test ID | Test Status | Evidence Ref |
|---|---|---|---|---|---|---|---|
| `P2-REQ-001` | `SC-LAB-v6-FAZ1B-P2-REQ-001` (Smart Campus lab guideline v6, Faz 1B requirements table; local: `drive-archive/Smart_Campus_Program/01_PROJECTS/P2_Assurance_Engine/REQUIREMENTS.md`; v1.0; Drive ID: `UNKNOWN`) | Read and validate P1 `p1_validation_result` v1.0.0 (`FAIL` if malformed or upstream `FAIL`) | `P2-C1` P1 Result Reader & Contract Verifier | `read_p1_result` | `P2-TST-001` | **NOT RUN** | `NONE (Pending M3)` |
| `P2-REQ-002` | `SC-LAB-v6-FAZ1B-P2-REQ-002` (Smart Campus lab guideline v6, Faz 1B requirements table; local: `drive-archive/Smart_Campus_Program/01_PROJECTS/P2_Assurance_Engine/REQUIREMENTS.md`; v1.0; Drive ID: `UNKNOWN`) | Link P1 result (`p1_record_id`) to `source_id` + `evidence_ids` (`FAIL` if malformed provenance) | `P2-C2` Source & Evidence Linker | `link_provenance` | `P2-TST-002` | **NOT RUN** | `NONE (Pending M3)` |
| `P2-REQ-003` | `SC-LAB-v6-FAZ1B-P2-REQ-003` (Smart Campus lab guideline v6, Faz 1B requirements table; local: `drive-archive/Smart_Campus_Program/01_PROJECTS/P2_Assurance_Engine/REQUIREMENTS.md`; v1.0; Drive ID: `UNKNOWN`) | Enforce missing evidence -> `UNKNOWN`, never `PASS`; emit `p2_assurance_record` v1.0.0 | `P2-C3` Assurance Policy Evaluator & Emitter | `evaluate_assurance` | `P2-TST-003` | **NOT RUN** | `NONE (Pending M3)` |
