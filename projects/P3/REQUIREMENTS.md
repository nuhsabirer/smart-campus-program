# Requirements Specification — P3 Status Reporter

- **Project:** `P3_Status_Reporter`
- **Role in Pipeline:** Stage 3 (`P1 Sensor Validator -> P2 Assurance Engine -> P3 Status Reporter`)
- **Contract Reference:** `INTERFACE_CONTRACT.json` (`contract_version: "1.0.0"`)
- **Core Semantics:**
  - Malformed P1/P2 payload, any upstream `FAIL`, or inconsistent evidence -> **`RED`**
  - Missing records, any upstream `UNKNOWN`, or missing evidence -> **`UNKNOWN`** (when no `RED` condition exists)
  - All P1/P2 `PASS`, consistent & present evidence, but stale evidence -> **`AMBER`**
  - Non-empty P1/P2 records, all `PASS`, complete, consistent, and fresh evidence -> **`GREEN`**

---

## `P3-REQ-001`: Read P1 and P2 Records

- **Source:** `SC-LAB-v6-FAZ1B-P3-REQ-001` — Smart Campus lab guideline v6 (Faz 1B requirements table); local archive path: `drive-archive/Smart_Campus_Program/01_PROJECTS/P3_Status_Reporter/REQUIREMENTS.md`; version: `1.0`; Drive ID: `UNKNOWN`
- **Input:** `p3_report_input` (`1.0.0`) containing `p1_records` (array of `p1_validation_result` v1.0.0), `p2_records` (array of `p2_assurance_record` v1.0.0), `evaluation_time` (ISO-8601), and `max_evidence_age_seconds` (positive integer).
- **Output:** Validated collections of P1 and P2 records indexed by `record_id` / `p1_record_id`, or a `MALFORMED_RECORD` error flag driving `RED`.
- **Acceptance Criteria:**
  1. Strictly parses input JSON and validates every item in `p1_records` and `p2_records` against `contract_version == "1.0.0"` and required schema fields.
  2. Validates `evaluation_time` as ISO-8601 and `max_evidence_age_seconds` as an integer `> 0`.
  3. Malformed JSON, wrong container types, invalid `contract_version`, or schema-invalid records raise `MALFORMED_RECORD` and force `overall_rag_status: "RED"`.
  4. Syntactically valid input with empty `p1_records` or `p2_records` is accepted by the reader and passed to policy evaluation (`UNKNOWN`).
- **Planned Test ID:** `P3-TST-001`
- **Examples:**
  - **Positive (`GREEN`):** Valid `p1_records` (1 `PASS`) + matching `p2_records` (1 `PASS`, fresh & consistent) -> ingested cleanly and passes to `P3-REQ-002`.
  - **Negative (`RED`):** `p2_records` contains an item with `"contract_version": "0.9.0"` or missing `"status"` -> `MALFORMED_RECORD` flag raised -> `overall_rag_status: "RED"`.
  - **Unknown (`UNKNOWN`):** Valid `p3_report_input` with `p1_records: []` and `p2_records: []` -> ingested cleanly; zero records available -> `overall_rag_status: "UNKNOWN"`.

---

## `P3-REQ-002`: Flag Missing, Inconsistent, or Stale Evidence

- **Source:** `SC-LAB-v6-FAZ1B-P3-REQ-002` — Smart Campus lab guideline v6 (Faz 1B requirements table); local archive path: `drive-archive/Smart_Campus_Program/01_PROJECTS/P3_Status_Reporter/REQUIREMENTS.md`; version: `1.0`; Drive ID: `UNKNOWN`
- **Input:** Validated `p1_records`, `p2_records`, `evaluation_time`, and `max_evidence_age_seconds`.
- **Output:** Structured list of `flags` categorizing every anomaly as `MISSING_EVIDENCE`, `INCONSISTENT_EVIDENCE`, or `STALE_EVIDENCE` (with `record_id` and `detail`).
- **Acceptance Criteria:**
  1. **`MISSING_EVIDENCE`:** Raised if any P1 record has no matching P2 record (`p2.p1_record_id == p1.record_id`), if any P2 record has empty `evidence_ids` or null/blank `source_id`, or if `evidence_timestamp` is null/absent on a `PASS` P2 record.
  2. **`INCONSISTENT_EVIDENCE`:** Raised if a P2 record references an unknown `p1_record_id` (orphan P2), multiple conflicting P2 records exist for the same `p1_record_id`, `p2.sensor_id != p1.sensor_id`, `p2.p1_status != p1.status`, or `p2.status == "PASS"` while `p1.status != "PASS"`.
  3. **`STALE_EVIDENCE`:** Raised if `(evaluation_time - evidence_timestamp) > max_evidence_age_seconds` (or if `evidence_timestamp > evaluation_time`, flagged as `INCONSISTENT_EVIDENCE` clock skew).
- **Planned Test ID:** `P3-TST-002`
- **Examples:**
  - **Positive (`GREEN`):** P1 `p1-rec-001` (`PASS`, `TEMP-A-101`) matches P2 `p2-asr-001` (`PASS`, `TEMP-A-101`, `evidence_ids: ["EV-101"]`, age `60s <= 3600s`) -> `flags: []`.
  - **Negative (`RED`):** P1 `p1-rec-001` has `status: "FAIL"` and `sensor_id: "TEMP-A-101"`, while linked P2 claims `p1_status: "PASS"` -> `INCONSISTENT_EVIDENCE` flag raised -> `RED`.
  - **Unknown (`UNKNOWN`):** P1 `p1-rec-001` has `status: "PASS"` with no corresponding P2 record in `p2_records` -> `MISSING_EVIDENCE` flag raised -> `UNKNOWN`.

---

## `P3-REQ-003`: Compute `GREEN` / `AMBER` / `RED` / `UNKNOWN` with Explicit Policy

- **Source:** `SC-LAB-v6-FAZ1B-P3-REQ-003` — Smart Campus lab guideline v6 (Faz 1B requirements table); local archive path: `drive-archive/Smart_Campus_Program/01_PROJECTS/P3_Status_Reporter/REQUIREMENTS.md`; version: `1.0`; Drive ID: `UNKNOWN`
- **Input:** Validated `p1_records`, `p2_records`, and detected `flags` from `P3-REQ-001` and `P3-REQ-002`.
- **Output:** Conforming `p3_status_report` (`1.0.0`) containing `overall_rag_status`, `policy_version`, `summary_counts`, `flags`, and `policy_reason`.
- **Acceptance Criteria (Explicit Precedence Policy `P3-POLICY-1.0`):**
  1. **`RED` (Precedence 1 — Critical Failure / Integrity Violation):** Assigned if `MALFORMED_RECORD` occurred, OR any P1/P2 record has `status == "FAIL"`, OR any `INCONSISTENT_EVIDENCE` flag exists.
  2. **`UNKNOWN` (Precedence 2 — Insufficient / Unverified Evidence):** Assigned when no `RED` condition holds AND (`p1_records` is empty OR `p2_records` is empty OR any P1/P2 record has `status == "UNKNOWN"` OR any `MISSING_EVIDENCE` flag exists).
  3. **`AMBER` (Precedence 3 — Degraded Freshness):** Assigned when no `RED` or `UNKNOWN` condition holds (all records `PASS`, complete, consistent) AND at least one `STALE_EVIDENCE` flag exists.
  4. **`GREEN` (Precedence 4 — Full Assurance):** Assigned ONLY when `p1_records` and `p2_records` are non-empty, all P1 and P2 records are `PASS`, and `flags` is empty (`0` missing, `0` inconsistent, `0` stale).
- **Planned Test ID:** `P3-TST-003`
- **Examples:**
  - **Positive (`GREEN`):** Non-empty P1/P2 records, all `PASS`, `flags: []` -> `overall_rag_status: "GREEN"`.
  - **Negative (`RED` / `AMBER`):**
    - `RED`: Any `FAIL` record or `INCONSISTENT_EVIDENCE` -> `overall_rag_status: "RED"`.
    - `AMBER`: All records `PASS`, consistent & present, but `evidence_timestamp` is 2 hours old with `max_evidence_age_seconds = 3600` (`STALE_EVIDENCE`) -> `overall_rag_status: "AMBER"`.
  - **Unknown (`UNKNOWN`):** No `FAIL` or inconsistency, but 1 P2 record has `status: "UNKNOWN"` (`MISSING_EVIDENCE`) -> `overall_rag_status: "UNKNOWN"`.
