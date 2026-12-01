# Dependency Register — Smart Campus Program

| Dep ID | Upstream Source | Downstream Consumer | Dependency Type | Description | Status / Impact |
|---|---|---|---|---|---|
| **DEP-001** | `WBS-ARCH-003` (`ADR-001.md`) | `WBS-P1-004`, `WBS-P2-004`, `WBS-P3-004` | Architectural | Boundary serialization decision (versioned JSON contracts vs. shared Python objects) governs all project interface schemas. | Resolved in design (`ADR-001`); changes require contract version bump. |
| **DEP-002** | `P1_Sensor_Validator/INTERFACE_CONTRACT.json` (`p1_validation_result` v1.0.0) | `P2_Assurance_Engine` (`P2-REQ-001`) | Data Contract | P2 consumes P1 validation output JSON (`record_id`, `sensor_id`, `status`, `reason_code`, `reason`, `evaluated_at`). | Aligned in `INTEGRATION_CONTRACTS.json` v1.0.0. |
| **DEP-003** | `P1_Sensor_Validator` & `P2_Assurance_Engine` outputs | `P3_Status_Reporter` (`P3-REQ-001`, `P3-REQ-002`) | Data Contract | P3 reads both P1 validation results and P2 assurance records to detect missing, inconsistent, or stale evidence. | Aligned in `INTEGRATION_CONTRACTS.json` v1.0.0. |
| **DEP-004** | `CONNECTION_GATE_REPORT.md` (Git/GitHub ready; Drive MCP `UNKNOWN`) | `ARCHIVE_MANIFEST.md` & `G0 Archive Gate` | Operational / Tooling | Local archive acts as canonical backup; Drive upload relies on manual lab fallback (`Drive ID = UNKNOWN`). | Active constraint; blocks automated Drive verification at G0. |
| **DEP-005** | `DESIGN_GATE_REPORT.md` (`G1` Sponsor Approval) | Future Implementation Phase (`M3`) | Governance Gate | Implementation code and test execution cannot begin until G1 design artifacts are reviewed and approved by the user. | Pending user approval. |
