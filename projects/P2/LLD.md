# Low-Level Design (LLD) — P2 Assurance Engine

- **Project:** `P2_Assurance_Engine`
- **Note:** Design-only specification (functions, algorithms, error states). No implementation code is included in this phase.

---

## 1. Module & Function Specifications

### `read_p1_result(raw_payload: str) -> P1ReadOutcome`
- **Maps to:** `P2-C1`, `P2-REQ-001`
- **Purpose:** Parse input JSON envelope and validate embedded `p1_result` against `p1_validation_result` v1.0.0.
- **Algorithm:**
  1. Decode `raw_payload` strictly (`allow_nan=False`). On failure or non-object root -> return `FAIL` (`MALFORMED_P1_RESULT`).
  2. Extract `p1_result`. Verify it is a JSON object with `contract_version == "1.0.0"`, non-empty string `record_id`, `status in {"PASS", "FAIL", "UNKNOWN"}`, non-empty `reason_code`, non-empty `reason`, and valid ISO-8601 `evaluated_at`.
  3. On any schema/type violation -> return `FAIL` (`MALFORMED_P1_RESULT`).
  4. Return `P1ReadOutcome(state="OK", p1_result=validated_p1, provenance=raw_obj.get("provenance"))`.

---

### `link_provenance(p1_result: dict, provenance: Any) -> ProvenanceOutcome`
- **Maps to:** `P2-C2`, `P2-REQ-002`
- **Purpose:** Validate provenance types and determine whether `source_id` and `evidence_ids` are linked and non-empty.
- **Algorithm:**
  1. If `provenance` is `None` or missing -> return `ProvenanceOutcome(state="MISSING_EVIDENCE", source_id=None, evidence_ids=[], evidence_timestamp=None, missing_items=["provenance"])`.
  2. If `provenance` is not a JSON object -> return `ProvenanceOutcome(state="FAIL", reason_code="MALFORMED_PROVENANCE", reason="provenance must be a JSON object.")`.
  3. Validate `source_id` type: if present and not `null` and not a string -> `FAIL` (`MALFORMED_PROVENANCE`).
  4. Validate `evidence_ids` type: if present and not `null`:
     - Must be a list; every element must be a non-empty string. Otherwise -> `FAIL` (`MALFORMED_PROVENANCE`).
     - Deduplicate preserving order while checking non-empty trimmed strings.
  5. Validate `evidence_timestamp` (optional): if present and not `null`, must be a valid ISO-8601 date-time string; otherwise -> `FAIL` (`MALFORMED_PROVENANCE`).
  6. Check completeness:
     - If `source_id` is missing/null/blank or `evidence_ids` is missing/null/empty -> return `ProvenanceOutcome(state="MISSING_EVIDENCE", ...)` listing missing items (`source_id`, `evidence_ids`).
  7. Return `ProvenanceOutcome(state="OK", source_id=trimmed_source_id, evidence_ids=unique_ids, evidence_timestamp=ts)`.

---

### `evaluate_assurance(p1_read: P1ReadOutcome, prov: ProvenanceOutcome, assurance_id: str, evaluated_at: str) -> P2AssuranceRecord`
- **Maps to:** `P2-C3`, `P2-REQ-003`
- **Purpose:** Enforce fail-safe assurance decision rules and emit `p2_assurance_record` v1.0.0.
- **Algorithm:**
  1. If `p1_read.state == "FAIL"` -> emit `status="FAIL"`, `reason_code="MALFORMED_P1_RESULT"`.
  2. Else if `prov.state == "FAIL"` -> emit `status="FAIL"`, `reason_code="MALFORMED_PROVENANCE"`.
  3. Else if `p1_read.p1_result.status == "FAIL"` -> emit `status="FAIL"`, `reason_code="UPSTREAM_P1_FAIL"`, preserving `source_id` and `evidence_ids` if parsed.
  4. Else if `prov.state == "MISSING_EVIDENCE"` -> emit `status="UNKNOWN"`, `reason_code="MISSING_EVIDENCE"` (**never `PASS`**).
  5. Else if `p1_read.p1_result.status == "UNKNOWN"` -> emit `status="UNKNOWN"`, `reason_code="UPSTREAM_P1_UNKNOWN"`.
  6. Else (`p1_result.status == "PASS"` and `prov.state == "OK"`) -> emit `status="PASS"`, `reason_code="ASSURANCE_LINKED_PASS"`.
  7. Attach `contract_version="1.0.0"`, `assurance_id`, `p1_record_id`, `sensor_id`, `p1_status`, and `evaluated_at`.

---

## 2. Error & Status State Matrix

| State / Condition | Terminal `status` | `reason_code` | Trigger Condition |
|---|---|---|---|
| Valid P1 `PASS` + valid `source_id` + non-empty `evidence_ids` | `PASS` | `ASSURANCE_LINKED_PASS` | All upstream and provenance checks succeed |
| Invalid JSON / invalid `p1_result` schema | `FAIL` | `MALFORMED_P1_RESULT` | Parse error, wrong `contract_version`, or invalid P1 fields |
| Invalid `provenance` field types | `FAIL` | `MALFORMED_PROVENANCE` | Non-object provenance, non-array `evidence_ids`, invalid timestamp |
| Upstream P1 `FAIL` | `FAIL` | `UPSTREAM_P1_FAIL` | `p1_result.status == "FAIL"` |
| Missing/empty `source_id` or `evidence_ids` | `UNKNOWN` | `MISSING_EVIDENCE` | Absent/null/blank `source_id` or absent/empty `evidence_ids` (even when `p1_status == "PASS"`) |
| Upstream P1 `UNKNOWN` with valid provenance | `UNKNOWN` | `UPSTREAM_P1_UNKNOWN` | `p1_result.status == "UNKNOWN"` and provenance present |
