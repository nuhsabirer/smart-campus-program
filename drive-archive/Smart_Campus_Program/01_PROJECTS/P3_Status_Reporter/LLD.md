# Low-Level Design (LLD) — P3 Status Reporter

- **Project:** `P3_Status_Reporter`
- **Note:** Design-only specification (functions, algorithms, error states). No implementation code is included in this phase.

---

## 1. Module & Function Specifications

### `ingest_p1_p2_records(raw_payload: str) -> IngestionOutcome`
- **Maps to:** `P3-C1`, `P3-REQ-001`
- **Purpose:** Parse `p3_report_input` JSON and validate `p1_records`, `p2_records`, `evaluation_time`, and `max_evidence_age_seconds`.
- **Algorithm:**
  1. Decode `raw_payload` strictly (`allow_nan=False`). If invalid JSON or non-object root -> return `IngestionOutcome(malformed=True, flags=[MALFORMED_RECORD])`.
  2. Validate `evaluation_time` (ISO-8601) and `max_evidence_age_seconds` (integer `> 0`, not boolean). On failure -> add `MALFORMED_RECORD` flag.
  3. Validate `p1_records` is a list; validate each item against `p1_validation_result` v1.0.0 (`contract_version == "1.0.0"`, required keys, valid `status` enum). Detect duplicate `p1.record_id` values -> `INCONSISTENT_EVIDENCE`.
  4. Validate `p2_records` is a list; validate each item against `p2_assurance_record` v1.0.0.
  5. Return `IngestionOutcome` with validated record maps and any initial `MALFORMED_RECORD` / duplicate flags.

---

### `analyze_evidence_flags(p1_records: list, p2_records: list, evaluation_time: datetime, max_age_seconds: int) -> list[EvidenceFlag]`
- **Maps to:** `P3-C2`, `P3-REQ-002`
- **Purpose:** Cross-check P1 and P2 records and detect missing, inconsistent, and stale evidence.
- **Algorithm:**
  1. Build map `p1_by_id = {r.record_id: r}` and group `p2_by_p1_id = {p1_id: [p2_records]}`.
  2. For each `p1` in `p1_records`:
     - If `p1.record_id` not in `p2_by_p1_id`: emit `MISSING_EVIDENCE` (`detail="No P2 assurance record found for P1 record."`).
     - If `len(p2_by_p1_id[p1.record_id]) > 1`: emit `INCONSISTENT_EVIDENCE` (`detail="Multiple P2 records reference the same P1 record_id."`).
  3. For each `p2` in `p2_records`:
     - If `p2.p1_record_id` is `None` or not in `p1_by_id`: emit `INCONSISTENT_EVIDENCE` (`detail="Orphan P2 record with no matching P1 record."`).
     - Else compare against `p1 = p1_by_id[p2.p1_record_id]`:
       - If `p2.sensor_id != p1.sensor_id` or `p2.p1_status != p1.status`: emit `INCONSISTENT_EVIDENCE`.
       - If `p2.status == "PASS"` and `p1.status != "PASS"`: emit `INCONSISTENT_EVIDENCE`.
     - Check evidence completeness: if `p2.source_id` is null/blank or `len(p2.evidence_ids) == 0` or (`p2.status == "PASS"` and `p2.evidence_timestamp is None`): emit `MISSING_EVIDENCE`.
     - Check staleness when `p2.evidence_timestamp` is present:
       - Compute `age_seconds = (evaluation_time - evidence_timestamp).total_seconds()`.
       - If `age_seconds < 0`: emit `INCONSISTENT_EVIDENCE` (`detail="Evidence timestamp is in the future relative to evaluation_time."`).
       - Else if `age_seconds > max_age_seconds`: emit `STALE_EVIDENCE` (`detail=f"Evidence age {age_seconds}s exceeds max_evidence_age_seconds {max_age_seconds}s."`).
  4. Return consolidated sorted list of `EvidenceFlag`.

---

### `evaluate_status_policy(ingestion: IngestionOutcome, flags: list[EvidenceFlag], report_id: str) -> P3StatusReport`
- **Maps to:** `P3-C3`, `P3-REQ-003`
- **Purpose:** Compute `GREEN` / `AMBER` / `RED` / `UNKNOWN` under `P3-POLICY-1.0` and serialize `p3_status_report` v1.0.0.
- **Algorithm:**
  1. Check `RED`: if `ingestion.malformed` OR any `p1.status == "FAIL"` OR any `p2.status == "FAIL"` OR any flag has `flag_type in {"MALFORMED_RECORD", "INCONSISTENT_EVIDENCE"}` -> `overall_rag_status = "RED"`.
  2. Else check `UNKNOWN`: if `len(p1_records) == 0` OR `len(p2_records) == 0` OR any `p1.status == "UNKNOWN"` OR any `p2.status == "UNKNOWN"` OR any flag has `flag_type == "MISSING_EVIDENCE"` -> `overall_rag_status = "UNKNOWN"`.
  3. Else check `AMBER`: if any flag has `flag_type == "STALE_EVIDENCE"` -> `overall_rag_status = "AMBER"`.
  4. Else -> `overall_rag_status = "GREEN"`.
  5. Compute `summary_counts` (`p1_total`, `p1_pass`, `p1_fail`, `p1_unknown`, `p2_total`, `p2_pass`, `p2_fail`, `p2_unknown`, `missing_flags`, `inconsistent_flags`, `stale_flags`) and non-empty `policy_reason`.

---

## 2. Error & Status State Matrix (`P3-POLICY-1.0`)

| Precedence | `overall_rag_status` | Trigger Conditions |
|---|---|---|
| **1 (Highest)** | `RED` | `MALFORMED_RECORD`, any P1/P2 `FAIL`, or any `INCONSISTENT_EVIDENCE` (including future timestamps, orphan P2, mismatched `sensor_id`/`p1_status`, duplicate `p1_record_id`) |
| **2** | `UNKNOWN` | No `RED` condition, AND (`p1_records` empty, `p2_records` empty, any P1/P2 `UNKNOWN`, or any `MISSING_EVIDENCE`) |
| **3** | `AMBER` | No `RED` or `UNKNOWN` condition, AND >= 1 `STALE_EVIDENCE` flag |
| **4 (Lowest)** | `GREEN` | Non-empty `p1_records` & `p2_records`, all P1/P2 `PASS`, zero flags (`missing=0`, `inconsistent=0`, `stale=0`) |
