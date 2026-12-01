# High-Level Design (HLD) — P1 Sensor Validator

- **Project:** `P1_Sensor_Validator`
- **Requirements Covered:** `P1-REQ-001`, `P1-REQ-002`, `P1-REQ-003`
- **Interface Contract:** `INTERFACE_CONTRACT.json` (`p1_sensor_reading` v1.0.0 -> `p1_validation_result` v1.0.0)

## 1. Component Overview

`P1_Sensor_Validator` is a stateless validation stage with three logical components:
1. **`P1-C1` JSON Ingestion & Schema Parser:** Parses raw JSON text, verifies object structure, distinguishes syntax/type errors (`FAIL`) from missing required fields (`UNKNOWN`).
2. **`P1-C2` Range & Unit Validator:** Verifies `unit == "C"` and evaluates inclusive temperature bounds `[-20, 60]`.
3. **`P1-C3` Result & Reason Emitter:** Applies precedence rules (`FAIL > UNKNOWN > PASS`), generates `reason_code` and `reason`, and serializes `p1_validation_result` v1.0.0.

## 2. Architecture & Data-Flow Diagrams (Mermaid)

```mermaid
flowchart LR
    IN["Raw JSON Sensor Input\n{sensor_id, temperature, unit}"] --> C1["P1-C1\nJSON Ingestion & Schema Parser"]
    C1 -->|Malformed JSON / Wrong Type| C3["P1-C3\nResult & Reason Emitter"]
    C1 -->|Missing Field| C3
    C1 -->|Valid Fields| C2["P1-C2\nRange & Unit Validator\n(-20..60 C inclusive)"]
    C2 -->|Out of Range / Unsupported Unit| C3
    C2 -->|In Range| C3
    C3 --> OUT["p1_validation_result (v1.0.0)\nPASS / FAIL / UNKNOWN + reason"]
```

```mermaid
flowchart TD
    START([Receive Payload]) --> PARSE{Valid JSON Object?}
    PARSE -- No --> FAIL_M["status = FAIL\n(MALFORMED_INPUT)"]
    PARSE -- Yes --> TYPES{Field Types Valid?}
    TYPES -- No --> FAIL_M
    TYPES -- Yes --> MISS{All Required Fields Present?}
    MISS -- No --> UNK["status = UNKNOWN\n(MISSING_FIELD)"]
    MISS -- Yes --> UNIT{unit == 'C'?}
    UNIT -- No --> FAIL_U["status = FAIL\n(UNSUPPORTED_UNIT)"]
    UNIT -- Yes --> RNG{-20 <= temp <= 60?}
    RNG -- No --> FAIL_R["status = FAIL\n(OUT_OF_RANGE)"]
    RNG -- Yes --> PASS["status = PASS\n(VALID_IN_RANGE)"]
```

## 3. Architectural Boundaries

- **Upstream:** Raw campus sensor JSON messages.
- **Downstream:** `P2_Assurance_Engine` via versioned JSON contract `p1_validation_result` (`1.0.0`).
- **Constraints:** Stateless execution; no direct access to P2 evidence stores or P3 status policies.
