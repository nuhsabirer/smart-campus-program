# Program Work Breakdown Structure (WBS) — Smart Campus Program

*Scope: Design phase baseline (`P1 Sensor Validator -> P2 Assurance Engine -> P3 Status Reporter`). No implementation code, staff assignments, budgets, or completion percentages.*

| WBS ID | Task ID | Work Package / Deliverable | Parent | Output Artifact(s) | Phase |
|---|---|---|---|---|---|
| **1.0** | **WBS-PM-000** | **Program Management & Governance** | — | `00_PROGRAM_MANAGEMENT/*` | Design |
| 1.1 | WBS-PM-001 | Define Program Master Plan & Gates (`G0`, `G1`, `G2`) | 1.0 | `00_PROGRAM_MANAGEMENT/PROGRAM_MASTER_PLAN.md` | Design |
| 1.2 | WBS-PM-002 | Establish Program WBS & Task IDs | 1.0 | `00_PROGRAM_MANAGEMENT/PROGRAM_WBS.md` | Design |
| 1.3 | WBS-PM-003 | Document Cross-Project Dependencies | 1.0 | `00_PROGRAM_MANAGEMENT/DEPENDENCY_REGISTER.md` | Design |
| 1.4 | WBS-PM-004 | Identify Program & Technical Risks | 1.0 | `00_PROGRAM_MANAGEMENT/RISK_REGISTER.md` | Design |
| 1.5 | WBS-PM-005 | Maintain Program Decision Log | 1.0 | `00_PROGRAM_MANAGEMENT/DECISION_LOG.md` | Design |
| **2.0** | **WBS-ARCH-000** | **Shared Architecture & Contracts** | — | `02_SHARED_ARCHITECTURE/*` | Design |
| 2.1 | WBS-ARCH-001 | Author End-to-End System Architecture (Mermaid) | 2.0 | `02_SHARED_ARCHITECTURE/SYSTEM_ARCHITECTURE.md` | Design |
| 2.2 | WBS-ARCH-002 | Define Integrated `P1->P2->P3` JSON Contracts & Validate Syntax | 2.0 | `02_SHARED_ARCHITECTURE/INTEGRATION_CONTRACTS.json` | Design |
| 2.3 | WBS-ARCH-003 | Author `ADR-001` (Versioned JSON Contracts vs. Shared Python Objects) | 2.0 | `02_SHARED_ARCHITECTURE/ADR-001.md` | Design |
| **3.0** | **WBS-P1-000** | **P1 Sensor Validator Design** | — | `01_PROJECTS/P1_Sensor_Validator/*` | Design |
| 3.1 | WBS-P1-001 | Specify `P1-REQ-001`, `P1-REQ-002`, `P1-REQ-003` | 3.0 | `01_PROJECTS/P1_Sensor_Validator/REQUIREMENTS.md` | Design |
| 3.2 | WBS-P1-002 | Author P1 High-Level Design (Mermaid) | 3.0 | `01_PROJECTS/P1_Sensor_Validator/HLD.md` | Design |
| 3.3 | WBS-P1-003 | Author P1 Low-Level Design (Functions, Algorithms, Error States) | 3.0 | `01_PROJECTS/P1_Sensor_Validator/LLD.md` | Design |
| 3.4 | WBS-P1-004 | Define & Validate P1 Interface JSON Contract | 3.0 | `01_PROJECTS/P1_Sensor_Validator/INTERFACE_CONTRACT.json` | Design |
| 3.5 | WBS-P1-005 | Build P1 Traceability Matrix (`NOT RUN`) | 3.0 | `01_PROJECTS/P1_Sensor_Validator/TRACEABILITY.md` | Design |
| **4.0** | **WBS-P2-000** | **P2 Assurance Engine Design** | — | `01_PROJECTS/P2_Assurance_Engine/*` | Design |
| 4.1 | WBS-P2-001 | Specify `P2-REQ-001`, `P2-REQ-002`, `P2-REQ-003` | 4.0 | `01_PROJECTS/P2_Assurance_Engine/REQUIREMENTS.md` | Design |
| 4.2 | WBS-P2-002 | Author P2 High-Level Design (Mermaid) | 4.0 | `01_PROJECTS/P2_Assurance_Engine/HLD.md` | Design |
| 4.3 | WBS-P2-003 | Author P2 Low-Level Design (Functions, Algorithms, Error States) | 4.0 | `01_PROJECTS/P2_Assurance_Engine/LLD.md` | Design |
| 4.4 | WBS-P2-004 | Define & Validate P2 Interface JSON Contract | 4.0 | `01_PROJECTS/P2_Assurance_Engine/INTERFACE_CONTRACT.json` | Design |
| 4.5 | WBS-P2-005 | Build P2 Traceability Matrix (`NOT RUN`) | 4.0 | `01_PROJECTS/P2_Assurance_Engine/TRACEABILITY.md` | Design |
| **5.0** | **WBS-P3-000** | **P3 Status Reporter Design** | — | `01_PROJECTS/P3_Status_Reporter/*` | Design |
| 5.1 | WBS-P3-001 | Specify `P3-REQ-001`, `P3-REQ-002`, `P3-REQ-003` | 5.0 | `01_PROJECTS/P3_Status_Reporter/REQUIREMENTS.md` | Design |
| 5.2 | WBS-P3-002 | Author P3 High-Level Design (Mermaid) | 5.0 | `01_PROJECTS/P3_Status_Reporter/HLD.md` | Design |
| 5.3 | WBS-P3-003 | Author P3 Low-Level Design (Functions, Algorithms, Error States) | 5.0 | `01_PROJECTS/P3_Status_Reporter/LLD.md` | Design |
| 5.4 | WBS-P3-004 | Define & Validate P3 Interface JSON Contract | 5.0 | `01_PROJECTS/P3_Status_Reporter/INTERFACE_CONTRACT.json` | Design |
| 5.5 | WBS-P3-005 | Build P3 Traceability Matrix (`NOT RUN`) | 5.0 | `01_PROJECTS/P3_Status_Reporter/TRACEABILITY.md` | Design |
| **6.0** | **WBS-ASSUR-000** | **Assurance Templates, Manifest & Gates** | — | `03_ASSURANCE/*`, `04_REPORTS/*`, Manifest & Gate Reports | Design |
| 6.1 | WBS-ASSUR-001 | Initialize Empty Evidence & Imperfection Register Templates | 6.0 | `03_ASSURANCE/EVIDENCE_REGISTER.md`, `03_ASSURANCE/IMPERFECTION_REGISTER.md` | Design |
| 6.2 | WBS-ASSUR-002 | Initialize Empty Program Status Report Template | 6.0 | `04_REPORTS/PROGRAM_STATUS.md` | Design |
| 6.3 | WBS-ASSUR-003 | Generate Archive Manifest with Byte Sizes & SHA-256 Digests | 6.0 | `ARCHIVE_MANIFEST.md` | Gate G0 |
| 6.4 | WBS-ASSUR-004 | Prepare Design Gate Evaluation Report for Sponsor Review | 6.0 | `DESIGN_GATE_REPORT.md` (repo root) | Gate G1 |
