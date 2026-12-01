# System Architecture — Smart Campus Program

- **Pipeline:** `P1_Sensor_Validator -> P2_Assurance_Engine -> P3_Status_Reporter`
- **Architecture Style:** Decoupled three-stage pipeline communicating strictly via versioned JSON contracts (`ADR-001`, `contract_version: "1.0.0"`).

## 1. End-to-End Architecture Diagram (Mermaid)

```mermaid
flowchart LR
    RAW["Campus Sensor Feed\nJSON {sensor_id, temperature, unit}"] --> P1["P1 Sensor Validator\n(P1-REQ-001..003)"]
    P1 -->|p1_validation_result v1.0.0| P2["P2 Assurance Engine\n(P2-REQ-001..003)"]
    PROV["Provenance Metadata\n{source_id, evidence_ids, evidence_timestamp}"] --> P2
    P1 -->|p1_validation_result v1.0.0| P3["P3 Status Reporter\n(P3-REQ-001..003)"]
    P2 -->|p2_assurance_record v1.0.0| P3
    P3 -->|p3_status_report v1.0.0| RPT["Program Status Output\n(GREEN / AMBER / RED / UNKNOWN)"]
```

## 2. End-to-End Sequence Diagram (Mermaid)

```mermaid
sequenceDiagram
    participant Sensor as Sensor Payload
    participant P1 as P1 Sensor Validator
    participant P2 as P2 Assurance Engine
    participant P3 as P3 Status Reporter

    Sensor->>P1: {sensor_id, temperature, unit}
    P1->>P1: Parse JSON & check [-20, 60] C inclusive
    P1-->>P2: p1_validation_result (PASS | FAIL | UNKNOWN + reason)
    P2->>P2: Link p1_record_id to source_id + evidence_ids
    Note over P2: Missing evidence -> UNKNOWN (never PASS)
    P2-->>P3: p2_assurance_record (PASS | FAIL | UNKNOWN + reason)
    P1-->>P3: p1_validation_result (for cross-check)
    P3->>P3: Flag MISSING / INCONSISTENT / STALE evidence
    P3-->>P3: Apply P3-POLICY-1.0 (RED > UNKNOWN > AMBER > GREEN)
```

## 3. Shared Cross-Stage Semantics

1. **Failure vs. Uncertainty Separation:**
   - **Malformed payload, type error, unsupported unit, or out-of-range value** -> **`FAIL`** (propagates to `RED` at P3).
   - **Missing field or missing evidence (`source_id` / `evidence_ids`)** -> **`UNKNOWN`** (propagates to `UNKNOWN` at P3 unless overridden by a `FAIL` or inconsistency).
2. **Evidence Integrity at P3:**
   - P3 cross-checks both P1 and P2 records rather than trusting P2 blindly, catching orphan P2 records, missing P2 links, `sensor_id`/`p1_status` mismatches, and stale `evidence_timestamp` values.
3. **Boundary Governance (`ADR-001`):**
   - Each stage validates incoming JSON against `contract_version: "1.0.0"` defined in `INTEGRATION_CONTRACTS.json` and each project's `INTERFACE_CONTRACT.json`.
