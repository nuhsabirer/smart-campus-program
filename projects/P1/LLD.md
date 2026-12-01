# Low-Level Design (LLD) — P1 Sensor Validator

- **Project:** `P1_Sensor_Validator`
- **Note:** Design-only specification (functions, algorithms, error states). No implementation code is included in this phase.

---

## 1. Module & Function Specifications

### `parse_sensor_payload(raw_payload: str) -> ParseOutcome`
- **Maps to:** `P1-C1`, `P1-REQ-001`
- **Purpose:** Decode raw JSON string and classify structural validity, field types, and missing required fields.
- **Algorithm:**
  1. Attempt strict JSON decoding (`allow_nan=False` / reject `NaN`, `Infinity`, `-Infinity`). If decoding fails, return `ParseOutcome(state="FAIL", reason_code="MALFORMED_INPUT", reason="Invalid JSON syntax.")`.
  2. Check that decoded root value is a JSON object (`dict`/map). If not, return `ParseOutcome(state="FAIL", reason_code="MALFORMED_INPUT", reason="Payload root must be a JSON object.")`.
  3. Inspect present fields for type correctness before missing-field checks (to uphold `FAIL > UNKNOWN` precedence):
     - If `"sensor_id"` is present and not `null` and not a string -> `FAIL` (`MALFORMED_INPUT`).
     - If `"temperature"` is present and not `null` and (is boolean OR not a finite number) -> `FAIL` (`MALFORMED_INPUT`).
     - If `"unit"` is present and not `null` and not a string -> `FAIL` (`MALFORMED_INPUT`).
  4. Check missing/empty required fields:
     - `sensor_id` missing, `null`, or blank after trim -> record `"sensor_id"` in `missing_fields`.
     - `temperature` missing or `null` -> record `"temperature"` in `missing_fields`.
     - `unit` missing, `null`, or blank after trim -> record `"unit"` in `missing_fields`.
     - If `missing_fields` is non-empty, return `ParseOutcome(state="UNKNOWN", reason_code="MISSING_FIELD", reason=f"Missing required field(s): {', '.join(missing_fields)}.")`.
  5. Return `ParseOutcome(state="OK", sensor_id=trimmed_id, temperature=float(temperature), unit=trimmed_unit)`.

---

### `validate_temperature_bounds(sensor_id: str, temperature: float, unit: str) -> RangeOutcome`
- **Maps to:** `P1-C2`, `P1-REQ-002`
- **Purpose:** Verify unit is Celsius (`"C"`) and temperature is within `[-20.0, 60.0]` inclusive.
- **Algorithm:**
  1. Constants: `ALLOWED_UNIT = "C"`, `MIN_TEMP_C = -20.0`, `MAX_TEMP_C = 60.0`.
  2. If `unit != ALLOWED_UNIT`:
     - Return `RangeOutcome(state="FAIL", reason_code="UNSUPPORTED_UNIT", reason=f"Unsupported unit '{unit}'; expected 'C'.")`.
  3. If `temperature < MIN_TEMP_C` or `temperature > MAX_TEMP_C`:
     - Return `RangeOutcome(state="FAIL", reason_code="OUT_OF_RANGE", reason=f"Temperature {temperature} C is outside inclusive range [-20, 60] C.")`.
  4. Return `RangeOutcome(state="PASS", reason_code="VALID_IN_RANGE", reason=f"Temperature {temperature} C is within inclusive range [-20, 60] C.")`.

---

### `build_p1_result(parse_outcome: ParseOutcome, range_outcome: RangeOutcome | None, record_id: str, evaluated_at: str) -> P1ValidationResult`
- **Maps to:** `P1-C3`, `P1-REQ-003`
- **Purpose:** Assemble the versioned `p1_validation_result` (`1.0.0`) output dictionary.
- **Algorithm:**
  1. If `parse_outcome.state != "OK"`, use `parse_outcome.state` (`"FAIL"` or `"UNKNOWN"`), `parse_outcome.reason_code`, and `parse_outcome.reason`; populate available normalized fields (`null` where unavailable).
  2. Else use `range_outcome.state` (`"PASS"` or `"FAIL"`), `range_outcome.reason_code`, and `range_outcome.reason`.
  3. Attach `contract_version = "1.0.0"`, `record_id`, and `evaluated_at` (ISO-8601).
  4. Validate outgoing record against `INTERFACE_CONTRACT.json` before returning.

---

### `validate_sensor_reading(raw_payload: str, record_id: str, evaluated_at: str) -> P1ValidationResult`
- **Maps to:** `P1-C1`, `P1-C2`, `P1-C3` (Orchestrator)
- **Purpose:** Entry point chaining `parse_sensor_payload` -> (if `"OK"`) `validate_temperature_bounds` -> `build_p1_result`.

---

## 2. Error & Status State Matrix

| State / Condition | Terminal `status` | `reason_code` | Trigger Condition |
|---|---|---|---|
| Valid in-range Celsius reading | `PASS` | `VALID_IN_RANGE` | Valid JSON, all fields present, `unit == "C"`, `-20 <= temperature <= 60` |
| Invalid JSON syntax / non-object / wrong type | `FAIL` | `MALFORMED_INPUT` | Unparseable JSON, non-object root, non-finite number, boolean/string temperature, non-string ID/unit |
| Non-Celsius unit | `FAIL` | `UNSUPPORTED_UNIT` | `unit` present and non-empty, `unit != "C"` |
| Out-of-bounds temperature | `FAIL` | `OUT_OF_RANGE` | `unit == "C"` and (`temperature < -20` or `temperature > 60`) |
| Absent or null/blank required field | `UNKNOWN` | `MISSING_FIELD` | One or more of `sensor_id`, `temperature`, `unit` missing, `null`, or blank |
