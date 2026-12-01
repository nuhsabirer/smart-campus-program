"""Unit tests for P1 Sensor Validator (P1-TST-001, P1-TST-002, P1-TST-003)."""

from __future__ import annotations

import json
import unittest

from projects.P1.src.validator import (
    CONTRACT_VERSION,
    build_p1_result,
    parse_sensor_payload,
    validate_sensor_reading,
    validate_temperature_bounds,
)

EVAL_TIME = "2026-12-01T13:00:00+03:00"


class TestP1SensorValidator(unittest.TestCase):
    """Covers P1-REQ-001 (P1-TST-001), P1-REQ-002 (P1-TST-002), P1-REQ-003 (P1-TST-003)."""

    # --- P1-TST-001: P1-REQ-001 JSON ingestion & schema parsing ---

    def test_p1_tst_001_positive_valid_json(self) -> None:
        payload = json.dumps({"sensor_id": " TEMP-A-101 ", "temperature": 22.5, "unit": "C"})
        outcome = parse_sensor_payload(payload)
        self.assertEqual(outcome.state, "OK")
        self.assertEqual(outcome.sensor_id, "TEMP-A-101")
        self.assertEqual(outcome.temperature, 22.5)
        self.assertEqual(outcome.unit, "C")

    def test_p1_tst_001_negative_malformed_inputs(self) -> None:
        malformed_cases = [
            "{bad json",
            "[]",
            '"just a string"',
            json.dumps({"sensor_id": 123, "temperature": 22.5, "unit": "C"}),
            json.dumps({"sensor_id": "TEMP-A-101", "temperature": "22.5", "unit": "C"}),
            json.dumps({"sensor_id": "TEMP-A-101", "temperature": True, "unit": "C"}),
            json.dumps({"sensor_id": "TEMP-A-101", "temperature": 22.5, "unit": 99}),
            '{"sensor_id": "TEMP-A-101", "temperature": NaN, "unit": "C"}',
            '{"sensor_id": "TEMP-A-101", "temperature": Infinity, "unit": "C"}',
        ]
        for payload in malformed_cases:
            with self.subTest(payload=payload):
                outcome = parse_sensor_payload(payload)
                self.assertEqual(outcome.state, "FAIL")
                self.assertEqual(outcome.reason_code, "MALFORMED_INPUT")

    def test_p1_tst_001_unknown_missing_or_blank_fields(self) -> None:
        unknown_cases = [
            json.dumps({"sensor_id": "TEMP-A-101", "unit": "C"}),
            json.dumps({"sensor_id": "TEMP-A-101", "temperature": None, "unit": "C"}),
            json.dumps({"sensor_id": "   ", "temperature": 20.0, "unit": "C"}),
            json.dumps({"sensor_id": "TEMP-A-101", "temperature": 20.0, "unit": ""}),
        ]
        for payload in unknown_cases:
            with self.subTest(payload=payload):
                outcome = parse_sensor_payload(payload)
                self.assertEqual(outcome.state, "UNKNOWN")
                self.assertEqual(outcome.reason_code, "MISSING_FIELD")

    # --- P1-TST-002: P1-REQ-002 temperature range & unit bounds ---

    def test_p1_tst_002_inclusive_boundaries_pass(self) -> None:
        for temp in (-20, -20.0, 0.0, 22.5, 60, 60.0):
            with self.subTest(temperature=temp):
                outcome = validate_temperature_bounds("TEMP-A-101", float(temp), "C")
                self.assertEqual(outcome.state, "PASS")
                self.assertEqual(outcome.reason_code, "VALID_IN_RANGE")

    def test_p1_tst_002_out_of_range_boundaries_fail(self) -> None:
        for temp in (-20.1, 60.1, -100.0, 150.0):
            with self.subTest(temperature=temp):
                outcome = validate_temperature_bounds("TEMP-A-101", temp, "C")
                self.assertEqual(outcome.state, "FAIL")
                self.assertEqual(outcome.reason_code, "OUT_OF_RANGE")

    def test_p1_tst_002_unsupported_unit_fails(self) -> None:
        for unit in ("F", "K", "degC"):
            with self.subTest(unit=unit):
                outcome = validate_temperature_bounds("TEMP-A-101", 22.5, unit)
                self.assertEqual(outcome.state, "FAIL")
                self.assertEqual(outcome.reason_code, "UNSUPPORTED_UNIT")

    # --- P1-TST-003: P1-REQ-003 end-to-end contract output & precedence ---

    def test_p1_tst_003_end_to_end_pass_fail_unknown(self) -> None:
        pass_res = validate_sensor_reading(
            json.dumps({"sensor_id": "TEMP-A-101", "temperature": -20, "unit": "C"}),
            "p1-rec-001",
            EVAL_TIME,
        )
        self.assertEqual(pass_res["contract_version"], CONTRACT_VERSION)
        self.assertEqual(pass_res["status"], "PASS")
        self.assertEqual(pass_res["reason_code"], "VALID_IN_RANGE")
        self.assertEqual(pass_res["temperature"], -20.0)

        fail_res = validate_sensor_reading(
            json.dumps({"sensor_id": "TEMP-A-101", "temperature": 60.1, "unit": "C"}),
            "p1-rec-002",
            EVAL_TIME,
        )
        self.assertEqual(fail_res["status"], "FAIL")
        self.assertEqual(fail_res["reason_code"], "OUT_OF_RANGE")

        unknown_res = validate_sensor_reading(
            json.dumps({"sensor_id": "TEMP-A-101", "temperature": None, "unit": "C"}),
            "p1-rec-003",
            EVAL_TIME,
        )
        self.assertEqual(unknown_res["status"], "UNKNOWN")
        self.assertEqual(unknown_res["reason_code"], "MISSING_FIELD")
        self.assertEqual(unknown_res["sensor_id"], "TEMP-A-101")
        self.assertIsNone(unknown_res["temperature"])
        self.assertEqual(unknown_res["unit"], "C")

    def test_p1_tst_003_fail_takes_precedence_over_unknown(self) -> None:
        # Malformed temperature type alongside missing unit must produce FAIL, not UNKNOWN.
        res = validate_sensor_reading(
            json.dumps({"sensor_id": "TEMP-A-101", "temperature": "bad"}),
            "p1-rec-004",
            EVAL_TIME,
        )
        self.assertEqual(res["status"], "FAIL")
        self.assertEqual(res["reason_code"], "MALFORMED_INPUT")

    def test_p1_tst_003_build_p1_result_output_schema_keys(self) -> None:
        res = build_p1_result(
            parse_sensor_payload(json.dumps({"sensor_id": "TEMP-A-101", "temperature": 60, "unit": "C"})),
            validate_temperature_bounds("TEMP-A-101", 60.0, "C"),
            "p1-rec-005",
            EVAL_TIME,
        )
        self.assertEqual(
            set(res.keys()),
            {
                "contract_version",
                "record_id",
                "sensor_id",
                "temperature",
                "unit",
                "status",
                "reason_code",
                "reason",
                "evaluated_at",
            },
        )
        self.assertEqual(res["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
