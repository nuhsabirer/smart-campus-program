"""P3 Status Reporter implementation (Python standard library only)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import math
from typing import Any

CONTRACT_VERSION = "1.0.0"
POLICY_VERSION = "P3-POLICY-1.0"

VALID_STAGE_STATUSES = frozenset({"PASS", "FAIL", "UNKNOWN"})
VALID_RAG_STATUSES = frozenset({"GREEN", "AMBER", "RED", "UNKNOWN"})
VALID_FLAG_TYPES = frozenset(
    {
        "MALFORMED_RECORD",
        "MISSING_EVIDENCE",
        "INCONSISTENT_EVIDENCE",
        "STALE_EVIDENCE",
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
REQUIRED_P2_KEYS = (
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
REQUIRED_OUTPUT_KEYS = (
    "contract_version",
    "report_id",
    "policy_version",
    "generated_at",
    "overall_rag_status",
    "summary_counts",
    "flags",
    "policy_reason",
)


@dataclass(frozen=True)
class EvidenceFlag:
    """Flag emitted by P3-C1/P3-C2 when evidence or input integrity degrades."""

    flag_type: str
    record_id: str | None
    detail: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize flag to contract dict."""
        return {
            "flag_type": self.flag_type,
            "record_id": self.record_id,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class IngestionOutcome:
    """Outcome of P3-C1 P1/P2 record ingestion and schema validation."""

    malformed: bool
    p1_records: list[dict[str, Any]] = field(default_factory=list)
    p2_records: list[dict[str, Any]] = field(default_factory=list)
    evaluation_time: datetime | None = None
    evaluation_time_raw: str | None = None
    max_evidence_age_seconds: int | None = None
    flags: list[EvidenceFlag] = field(default_factory=list)


def _reject_non_finite(token: str) -> Any:
    """Reject non-standard JSON numeric constants such as NaN or Infinity."""
    raise ValueError(f"Non-finite JSON constant not allowed: {token}")


def _parse_iso8601(value: Any) -> datetime | None:
    """Parse ISO-8601 date-time string; return None on invalid input."""
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = f"{value.strip()[:-1]}+00:00" if value.strip().endswith("Z") else value.strip()
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def _is_non_empty_str(value: Any) -> bool:
    """Return True if value is a non-empty, non-whitespace string."""
    return isinstance(value, str) and bool(value.strip())


def _validate_p1_record(item: Any) -> str | None:
    """Validate a single P1 record against p1_validation_result v1.0.0."""
    if not isinstance(item, dict):
        return "P1 record must be a JSON object."
    for key in REQUIRED_P1_KEYS:
        if key not in item:
            return f"P1 record missing key '{key}'."
    if item["contract_version"] != CONTRACT_VERSION:
        return f"Unsupported P1 contract_version '{item['contract_version']}'."
    if not _is_non_empty_str(item["record_id"]):
        return "P1 record_id must be a non-empty string."
    if item["sensor_id"] is not None and not isinstance(item["sensor_id"], str):
        return "P1 sensor_id must be a string or null."
    temp = item["temperature"]
    if temp is not None and (
        isinstance(temp, bool)
        or not isinstance(temp, (int, float))
        or not math.isfinite(temp)
    ):
        return "P1 temperature must be a finite number or null."
    if item["unit"] is not None and not isinstance(item["unit"], str):
        return "P1 unit must be a string or null."
    if item["status"] not in VALID_STAGE_STATUSES:
        return f"Invalid P1 status '{item['status']}'."
    if not _is_non_empty_str(item["reason_code"]) or not _is_non_empty_str(item["reason"]):
        return "P1 reason_code and reason must be non-empty strings."
    if _parse_iso8601(item["evaluated_at"]) is None:
        return "P1 evaluated_at must be a valid ISO-8601 timestamp."
    return None


def _validate_p2_record(item: Any) -> str | None:
    """Validate a single P2 record against p2_assurance_record v1.0.0."""
    if not isinstance(item, dict):
        return "P2 record must be a JSON object."
    for key in REQUIRED_P2_KEYS:
        if key not in item:
            return f"P2 record missing key '{key}'."
    if item["contract_version"] != CONTRACT_VERSION:
        return f"Unsupported P2 contract_version '{item['contract_version']}'."
    if not _is_non_empty_str(item["assurance_id"]):
        return "P2 assurance_id must be a non-empty string."
    if item["p1_record_id"] is not None and not isinstance(item["p1_record_id"], str):
        return "P2 p1_record_id must be a string or null."
    if item["sensor_id"] is not None and not isinstance(item["sensor_id"], str):
        return "P2 sensor_id must be a string or null."
    if item["p1_status"] is not None and item["p1_status"] not in VALID_STAGE_STATUSES:
        return f"Invalid P2 p1_status '{item['p1_status']}'."
    if item["source_id"] is not None and not isinstance(item["source_id"], str):
        return "P2 source_id must be a string or null."
    ev_ids = item["evidence_ids"]
    if not isinstance(ev_ids, list) or any(not isinstance(e, str) for e in ev_ids):
        return "P2 evidence_ids must be a list of strings."
    if item["evidence_timestamp"] is not None and _parse_iso8601(item["evidence_timestamp"]) is None:
        return "P2 evidence_timestamp must be null or a valid ISO-8601 timestamp."
    if item["status"] not in VALID_STAGE_STATUSES:
        return f"Invalid P2 status '{item['status']}'."
    if not _is_non_empty_str(item["reason_code"]) or not _is_non_empty_str(item["reason"]):
        return "P2 reason_code and reason must be non-empty strings."
    if _parse_iso8601(item["evaluated_at"]) is None:
        return "P2 evaluated_at must be a valid ISO-8601 timestamp."
    return None


def _validate_output_contract(report: dict[str, Any]) -> None:
    """Verify outgoing report conforms to p3_status_report v1.0.0."""
    for key in REQUIRED_OUTPUT_KEYS:
        if key not in report:
            raise ValueError(f"Missing output contract key: {key}")
    if report["contract_version"] != CONTRACT_VERSION:
        raise ValueError("Invalid contract_version in output")
    if not _is_non_empty_str(report["report_id"]):
        raise ValueError("report_id must be a non-empty string")
    if report["policy_version"] != POLICY_VERSION:
        raise ValueError("Invalid policy_version in output")
    if _parse_iso8601(report["generated_at"]) is None:
        raise ValueError("generated_at must be a valid ISO-8601 timestamp")
    if report["overall_rag_status"] not in VALID_RAG_STATUSES:
        raise ValueError(f"Invalid overall_rag_status: {report['overall_rag_status']}")
    if not _is_non_empty_str(report["policy_reason"]):
        raise ValueError("policy_reason must be a non-empty string")


def ingest_p1_p2_records(raw_payload: str) -> IngestionOutcome:
    """Parse p3_report_input JSON and validate P1 and P2 records against v1.0.0 contracts."""
    if not isinstance(raw_payload, str):
        return IngestionOutcome(
            malformed=True,
            flags=[EvidenceFlag("MALFORMED_RECORD", None, "Raw payload must be a JSON string.")],
        )

    try:
        decoded = json.loads(raw_payload, parse_constant=_reject_non_finite)
    except (ValueError, TypeError):
        return IngestionOutcome(
            malformed=True,
            flags=[EvidenceFlag("MALFORMED_RECORD", None, "Invalid JSON syntax.")],
        )

    if not isinstance(decoded, dict):
        return IngestionOutcome(
            malformed=True,
            flags=[EvidenceFlag("MALFORMED_RECORD", None, "Payload root must be a JSON object.")],
        )

    flags: list[EvidenceFlag] = []
    malformed = False

    if decoded.get("contract_version") != CONTRACT_VERSION:
        malformed = True
        flags.append(
            EvidenceFlag(
                "MALFORMED_RECORD",
                None,
                f"Invalid or missing input contract_version '{decoded.get('contract_version')}'.",
            )
        )

    eval_time_raw = decoded.get("evaluation_time")
    eval_time = _parse_iso8601(eval_time_raw)
    if eval_time is None:
        malformed = True
        flags.append(
            EvidenceFlag(
                "MALFORMED_RECORD",
                None,
                "Missing or invalid ISO-8601 'evaluation_time'.",
            )
        )

    max_age = decoded.get("max_evidence_age_seconds")
    if isinstance(max_age, bool) or not isinstance(max_age, int) or max_age < 1:
        malformed = True
        flags.append(
            EvidenceFlag(
                "MALFORMED_RECORD",
                None,
                "'max_evidence_age_seconds' must be a positive integer.",
            )
        )
        max_age = None

    raw_p1 = decoded.get("p1_records")
    raw_p2 = decoded.get("p2_records")
    valid_p1: list[dict[str, Any]] = []
    valid_p2: list[dict[str, Any]] = []
    seen_p1_ids: set[str] = set()

    if not isinstance(raw_p1, list):
        malformed = True
        flags.append(EvidenceFlag("MALFORMED_RECORD", None, "'p1_records' must be a list."))
    else:
        for item in raw_p1:
            err = _validate_p1_record(item)
            if err is not None:
                malformed = True
                rec_id = item.get("record_id") if isinstance(item, dict) else None
                flags.append(
                    EvidenceFlag(
                        "MALFORMED_RECORD",
                        rec_id if isinstance(rec_id, str) else None,
                        err,
                    )
                )
            else:
                rec_id = item["record_id"]
                if rec_id in seen_p1_ids:
                    flags.append(
                        EvidenceFlag(
                            "INCONSISTENT_EVIDENCE",
                            rec_id,
                            f"Duplicate P1 record_id '{rec_id}'.",
                        )
                    )
                seen_p1_ids.add(rec_id)
                valid_p1.append(item)

    if not isinstance(raw_p2, list):
        malformed = True
        flags.append(EvidenceFlag("MALFORMED_RECORD", None, "'p2_records' must be a list."))
    else:
        for item in raw_p2:
            err = _validate_p2_record(item)
            if err is not None:
                malformed = True
                asr_id = item.get("assurance_id") if isinstance(item, dict) else None
                flags.append(
                    EvidenceFlag(
                        "MALFORMED_RECORD",
                        asr_id if isinstance(asr_id, str) else None,
                        err,
                    )
                )
            else:
                valid_p2.append(item)

    return IngestionOutcome(
        malformed=malformed,
        p1_records=valid_p1,
        p2_records=valid_p2,
        evaluation_time=eval_time,
        evaluation_time_raw=eval_time_raw.strip() if isinstance(eval_time_raw, str) and eval_time is not None else None,
        max_evidence_age_seconds=max_age,
        flags=flags,
    )


def analyze_evidence_flags(
    p1_records: list[dict[str, Any]],
    p2_records: list[dict[str, Any]],
    evaluation_time: datetime,
    max_age_seconds: int,
) -> list[EvidenceFlag]:
    """Cross-check P1 and P2 records and flag missing, inconsistent, or stale evidence."""
    flags: list[EvidenceFlag] = []
    p1_by_id: dict[str, dict[str, Any]] = {}
    for p1 in p1_records:
        p1_by_id.setdefault(p1["record_id"], p1)

    p2_by_p1_id: dict[str, list[dict[str, Any]]] = {}
    for p2 in p2_records:
        p1_ref = p2.get("p1_record_id")
        if p1_ref is not None:
            p2_by_p1_id.setdefault(p1_ref, []).append(p2)

    for p1_id in p1_by_id:
        linked = p2_by_p1_id.get(p1_id, [])
        if not linked:
            flags.append(
                EvidenceFlag(
                    "MISSING_EVIDENCE",
                    p1_id,
                    "No P2 assurance record found for P1 record.",
                )
            )
        elif len(linked) > 1:
            flags.append(
                EvidenceFlag(
                    "INCONSISTENT_EVIDENCE",
                    p1_id,
                    "Multiple P2 records reference the same P1 record_id.",
                )
            )

    for p2 in p2_records:
        p2_id = p2["assurance_id"]
        p1_ref = p2.get("p1_record_id")
        if p1_ref is None or p1_ref not in p1_by_id:
            flags.append(
                EvidenceFlag(
                    "INCONSISTENT_EVIDENCE",
                    p2_id,
                    "Orphan P2 record with no matching P1 record.",
                )
            )
        else:
            p1 = p1_by_id[p1_ref]
            if p2.get("sensor_id") != p1.get("sensor_id") or p2.get("p1_status") != p1.get("status"):
                flags.append(
                    EvidenceFlag(
                        "INCONSISTENT_EVIDENCE",
                        p2_id,
                        "P2 record disagrees with linked P1 sensor_id or status.",
                    )
                )
            if p2.get("status") == "PASS" and p1.get("status") != "PASS":
                flags.append(
                    EvidenceFlag(
                        "INCONSISTENT_EVIDENCE",
                        p2_id,
                        "P2 status is PASS while linked P1 status is not PASS.",
                    )
                )

        source_id = p2.get("source_id")
        evidence_ids = p2.get("evidence_ids", [])
        ev_ts_raw = p2.get("evidence_timestamp")
        missing_source = source_id is None or not source_id.strip()
        missing_ev_ids = len(evidence_ids) == 0
        missing_pass_ts = p2.get("status") == "PASS" and ev_ts_raw is None
        if missing_source or missing_ev_ids or missing_pass_ts:
            flags.append(
                EvidenceFlag(
                    "MISSING_EVIDENCE",
                    p2_id,
                    f"P2 record {p2_id} has missing source_id, evidence_ids, or evidence_timestamp.",
                )
            )

        if ev_ts_raw is not None:
            ev_ts = _parse_iso8601(ev_ts_raw)
            if ev_ts is None or (ev_ts.tzinfo is None) != (evaluation_time.tzinfo is None):
                flags.append(
                    EvidenceFlag(
                        "INCONSISTENT_EVIDENCE",
                        p2_id,
                        "Evidence timestamp format or timezone offset is incompatible with evaluation_time.",
                    )
                )
            else:
                age_seconds = (evaluation_time - ev_ts).total_seconds()
                if age_seconds < 0:
                    flags.append(
                        EvidenceFlag(
                            "INCONSISTENT_EVIDENCE",
                            p2_id,
                            "Evidence timestamp is in the future relative to evaluation_time.",
                        )
                    )
                elif age_seconds > max_age_seconds:
                    flags.append(
                        EvidenceFlag(
                            "STALE_EVIDENCE",
                            p2_id,
                            (
                                f"Evidence age {int(age_seconds)}s exceeds "
                                f"max_evidence_age_seconds {max_age_seconds}s."
                            ),
                        )
                    )

    return sorted(flags, key=lambda f: (f.flag_type, f.record_id or "", f.detail))


def evaluate_status_policy(
    ingestion: IngestionOutcome,
    flags: list[EvidenceFlag],
    report_id: str,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Compute GREEN/AMBER/RED/UNKNOWN under P3-POLICY-1.0 and emit p3_status_report v1.0.0."""
    all_flags = sorted(
        list(ingestion.flags) + list(flags),
        key=lambda f: (f.flag_type, f.record_id or "", f.detail),
    )

    p1_records = ingestion.p1_records
    p2_records = ingestion.p2_records

    p1_pass = sum(1 for r in p1_records if r["status"] == "PASS")
    p1_fail = sum(1 for r in p1_records if r["status"] == "FAIL")
    p1_unknown = sum(1 for r in p1_records if r["status"] == "UNKNOWN")

    p2_pass = sum(1 for r in p2_records if r["status"] == "PASS")
    p2_fail = sum(1 for r in p2_records if r["status"] == "FAIL")
    p2_unknown = sum(1 for r in p2_records if r["status"] == "UNKNOWN")

    missing_flags = sum(1 for f in all_flags if f.flag_type == "MISSING_EVIDENCE")
    inconsistent_flags = sum(1 for f in all_flags if f.flag_type == "INCONSISTENT_EVIDENCE")
    stale_flags = sum(1 for f in all_flags if f.flag_type == "STALE_EVIDENCE")
    malformed_flags = sum(1 for f in all_flags if f.flag_type == "MALFORMED_RECORD")

    if (
        ingestion.malformed
        or malformed_flags > 0
        or p1_fail > 0
        or p2_fail > 0
        or inconsistent_flags > 0
    ):
        overall_rag = "RED"
        policy_reason = (
            "Malformed record, upstream P1/P2 FAIL status, or inconsistent evidence "
            "detected; P3-POLICY-1.0 requires RED."
        )
    elif (
        len(p1_records) == 0
        or len(p2_records) == 0
        or p1_unknown > 0
        or p2_unknown > 0
        or missing_flags > 0
    ):
        overall_rag = "UNKNOWN"
        policy_reason = (
            "Empty records, upstream UNKNOWN status, or missing evidence detected; "
            "P3-POLICY-1.0 requires UNKNOWN."
        )
    elif stale_flags > 0:
        overall_rag = "AMBER"
        policy_reason = (
            "All P1 and P2 records are PASS and consistent, but stale evidence "
            "triggers AMBER under P3-POLICY-1.0."
        )
    else:
        overall_rag = "GREEN"
        policy_reason = (
            "All P1 and P2 records are PASS with complete, consistent, and fresh evidence."
        )

    effective_generated_at = (
        generated_at
        if generated_at is not None
        else (
            ingestion.evaluation_time_raw
            or datetime.now(timezone.utc).isoformat()
        )
    )

    report: dict[str, Any] = {
        "contract_version": CONTRACT_VERSION,
        "report_id": report_id,
        "policy_version": POLICY_VERSION,
        "generated_at": effective_generated_at,
        "overall_rag_status": overall_rag,
        "summary_counts": {
            "p1_total": len(p1_records),
            "p1_pass": p1_pass,
            "p1_fail": p1_fail,
            "p1_unknown": p1_unknown,
            "p2_total": len(p2_records),
            "p2_pass": p2_pass,
            "p2_fail": p2_fail,
            "p2_unknown": p2_unknown,
            "missing_flags": missing_flags,
            "inconsistent_flags": inconsistent_flags,
            "stale_flags": stale_flags,
        },
        "flags": [f.to_dict() for f in all_flags],
        "policy_reason": policy_reason,
    }
    _validate_output_contract(report)
    return report


def generate_status_report(
    raw_payload: str,
    report_id: str,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """End-to-end P3 entry point: ingest, cross-check evidence, and apply P3-POLICY-1.0."""
    ingestion = ingest_p1_p2_records(raw_payload)
    flags: list[EvidenceFlag] = []
    if (
        not ingestion.malformed
        and ingestion.evaluation_time is not None
        and ingestion.max_evidence_age_seconds is not None
    ):
        flags = analyze_evidence_flags(
            ingestion.p1_records,
            ingestion.p2_records,
            ingestion.evaluation_time,
            ingestion.max_evidence_age_seconds,
        )
    return evaluate_status_policy(ingestion, flags, report_id, generated_at)
