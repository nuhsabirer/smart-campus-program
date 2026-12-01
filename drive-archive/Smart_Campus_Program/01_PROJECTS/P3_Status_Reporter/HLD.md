# High-Level Design (HLD) — P3 Status Reporter

- **Project:** `P3_Status_Reporter`
- **Requirements Covered:** `P3-REQ-001`, `P3-REQ-002`, `P3-REQ-003`
- **Interface Contract:** `INTERFACE_CONTRACT.json` (`p3_report_input` v1.0.0 -> `p3_status_report` v1.0.0)

## 1. Component Overview

`P3_Status_Reporter` consists of three logical components:
1. **`P3-C1` P1/P2 Record Ingestion & Schema Validator:** Parses `p3_report_input`, validates `p1_records` (`p1_validation_result` v1.0.0) and `p2_records` (`p2_assurance_record` v1.0.0), and indexes records by `record_id` / `p1_record_id`.
2. **`P3-C2` Evidence Cross-Check & Staleness Analyzer:** Correlates P1 and P2 records to emit `MISSING_EVIDENCE`, `INCONSISTENT_EVIDENCE`, and `STALE_EVIDENCE` flags.
3. **`P3-C3` Policy Evaluator & Report Emitter:** Applies `P3-POLICY-1.0` precedence (`RED > UNKNOWN > AMBER > GREEN`), computes summary counts, and emits `p3_status_report` v1.0.0.

## 2. Architecture & Data-Flow Diagrams (Mermaid)

```mermaid
flowchart LR
    P1["P1 Records\n(p1_validation_result v1.0.0)"] --> C1["P3-C1\nRecord Ingestion & Schema Validator"]
    P2["P2 Records\n(p2_assurance_record v1.0.0)"] --> C1
    C1 -->|Malformed Record| C3["P3-C3\nPolicy Evaluator & Report Emitter"]
    C1 -->|Validated P1/P2 Index| C2["P3-C2\nEvidence Cross-Check & Staleness Analyzer"]
    C2 -->|Flags: MISSING / INCONSISTENT / STALE| C3
    C3 --> OUT["p3_status_report (v1.0.0)\nGREEN / AMBER / RED / UNKNOWN"]
```

```mermaid
flowchart TD
    START([Evaluate P3 Input]) --> MAL{Any MALFORMED_RECORD,\nFAIL status, or INCONSISTENT_EVIDENCE?}
    MAL -- Yes --> RED["overall_rag_status = RED"]
    MAL -- No --> UNK{Empty P1/P2, any UNKNOWN status,\nor any MISSING_EVIDENCE?}
    UNK -- Yes --> UNKNOWN["overall_rag_status = UNKNOWN"]
    UNK -- No --> STALE{Any STALE_EVIDENCE?}
    STALE -- Yes --> AMBER["overall_rag_status = AMBER"]
    STALE -- No --> GREEN["overall_rag_status = GREEN"]
```

## 3. Architectural Boundaries

- **Upstream:** `P1_Sensor_Validator` (`p1_validation_result` v1.0.0) and `P2_Assurance_Engine` (`p2_assurance_record` v1.0.0).
- **Downstream:** `04_REPORTS/PROGRAM_STATUS.md` (future execution reports) and campus governance dashboards.
- **Constraints:** Policy precedence `RED > UNKNOWN > AMBER > GREEN` is strict and non-overridable.
