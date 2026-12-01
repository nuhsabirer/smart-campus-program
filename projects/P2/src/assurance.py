"""P2 Assurance Engine implementation (Python standard library only)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import json
import math
from typing import Any

CONTRACT_VERSION = "1.0.0"

VALID_STATUSES = frozenset({"PASS", "FAIL", "UNKNOWN"})
VALID_REASON_CODES = frozenset(
    {
        "ASSURANCE_LINKED_PASS",
        "MALFORMED_P1_RESULT",
        "MALFORMED_PROVENANCE",
        "UPSTREAM_P1_FAIL",
        "MISSING_EVIDENCE",
        "UPSTREAM_P1_UNKNOWN",
    }
)
REQUIRED_P1_KEYS = (
    "contract_version",
    "record_id",
    "sensor_id",
    "temperature",
    "unit",
    "status",
    "reason_code",
    "reason",
    "evaluated_at",
)
REQUIRED_OUTPUT_KEYS = (
    "contract_version",
    "assurance_id",
    "p1_record_id",
    "sensor_id",
    "p1_status",
    "source_id",
    "evidence_ids",
    "evidence_timestamp",
    "status",
    "reason_code",
    "reason",
    "evaluated_at",
)


@dataclass(frozen=True)
class P1ReadOutcome:
    """Outcome of P2-C1 P1 result parsing and contract verification."""

    state: str
    p1_result: dict[str, Any] | None = None
    provenance: Any = None
    reason_code: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class ProvenanceOutcome:
    """Outcome of P2-C2 source_id and evidence_ids linking."""

    state: str
    source_id: str | None = None
    evidence_ids: list[str] = field(default_factory=list)
    evidence_timestamp: str | None = None
    missing_items: list[str] = field(default_factory=list)
    reason_code: str | None = None
    reason: str | None = None


def _reject_non_finite(token: str) -> Any:
    """Reject non-standard JSON constants such as NaN or Infinity."""
    raise ValueError(f"Non-finite JSON constant not allowed: {token}")


def _is_valid_iso8601(value: Any) -> bool:
    """Verify value is a non-empty ISO-8601 date-time string."""
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = f"{value[:-1]}+00:00" if value.endswith("Z") else value
    try:
        datetime.fromisoformat(normalized)
    except ValueError:
        return False
    return True


def _validate_p1_dict(p1_result: Any) -> str | None:
    """Return an error message if p1_result violates p1_validation_result v1.0.0."""
    if not isinstance(p1_result, dict):
        return "Field 'p1_result' must be a JSON object."
    for key in REQUIRED_P1_KEYS:
        if key not in p1_result:
            return f"p1_result missing required key '{key}'."
    if p1_result["contract_version"] != CONTRACT_VERSION:
        return (
            f"Unsupported p1_result contract_version "
            f"'{p1_result['contract_version']}'."
        )
    record_id = p1_result["record_id"]
    if not isinstance(record_id, str) or not record_id.strip():
        return "p1_result.record_id must be a non-empty string."
    if p1_result["sensor_id"] is not None and not isinstance(p1_result["sensor_id"], str):
        return "p1_result.sensor_id must be a string or null."
    temp = p1_result["temperature"]
    if temp is not None and (
        isinstance(temp, bool)
        or not isinstance(temp, (int, float))
        or not math.isfinite(temp)
    ):
        return "p1_result.temperature must be a finite number or null."
    if p1_result["unit"] is not None and not isinstance(p1_result["unit"], str):
        return "p1_result.unit must be a string or null."
    if p1_result["status"] not in VALID_STATUSES:
        return f"Invalid p1_result.status '{p1_result['status']}'."
    if not isinstance(p1_result["reason_code"], str) or not p1_result["reason_code"].strip():
        return "p1_result.reason_code must be a non-empty string."
    if not isinstance(p1_result["reason"], str) or not p1_result["reason"].strip():
        return "p1_result.reason must be a non-empty string."
    if not _is_valid_iso8601(p1_result["evaluated_at"]):
        return "p1_result.evaluated_at must be a valid ISO-8601 timestamp."
    return None


def _validate_output_contract(record: dict[str, Any]) -> None:
    """Verify outgoing dict conforms to p2_assurance_record v1.0.0."""
    for key in REQUIRED_OUTPUT_KEYS:
        if key not in record:
            raise ValueError(f"Missing output contract key: {key}")
    if record["contract_version"] != CONTRACT_VERSION:
        raise ValueError("Invalid contract_version in output")
    if not isinstance(record["assurance_id"], str) or not record["assurance_id"].strip():
        raise ValueError("assurance_id must be a non-empty string")
    if record["status"] not in VALID_STATUSES:
        raise ValueError(f"Invalid status: {record['status']}")
    if record["reason_code"] not in VALID_REASON_CODES:
        raise ValueError(f"Invalid reason_code: {record['reason_code']}")
    if not isinstance(record["reason"], str) or not record["reason"].strip():
        raise ValueError("reason must be a non-empty string")
    if not _is_valid_iso8601(record["evaluated_at"]):
        raise ValueError("evaluated_at must be a valid ISO-8601 timestamp")


def read_p1_result(raw_payload: str) -> P1ReadOutcome:
    """Parse p2_assurance_input JSON and validate embedded p1_result v1.0.0."""
    if not isinstance(raw_payload, str):
        return P1ReadOutcome(
            state="FAIL",
            reason_code="MALFORMED_P1_RESULT",
            reason="Raw payload must be a JSON string.",
        )

    try:
        decoded = json.loads(raw_payload, parse_constant=_reject_non_finite)
    except (ValueError, TypeError):
        return P1ReadOutcome(
            state="FAIL",
            reason_code="MALFORMED_P1_RESULT",
            reason="Invalid JSON syntax.",
        )

    if not isinstance(decoded, dict):
        return P1ReadOutcome(
            state="FAIL",
            reason_code="MALFORMED_P1_RESULT",
            reason="Payload root must be a JSON object.",
        )

    if "p1_result" not in decoded:
        return P1ReadOutcome(
            state="FAIL",
            reason_code="MALFORMED_P1_RESULT",
            reason="Missing required key 'p1_result'.",
        )

    p1_result = decoded["p1_result"]
    err = _validate_p1_dict(p1_result)
    if err is not None:
        return P1ReadOutcome(
            state="FAIL",
            reason_code="MALFORMED_P1_RESULT",
            reason=err,
        )

    return P1ReadOutcome(
        state="OK",
        p1_result=p1_result,
        provenance=decoded.get("provenance"),
    )


def link_provenance(p1_result: dict[str, Any], provenance: Any) -> ProvenanceOutcome:
    """Validate provenance types and link source_id + evidence_ids to p1_result."""
    del p1_result  # Signature preserved per LLD; linkage uses returned ProvenanceOutcome.
    if provenance is None:
        return ProvenanceOutcome(
            state="MISSING_EVIDENCE",
            missing_items=["provenance"],
        )

    if not isinstance(provenance, dict):
        return ProvenanceOutcome(
            state="FAIL",
            reason_code="MALFORMED_PROVENANCE",
            reason="Field 'provenance' must be a JSON object.",
        )

    raw_source = provenance.get("source_id")
    if raw_source is not None and not isinstance(raw_source, str):
        return ProvenanceOutcome(
            state="FAIL",
            reason_code="MALFORMED_PROVENANCE",
            reason="provenance.source_id must be a string or null.",
        )

    raw_evidence = provenance.get("evidence_ids")
    unique_ids: list[str] = []
    if raw_evidence is not None:
        if not isinstance(raw_evidence, list):
            return ProvenanceOutcome(
                state="FAIL",
                reason_code="MALFORMED_PROVENANCE",
                reason="provenance.evidence_ids must be a list of non-empty strings.",
            )
        seen: set[str] = set()
        for item in raw_evidence:
            if not isinstance(item, str) or not item.strip():
                return ProvenanceOutcome(
                    state="FAIL",
                    reason_code="MALFORMED_PROVENANCE",
                    reason="Each entry in provenance.evidence_ids must be a non-empty string.",
                )
            trimmed = item.strip()
            if trimmed not in seen:
                seen.add(trimmed)
                unique_ids.append(trimmed)

    raw_ts = provenance.get("evidence_timestamp")
    normalized_ts: str | None = None
    if raw_ts is not None:
        if not _is_valid_iso8601(raw_ts):
            return ProvenanceOutcome(
                state="FAIL",
                reason_code="MALFORMED_PROVENANCE",
                reason="provenance.evidence_timestamp must be a valid ISO-8601 string.",
            )
        normalized_ts = raw_ts.strip()

    trimmed_source = raw_source.strip() if isinstance(raw_source, str) else ""
    normalized_source = trimmed_source if trimmed_source else None

    missing_items: list[str] = []
    if normalized_source is None:
        missing_items.append("source_id")
    if not unique_ids:
        missing_items.append("evidence_ids")

    if missing_items:
        return ProvenanceOutcome(
            state="MISSING_EVIDENCE",
            source_id=normalized_source,
            evidence_ids=unique_ids,
            evidence_timestamp=normalized_ts,
            missing_items=missing_items,
        )

    return ProvenanceOutcome(
        state="OK",
        source_id=normalized_source,
        evidence_ids=unique_ids,
        evidence_timestamp=normalized_ts,
    )


def evaluate_assurance(
    p1_read: P1ReadOutcome,
    prov: ProvenanceOutcome,
    assurance_id: str,
    evaluated_at: str,
) -> dict[str, Any]:
    """Enforce fail-safe assurance rules (missing evidence -> UNKNOWN, never PASS)."""
    p1 = p1_read.p1_result or {}
    p1_record_id = p1.get("record_id") if p1_read.state == "OK" else None
    sensor_id = p1.get("sensor_id") if p1_read.state == "OK" else None
    p1_status = p1.get("status") if p1_read.state == "OK" else None

    source_id = prov.source_id if prov.state != "FAIL" else None
    evidence_ids = list(prov.evidence_ids) if prov.state != "FAIL" else []
    evidence_timestamp = prov.evidence_timestamp if prov.state != "FAIL" else None

    if p1_read.state == "FAIL":
        status = "FAIL"
        reason_code = "MALFORMED_P1_RESULT"
        reason = p1_read.reason or "Malformed P1 result."
    elif prov.state == "FAIL":
        status = "FAIL"
        reason_code = "MALFORMED_PROVENANCE"
        reason = prov.reason or "Malformed provenance metadata."
    elif p1_status == "FAIL":
        status = "FAIL"
        reason_code = "UPSTREAM_P1_FAIL"
        reason = (
            f"Upstream P1 result {p1_record_id} has status FAIL "
            f"({p1.get('reason_code')})."
        )
    elif prov.state == "MISSING_EVIDENCE":
        status = "UNKNOWN"
        reason_code = "MISSING_EVIDENCE"
        missing_str = ", ".join(prov.missing_items) if prov.missing_items else "evidence"
        reason = (
            f"Missing {missing_str}; cannot assign PASS without supporting evidence."
        )
    elif p1_status == "UNKNOWN":
        status = "UNKNOWN"
        reason_code = "UPSTREAM_P1_UNKNOWN"
        reason = (
            f"Upstream P1 result {p1_record_id} has status UNKNOWN "
            f"({p1.get('reason_code')})."
        )
    else:
        status = "PASS"
        reason_code = "ASSURANCE_LINKED_PASS"
        reason = (
            f"P1 result {p1_record_id} (PASS) linked to source_id {source_id} "
            f"with evidence_ids {evidence_ids}."
        )

    record: dict[str, Any] = {
        "contract_version": CONTRACT_VERSION,
        "assurance_id": assurance_id,
        "p1_record_id": p1_record_id,
        "sensor_id": sensor_id,
        "p1_status": p1_status,
        "source_id": source_id,
        "evidence_ids": evidence_ids,
        "evidence_timestamp": evidence_timestamp,
        "status": status,
        "reason_code": reason_code,
        "reason": reason,
        "evaluated_at": evaluated_at,
    }
    _validate_output_contract(record)
    return record


def assess_assurance(
    raw_payload: str,
    assurance_id: str,
    evaluated_at: str,
) -> dict[str, Any]:
    """End-to-end P2 entry point: read P1 result, link provenance, evaluate assurance."""
    p1_read = read_p1_result(raw_payload)
    if p1_read.state == "OK":
        assert p1_read.p1_result is not None
        prov = link_provenance(p1_read.p1_result, p1_read.provenance)
    else:
        prov = ProvenanceOutcome(state="SKIPPED")
    return evaluate_assurance(p1_read, prov, assurance_id, evaluated_at)
