# High-Level Design (HLD) — P2 Assurance Engine

- **Project:** `P2_Assurance_Engine`
- **Requirements Covered:** `P2-REQ-001`, `P2-REQ-002`, `P2-REQ-003`
- **Interface Contract:** `INTERFACE_CONTRACT.json` (`p2_assurance_input` v1.0.0 -> `p2_assurance_record` v1.0.0)

## 1. Component Overview

`P2_Assurance_Engine` consists of three logical components:
1. **`P2-C1` P1 Result Reader & Contract Verifier:** Parses incoming JSON, validates `p1_result` against `p1_validation_result` v1.0.0, and checks upstream `p1_status`.
2. **`P2-C2` Source & Evidence Linker:** Validates provenance structure (`source_id`, `evidence_ids`, `evidence_timestamp`), detects missing/empty evidence, and links `p1_record_id` to provenance metadata.
3. **`P2-C3` Assurance Policy Evaluator & Emitter:** Enforces `FAIL > UNKNOWN > PASS` and `missing evidence -> UNKNOWN (never PASS)` and emits `p2_assurance_record` v1.0.0.

## 2. Architecture & Data-Flow Diagrams (Mermaid)

```mermaid
flowchart LR
    IN["p2_assurance_input (v1.0.0)\n{p1_result, provenance}"] --> C1["P2-C1\nP1 Result Reader & Contract Verifier"]
    C1 -->|Malformed P1| C3["P2-C3\nAssurance Policy Evaluator & Emitter"]
    C1 -->|Valid P1| C2["P2-C2\nSource & Evidence Linker\n(source_id + evidence_ids)"]
    C2 -->|Linked Metadata + Missing/Valid Flags| C3
    C3 --> OUT["p2_assurance_record (v1.0.0)\nPASS / FAIL / UNKNOWN + reason"]
```

```mermaid
flowchart TD
    START([Receive P2 Input]) --> PARSE{Valid JSON & p1_result v1.0.0?}
    PARSE -- No --> FAIL_P1["status = FAIL\n(MALFORMED_P1_RESULT)"]
    PARSE -- Yes --> PROV{Provenance Types Valid?}
    PROV -- No --> FAIL_PR["status = FAIL\n(MALFORMED_PROVENANCE)"]
    PROV -- Yes --> P1FAIL{p1_result.status == FAIL?}
    P1FAIL -- Yes --> FAIL_UP["status = FAIL\n(UPSTREAM_P1_FAIL)"]
    P1FAIL -- No --> MISS{source_id & evidence_ids present & non-empty?}
    MISS -- No --> UNK_EV["status = UNKNOWN\n(MISSING_EVIDENCE)"]
    MISS -- Yes --> P1UNK{p1_result.status == UNKNOWN?}
    P1UNK -- Yes --> UNK_UP["status = UNKNOWN\n(UPSTREAM_P1_UNKNOWN)"]
    P1UNK -- No --> PASS["status = PASS\n(ASSURANCE_LINKED_PASS)"]
```

## 3. Architectural Boundaries

- **Upstream:** `P1_Sensor_Validator` (`p1_validation_result` v1.0.0) plus provenance envelope (`source_id`, `evidence_ids`).
- **Downstream:** `P3_Status_Reporter` via `p2_assurance_record` (`1.0.0`).
- **Constraints:** Never promotes a missing-evidence or upstream-`UNKNOWN` record to `PASS`.
