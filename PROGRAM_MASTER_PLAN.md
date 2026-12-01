# Program Master Plan — Smart Campus Program

- **Program Name:** Smart Campus Program
- **Program Scope:** End-to-end design of a three-stage telemetry assurance pipeline: `P1 Sensor Validator -> P2 Assurance Engine -> P3 Status Reporter`
- **Current Phase:** Phase 1 — Program Management, Requirements, Architecture & Design (no implementation code in this phase)
- **Archive Mode:** Local archive under `drive-archive/Smart_Campus_Program/` (lab fallback; Drive MCP unavailable, manual Drive upload required outside MCP)

## 1. Program Objectives

1. **Deterministic Sensor Validation (`P1_Sensor_Validator`):** Define strict JSON ingestion, inclusive Celsius range validation (`-20..60` C), and explicit three-state classification (`PASS` / `FAIL` / `UNKNOWN`) with machine- and human-readable reasons.
2. **Traceable Assurance Linking (`P2_Assurance_Engine`):** Consume P1 validation outputs and link every claim to explicit `source_id` and `evidence_ids`, enforcing fail-safe `UNKNOWN` status whenever evidence is absent (never `PASS`).
3. **Policy-Driven Program Status Reporting (`P3_Status_Reporter`):** Aggregate P1 and P2 records, detect missing, inconsistent, or stale evidence, and compute `GREEN` / `AMBER` / `RED` / `UNKNOWN` status under an explicit, auditable policy.
4. **Contract-First Interoperability:** Govern all boundaries (`P1 -> P2 -> P3`) through versioned JSON contracts (`ADR-001`) and maintain full bidirectional traceability (`Requirement -> HLD Component -> LLD Function -> Test ID -> Evidence`).

## 2. Program Structure & Milestones

| Milestone ID | Milestone | Entry Criteria | Exit Criteria | Gate |
|---|---|---|---|---|
| **M0** | Connection & Archive Fallback Readiness | Local repo initialized; GitHub remote configured | `CONNECTION_GATE_REPORT.md` recorded; lab fallback documented | Connection Gate |
| **M1** | Archive Structure & Baseline Tree | M0 complete | Exact directory tree created under `drive-archive/Smart_Campus_Program/` | **G0 (Archive Gate)** |
| **M2** | Design & Contract Baseline | M1 structure complete | All 9 requirements, HLDs (Mermaid), LLDs, valid JSON contracts, Traceability matrices, and `ADR-001` complete; `DESIGN_GATE_REPORT.md` reviewed | **G1 (Design Gate)** |
| **M3** | Implementation & Verification *(Future Phase)* | User approval of G1 | Implementation code written, unit/integration tests executed, `EVIDENCE_REGISTER.md` populated | **G2 (Evidence Gate)** |

*Note: Per program governance, no staff assignments, budgets, or completion percentages are invented in this plan.*

## 3. Governance & Quality Gates

### Gate G0 — Archive Gate
- **Purpose:** Verify that all program artifacts are archived in the controlled repository (`drive-archive/Smart_Campus_Program/`) with verifiable byte sizes and SHA-256 checksums in `ARCHIVE_MANIFEST.md`.
- **Fallback Rule:** Because Google Drive MCP is not configured in this environment, Drive verification is recorded as `UNKNOWN` (`MCP not configured – using lab fallback: local archive + manual Drive upload`).

### Gate G1 — Design Gate
- **Purpose:** Verify completeness and internal consistency across:
  - Exactly 9 requirements (`P1-REQ-001..003`, `P2-REQ-001..003`, `P3-REQ-001..003`)
  - High-Level Designs (`HLD.md` with Mermaid diagrams) and `SYSTEM_ARCHITECTURE.md`
  - Low-Level Designs (`LLD.md` with functions, algorithms, error states)
  - Validated JSON contracts (`INTERFACE_CONTRACT.json` per project and `INTEGRATION_CONTRACTS.json`)
  - `ADR-001.md` (versioned JSON contracts vs. shared Python objects)
  - Traceability matrices (`TRACEABILITY.md`, all tests marked `NOT RUN`)
- **Approval Authority:** Gate G1 is evaluated in `DESIGN_GATE_REPORT.md` and may only be approved by the Program Sponsor / User (never self-approved by the architect).

### Gate G2 — Evidence Gate *(Future Phase)*
- **Purpose:** Verify executed test evidence in `03_ASSURANCE/EVIDENCE_REGISTER.md` and resolution/disposition of items in `03_ASSURANCE/IMPERFECTION_REGISTER.md` before `04_REPORTS/PROGRAM_STATUS.md` can report verified execution status.

## 4. Document Hierarchy

- `00_PROGRAM_MANAGEMENT/` — Master Plan, WBS, Dependency Register, Risk Register, Decision Log
- `01_PROJECTS/` — Per-project Requirements, HLD, LLD, Interface Contract, and Traceability (`P1_Sensor_Validator`, `P2_Assurance_Engine`, `P3_Status_Reporter`)
- `02_SHARED_ARCHITECTURE/` — System Architecture, Integration Contracts, `ADR-001`
- `03_ASSURANCE/` — Evidence Register and Imperfection Register templates
- `04_REPORTS/` — Program Status template
- `ARCHIVE_MANIFEST.md` — Local inventory with real sizes, SHA-256 digests, requirement mappings, and `Drive ID = UNKNOWN`
