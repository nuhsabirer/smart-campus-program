"""P1 Sensor Validator implementation (Python standard library only)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import math
from typing import Any

CONTRACT_VERSION = "1.0.0"
ALLOWED_UNIT = "C"
MIN_TEMP_C = -20.0
MAX_TEMP_C = 60.0

VALID_STATUSES = frozenset({"PASS", "FAIL", "UNKNOWN"})
VALID_REASON_CODES = frozenset(
    {
        "VALID_IN_RANGE",
        "MALFORMED_INPUT",
        "UNSUPPORTED_UNIT",
        "OUT_OF_RANGE",
        "MISSING_FIELD",
    }
)
REQUIRED_OUTPUT_KEYS = (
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


@dataclass(frozen=True)
class ParseOutcome:
    """Outcome of P1-C1 JSON ingestion and schema parsing."""

    state: str
    reason_code: str | None = None
    reason: str | None = None
    sensor_id: str | None = None
    temperature: float | None = None
    unit: str | None = None


@dataclass(frozen=True)
class RangeOutcome:
    """Outcome of P1-C2 unit and inclusive temperature range validation."""

    state: str
    reason_code: str
    reason: str


def _reject_non_finite(token: str) -> Any:
    """Reject non-standard JSON numeric constants such as NaN or Infinity."""
    raise ValueError(f"Non-finite JSON constant not allowed: {token}")


def _is_valid_iso8601(value: str) -> bool:
    """Verify value is a non-empty ISO-8601 date-time string."""
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = f"{value[:-1]}+00:00" if value.endswith("Z") else value
    try:
        datetime.fromisoformat(normalized)
    except ValueError:
        return False
    return True


def _validate_output_contract(record: dict[str, Any]) -> None:
    """Verify outgoing dict conforms to p1_validation_result v1.0.0."""
    for key in REQUIRED_OUTPUT_KEYS:
        if key not in record:
            raise ValueError(f"Missing output contract key: {key}")
    if record["contract_version"] != CONTRACT_VERSION:
        raise ValueError("Invalid contract_version in output")
    if not isinstance(record["record_id"], str) or not record["record_id"].strip():
        raise ValueError("record_id must be a non-empty string")
    if record["status"] not in VALID_STATUSES:
        raise ValueError(f"Invalid status: {record['status']}")
    if record["reason_code"] not in VALID_REASON_CODES:
        raise ValueError(f"Invalid reason_code: {record['reason_code']}")
    if not isinstance(record["reason"], str) or not record["reason"].strip():
        raise ValueError("reason must be a non-empty string")
    if not _is_valid_iso8601(record["evaluated_at"]):
        raise ValueError("evaluated_at must be a valid ISO-8601 timestamp")


def parse_sensor_payload(raw_payload: str) -> ParseOutcome:
    """Decode raw JSON string and classify structural validity and missing fields."""
    if not isinstance(raw_payload, str):
        return ParseOutcome(
            state="FAIL",
            reason_code="MALFORMED_INPUT",
            reason="Raw payload must be a JSON string.",
        )

    try:
        decoded = json.loads(raw_payload, parse_constant=_reject_non_finite)
    except (ValueError, TypeError):
        return ParseOutcome(
            state="FAIL",
            reason_code="MALFORMED_INPUT",
            reason="Invalid JSON syntax.",
        )

    if not isinstance(decoded, dict):
        return ParseOutcome(
            state="FAIL",
            reason_code="MALFORMED_INPUT",
            reason="Payload root must be a JSON object.",
        )

    raw_sensor_id = decoded.get("sensor_id")
    raw_temperature = decoded.get("temperature")
    raw_unit = decoded.get("unit")

    # Enforce FAIL > UNKNOWN precedence by validating present field types first.
    if raw_sensor_id is not None and not isinstance(raw_sensor_id, str):
        return ParseOutcome(
            state="FAIL",
            reason_code="MALFORMED_INPUT",
            reason="Field 'sensor_id' must be a string.",
        )
    if raw_temperature is not None and (
        isinstance(raw_temperature, bool)
        or not isinstance(raw_temperature, (int, float))
        or not math.isfinite(raw_temperature)
    ):
        return ParseOutcome(
            state="FAIL",
            reason_code="MALFORMED_INPUT",
            reason="Field 'temperature' must be a finite number.",
        )
    if raw_unit is not None and not isinstance(raw_unit, str):
        return ParseOutcome(
            state="FAIL",
            reason_code="MALFORMED_INPUT",
            reason="Field 'unit' must be a string.",
        )

    trimmed_id = raw_sensor_id.strip() if isinstance(raw_sensor_id, str) else None
    normalized_id = trimmed_id if trimmed_id else None
    normalized_temp = float(raw_temperature) if raw_temperature is not None else None
    trimmed_unit = raw_unit.strip() if isinstance(raw_unit, str) else None
    normalized_unit = trimmed_unit if trimmed_unit else None

    missing_fields: list[str] = []
    if normalized_id is None:
        missing_fields.append("sensor_id")
    if normalized_temp is None:
        missing_fields.append("temperature")
    if normalized_unit is None:
        missing_fields.append("unit")

    if missing_fields:
        return ParseOutcome(
            state="UNKNOWN",
            reason_code="MISSING_FIELD",
            reason=f"Missing required field(s): {', '.join(missing_fields)}.",
            sensor_id=normalized_id,
            temperature=normalized_temp,
            unit=normalized_unit,
        )

    return ParseOutcome(
        state="OK",
        sensor_id=normalized_id,
        temperature=normalized_temp,
        unit=normalized_unit,
    )


def validate_temperature_bounds(
    sensor_id: str,
    temperature: float,
    unit: str,
) -> RangeOutcome:
    """Verify unit is Celsius ('C') and temperature is within [-20.0, 60.0] inclusive."""
    del sensor_id  # Preserved to match LLD function signature.
    if unit != ALLOWED_UNIT:
        return RangeOutcome(
            state="FAIL",
            reason_code="UNSUPPORTED_UNIT",
            reason=f"Unsupported unit '{unit}'; expected 'C'.",
        )
    if temperature < MIN_TEMP_C or temperature > MAX_TEMP_C:
        return RangeOutcome(
            state="FAIL",
            reason_code="OUT_OF_RANGE",
            reason=(
                f"Temperature {temperature} C is outside inclusive range "
                "[-20, 60] C."
            ),
        )
    return RangeOutcome(
        state="PASS",
        reason_code="VALID_IN_RANGE",
        reason=(
            f"Temperature {temperature} C is within inclusive range "
            "[-20, 60] C."
        ),
    )


def build_p1_result(
    parse_outcome: ParseOutcome,
    range_outcome: RangeOutcome | None,
    record_id: str,
    evaluated_at: str,
) -> dict[str, Any]:
    """Assemble and contract-check the versioned p1_validation_result (1.0.0) dict."""
    if parse_outcome.state != "OK":
        status = parse_outcome.state
        reason_code = parse_outcome.reason_code
        reason = parse_outcome.reason
    else:
        if range_outcome is None:
            raise ValueError("range_outcome is required when parse_outcome.state == 'OK'")
        status = range_outcome.state
        reason_code = range_outcome.reason_code
        reason = range_outcome.reason

    result: dict[str, Any] = {
        "contract_version": CONTRACT_VERSION,
        "record_id": record_id,
        "sensor_id": parse_outcome.sensor_id,
        "temperature": parse_outcome.temperature,
        "unit": parse_outcome.unit,
        "status": status,
        "reason_code": reason_code,
        "reason": reason,
        "evaluated_at": evaluated_at,
    }
    _validate_output_contract(result)
    return result


def validate_sensor_reading(
    raw_payload: str,
    record_id: str,
    evaluated_at: str,
) -> dict[str, Any]:
    """End-to-end P1 entry point: parse, validate bounds if OK, and emit result."""
    parse_outcome = parse_sensor_payload(raw_payload)
    range_outcome: RangeOutcome | None = None
    if parse_outcome.state == "OK":
        assert parse_outcome.sensor_id is not None
        assert parse_outcome.temperature is not None
        assert parse_outcome.unit is not None
        range_outcome = validate_temperature_bounds(
            parse_outcome.sensor_id,
            parse_outcome.temperature,
            parse_outcome.unit,
        )
    return build_p1_result(parse_outcome, range_outcome, record_id, evaluated_at)
