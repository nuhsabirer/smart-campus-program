# Requirements Specification — P2 Assurance Engine

- **Project:** `P2_Assurance_Engine`
- **Role in Pipeline:** Stage 2 (`P1 Sensor Validator -> P2 Assurance Engine -> P3 Status Reporter`)
- **Contract Reference:** `INTERFACE_CONTRACT.json` (`contract_version: "1.0.0"`)
- **Core Semantics:**
  - Malformed P1 result or malformed provenance envelope -> **`FAIL`**
  - Upstream P1 `FAIL` -> **`FAIL`**
  - Missing `source_id`, missing/empty `evidence_ids`, or upstream P1 `UNKNOWN` -> **`UNKNOWN`** (never **`PASS`**)
  - Upstream P1 `PASS` + non-empty `source_id` + non-empty `evidence_ids` -> **`PASS`**

---

## `P2-REQ-001`: Read P1 Result

- **Source:** `SC-LAB-v6-FAZ1B-P2-REQ-001` — Smart Campus lab guideline v6 (Faz 1B requirements table); local archive path: `drive-archive/Smart_Campus_Program/01_PROJECTS/P2_Assurance_Engine/REQUIREMENTS.md`; version: `1.0`; Drive ID: `UNKNOWN`
- **Input:** `p2_assurance_input` (`1.0.0`) containing `p1_result` (conforming to `p1_validation_result` v1.0.0) and optional/required `provenance` metadata.
- **Output:** Validated internal representation of the upstream P1 result (`record_id`, `sensor_id`, `status`, `reason_code`, `evaluated_at`) or a `FAIL` classification if malformed.
- **Acceptance Criteria:**
  1. Parses `p1_result` and verifies `contract_version == "1.0.0"`, non-empty `record_id`, `status` in `{"PASS", "FAIL", "UNKNOWN"}`, non-empty `reason_code`, `reason`, and valid ISO-8601 `evaluated_at`.
  2. Malformed JSON, unsupported `contract_version`, missing `p1_result` object, or invalid `status` enum produces `FAIL` (`reason_code: "MALFORMED_P1_RESULT"`).
  3. Upstream `p1_result.status == "FAIL"` is preserved as P2 `FAIL` (`reason_code: "UPSTREAM_P1_FAIL"`).
- **Planned Test ID:** `P2-TST-001`
- **Examples:**
  - **Positive (`PASS`):** Valid `p1_result` (`record_id: "p1-rec-001"`, `status: "PASS"`) with valid `provenance` -> ingested cleanly and forwarded for provenance linking.
  - **Negative (`FAIL`):** `p1_result` has `"status": "OK"` (invalid enum) or `"contract_version": "2.0.0"` -> P2 outputs `"status": "FAIL"`, `"reason_code": "MALFORMED_P1_RESULT"`.
  - **Unknown (`UNKNOWN`):** Valid `p1_result` with `"status": "UNKNOWN"` (`MISSING_FIELD` from P1) and valid provenance -> P2 cannot assert `PASS`; outputs `"status": "UNKNOWN"`, `"reason_code": "UPSTREAM_P1_UNKNOWN"`.

---

## `P2-REQ-002`: Link P1 Result to `source_id` + `evidence_ids`

- **Source:** `SC-LAB-v6-FAZ1B-P2-REQ-002` — Smart Campus lab guideline v6 (Faz 1B requirements table); local archive path: `drive-archive/Smart_Campus_Program/01_PROJECTS/P2_Assurance_Engine/REQUIREMENTS.md`; version: `1.0`; Drive ID: `UNKNOWN`
- **Input:** Validated `p1_result` and `provenance` block (`source_id`, `evidence_ids`, optional `evidence_timestamp`).
- **Output:** Linked `p2_assurance_record` (`1.0.0`) carrying `assurance_id`, `p1_record_id`, `sensor_id`, `p1_status`, `source_id`, `evidence_ids`, and `evidence_timestamp`.
- **Acceptance Criteria:**
  1. Associates `p1_result.record_id` (`p1_record_id`) with non-empty string `source_id` and non-empty list of unique non-empty string `evidence_ids`.
  2. Rejects malformed provenance types (e.g., `evidence_ids` is a string instead of a list, or contains non-string elements) as `FAIL` (`reason_code: "MALFORMED_PROVENANCE"`).
  3. Preserves linkage fields (`p1_record_id`, `source_id`, `evidence_ids`) in the emitted `p2_assurance_record` for downstream audit by `P3_Status_Reporter`.
- **Planned Test ID:** `P2-TST-002`
- **Examples:**
  - **Positive (`PASS`):** `p1_result` (`PASS`, `p1-rec-001`) + `source_id: "campus-bldg-a-gw-01"`, `evidence_ids: ["EV-101", "EV-102"]` -> linked record emitted with `status: "PASS"`.
  - **Negative (`FAIL`):** `evidence_ids: "EV-101"` (not an array) or `evidence_ids: [123]` -> `status: "FAIL"`, `reason_code: "MALFORMED_PROVENANCE"`.
  - **Unknown (`UNKNOWN`):** `p1_result` (`PASS`, `p1-rec-001`) + `source_id: "campus-bldg-a-gw-01"` + `evidence_ids: []` -> linked with empty `evidence_ids`, `status: "UNKNOWN"`, `reason_code: "MISSING_EVIDENCE"`.

---

## `P2-REQ-003`: Missing Evidence -> `UNKNOWN`, Never `PASS`

- **Source:** `SC-LAB-v6-FAZ1B-P2-REQ-003` — Smart Campus lab guideline v6 (Faz 1B requirements table); local archive path: `drive-archive/Smart_Campus_Program/01_PROJECTS/P2_Assurance_Engine/REQUIREMENTS.md`; version: `1.0`; Drive ID: `UNKNOWN`
- **Input:** Validated `p1_result` and `provenance` linking outcome (`P2-REQ-001`, `P2-REQ-002`).
- **Output:** Conforming `p2_assurance_record` (`1.0.0`) where `status` is strictly governed by the fail-safe evidence rule.
- **Acceptance Criteria:**
  1. If `provenance` is missing, `source_id` is missing/null/blank, or `evidence_ids` is missing/null/empty, P2 MUST NOT emit `PASS`; if no `FAIL` condition exists, P2 MUST emit `status: "UNKNOWN"` (`reason_code: "MISSING_EVIDENCE"`).
  2. Precedence rule: `FAIL` (malformed P1/provenance or `p1_result.status == "FAIL"`) > `UNKNOWN` (missing evidence or `p1_result.status == "UNKNOWN"`) > `PASS`.
  3. Output strictly conforms to `P2_Assurance_Engine/INTERFACE_CONTRACT.json` (`p2_assurance_record` v1.0.0) for ingestion by `P3_Status_Reporter`.
- **Planned Test ID:** `P2-TST-003`
- **Examples:**
  - **Positive (`PASS`):** `p1_result.status == "PASS"`, `source_id == "campus-bldg-a-gw-01"`, `evidence_ids == ["EV-101"]` -> `status: "PASS"`, `reason_code: "ASSURANCE_LINKED_PASS"`.
  - **Negative (`FAIL`):** `p1_result.status == "FAIL"` even when `source_id` and `evidence_ids` are present -> `status: "FAIL"`, `reason_code: "UPSTREAM_P1_FAIL"`.
  - **Unknown (`UNKNOWN`):** `p1_result.status == "PASS"`, `source_id == null`, `evidence_ids == []` -> `status: "UNKNOWN"`, `reason_code: "MISSING_EVIDENCE"` (never `PASS`).
