# Requirements Specification — P1 Sensor Validator

- **Project:** `P1_Sensor_Validator`
- **Role in Pipeline:** Stage 1 (`P1 Sensor Validator -> P2 Assurance Engine -> P3 Status Reporter`)
- **Contract Reference:** `INTERFACE_CONTRACT.json` (`contract_version: "1.0.0"`)
- **Core Semantics:**
  - Malformed input, wrong field types, unsupported unit, or out-of-range temperature -> **`FAIL`**
  - Missing required field (`sensor_id`, `temperature`, or `unit` absent, `null`, or empty string) -> **`UNKNOWN`**
  - Valid JSON with all required fields and `-20 <= temperature <= 60` in `"C"` -> **`PASS`**

---

## `P1-REQ-001`: Read JSON `{sensor_id, temperature, unit}`

- **Source:** `SC-LAB-v6-FAZ1B-P1-REQ-001` — Smart Campus lab guideline v6 (Faz 1B requirements table); local archive path: `drive-archive/Smart_Campus_Program/01_PROJECTS/P1_Sensor_Validator/REQUIREMENTS.md`; version: `1.0`; Drive ID: `UNKNOWN`
- **Input:** Raw JSON payload representing a sensor reading (`sensor_id`, `temperature`, `unit`).
- **Output:** Normalized internal reading structure (or structured error/missing-field classification) ready for range evaluation and emission as `p1_validation_result` (`1.0.0`).
- **Acceptance Criteria:**
  1. Valid JSON object containing string `sensor_id` (non-empty), finite numeric `temperature` (int or float, not boolean), and string `unit` (non-empty) is parsed and accepted for range evaluation.
  2. Syntax-invalid JSON, non-object JSON (e.g., array/primitive), or type-invalid fields (e.g., `temperature: "22.5"`, `temperature: true`, `sensor_id: 123`) are classified as `FAIL` (`reason_code: "MALFORMED_INPUT"`).
  3. Syntactically valid JSON object missing any of `sensor_id`, `temperature`, or `unit` (or having `null` / empty-whitespace string for `sensor_id` or `unit`) is classified as `UNKNOWN` (`reason_code: "MISSING_FIELD"`).
- **Planned Test ID:** `P1-TST-001`
- **Examples:**
  - **Positive (`PASS`):** `{"sensor_id": "TEMP-A-101", "temperature": 22.5, "unit": "C"}` -> Parsed cleanly (`sensor_id="TEMP-A-101"`, `temperature=22.5`, `unit="C"`), proceeds to `P1-REQ-002`.
  - **Negative (`FAIL`):** `{"sensor_id": "TEMP-A-101", "temperature": "twenty-two", "unit": "C"}` (or invalid JSON `"{bad json"`) -> `status: "FAIL"`, `reason_code: "MALFORMED_INPUT"`.
  - **Unknown (`UNKNOWN`):** `{"sensor_id": "TEMP-A-101", "unit": "C"}` (`temperature` field missing) -> `status: "UNKNOWN"`, `reason_code: "MISSING_FIELD"`.

---

## `P1-REQ-002`: Validate Temperature Range `-20..60` C Inclusive

- **Source:** `SC-LAB-v6-FAZ1B-P1-REQ-002` — Smart Campus lab guideline v6 (Faz 1B requirements table); local archive path: `drive-archive/Smart_Campus_Program/01_PROJECTS/P1_Sensor_Validator/REQUIREMENTS.md`; version: `1.0`; Drive ID: `UNKNOWN`
- **Input:** Parsed fields `{sensor_id, temperature, unit}` from `P1-REQ-001`.
- **Output:** Range validation outcome (`IN_RANGE`, `OUT_OF_RANGE`, `UNSUPPORTED_UNIT`, or `MISSING_FIELD` pass-through).
- **Acceptance Criteria:**
  1. `unit` must equal `"C"` (Celsius). Any non-empty unsupported unit (e.g., `"F"`, `"K"`, `"degC"`) produces `FAIL` (`reason_code: "UNSUPPORTED_UNIT"`).
  2. When `unit == "C"`, `temperature` must satisfy `-20.0 <= temperature <= 60.0` (boundaries `-20` and `60` are inclusive and valid).
  3. When `unit == "C"` and `temperature < -20.0` or `temperature > 60.0`, outcome is `FAIL` (`reason_code: "OUT_OF_RANGE"`).
  4. If upstream `P1-REQ-001` classified the reading as `FAIL` or `UNKNOWN`, range evaluation does not override `FAIL` to `PASS` and preserves `UNKNOWN` for missing fields.
- **Planned Test ID:** `P1-TST-002`
- **Examples:**
  - **Positive (`PASS`):** `{"sensor_id": "TEMP-A-101", "temperature": -20, "unit": "C"}` and `{"sensor_id": "TEMP-A-101", "temperature": 60.0, "unit": "C"}` -> Both within inclusive `[-20, 60] C` -> `PASS`.
  - **Negative (`FAIL`):** `{"sensor_id": "TEMP-A-101", "temperature": 60.1, "unit": "C"}` -> `status: "FAIL"`, `reason_code: "OUT_OF_RANGE"` (likewise `temperature: 70, unit: "F"` -> `FAIL`, `UNSUPPORTED_UNIT`).
  - **Unknown (`UNKNOWN`):** `{"sensor_id": "TEMP-A-101", "temperature": null, "unit": "C"}` -> Cannot evaluate range because `temperature` is missing -> `status: "UNKNOWN"`, `reason_code: "MISSING_FIELD"`.

---

## `P1-REQ-003`: Emit `PASS` / `FAIL` / `UNKNOWN` Result with Reason

- **Source:** `SC-LAB-v6-FAZ1B-P1-REQ-003` — Smart Campus lab guideline v6 (Faz 1B requirements table); local archive path: `drive-archive/Smart_Campus_Program/01_PROJECTS/P1_Sensor_Validator/REQUIREMENTS.md`; version: `1.0`; Drive ID: `UNKNOWN`
- **Input:** Parsing outcome (`P1-REQ-001`) and range-validation outcome (`P1-REQ-002`).
- **Output:** Conforming `p1_validation_result` JSON object (`contract_version: "1.0.0"`) containing `record_id`, `sensor_id`, `temperature`, `unit`, `status`, `reason_code`, `reason`, and `evaluated_at`.
- **Acceptance Criteria:**
  1. `status` MUST be strictly one of `"PASS"`, `"FAIL"`, or `"UNKNOWN"`.
  2. `reason_code` and non-empty human-readable `reason` MUST always be populated explaining the classification.
  3. Precedence rule: malformed/out-of-range/unsupported-unit (`FAIL`) takes precedence over missing-field (`UNKNOWN`) if both occur in the same payload (e.g., malformed `temperature` type alongside missing `unit` -> `FAIL`).
  4. Output strictly conforms to `P1_Sensor_Validator/INTERFACE_CONTRACT.json` (`p1_validation_result` v1.0.0) so `P2_Assurance_Engine` can ingest it deterministically.
- **Planned Test ID:** `P1-TST-003`
- **Examples:**
  - **Positive (`PASS`):** Output emits `"status": "PASS"`, `"reason_code": "VALID_IN_RANGE"`, `"reason": "Temperature 22.5 C is within inclusive range [-20, 60] C."`.
  - **Negative (`FAIL`):** Output emits `"status": "FAIL"`, `"reason_code": "OUT_OF_RANGE"`, `"reason": "Temperature -20.5 C is outside inclusive range [-20, 60] C."`.
  - **Unknown (`UNKNOWN`):** Output emits `"status": "UNKNOWN"`, `"reason_code": "MISSING_FIELD"`, `"reason": "Missing required field(s): unit."`.
