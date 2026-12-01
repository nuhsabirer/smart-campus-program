# Traceability Matrix — P3 Status Reporter

- **Project:** `P3_Status_Reporter`
- **Traceability Direction:** Forward (`requirement -> source -> design -> test -> evidence`)
- **Execution Status:** Design Phase Only — **All tests `NOT RUN`**; no evidence recorded yet.

| Requirement ID | Source ID | Requirement Summary | HLD Component | LLD Function(s) | Planned Test ID | Test Status | Evidence Ref |
|---|---|---|---|---|---|---|---|
| `P3-REQ-001` | `SC-LAB-v6-FAZ1B-P3-REQ-001` (Smart Campus lab guideline v6, Faz 1B requirements table; local: `drive-archive/Smart_Campus_Program/01_PROJECTS/P3_Status_Reporter/REQUIREMENTS.md`; v1.0; Drive ID: `UNKNOWN`) | Read and validate P1 and P2 JSON records against v1.0.0 contracts | `P3-C1` Record Ingestion & Schema Validator | `ingest_p1_p2_records` | `P3-TST-001` | **NOT RUN** | `NONE (Pending M3)` |
| `P3-REQ-002` | `SC-LAB-v6-FAZ1B-P3-REQ-002` (Smart Campus lab guideline v6, Faz 1B requirements table; local: `drive-archive/Smart_Campus_Program/01_PROJECTS/P3_Status_Reporter/REQUIREMENTS.md`; v1.0; Drive ID: `UNKNOWN`) | Flag `MISSING_EVIDENCE`, `INCONSISTENT_EVIDENCE`, and `STALE_EVIDENCE` | `P3-C2` Evidence Cross-Check & Staleness Analyzer | `analyze_evidence_flags` | `P3-TST-002` | **NOT RUN** | `NONE (Pending M3)` |
| `P3-REQ-003` | `SC-LAB-v6-FAZ1B-P3-REQ-003` (Smart Campus lab guideline v6, Faz 1B requirements table; local: `drive-archive/Smart_Campus_Program/01_PROJECTS/P3_Status_Reporter/REQUIREMENTS.md`; v1.0; Drive ID: `UNKNOWN`) | Compute `GREEN` / `AMBER` / `RED` / `UNKNOWN` under `P3-POLICY-1.0` | `P3-C3` Policy Evaluator & Report Emitter | `evaluate_status_policy` | `P3-TST-003` | **NOT RUN** | `NONE (Pending M3)` |
