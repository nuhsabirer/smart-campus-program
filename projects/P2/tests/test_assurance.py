"""Unit tests for P2 Assurance Engine (P2-TST-001, P2-TST-002, P2-TST-003)."""

from __future__ import annotations

import json
import unittest

from projects.P2.src.assurance import (
    CONTRACT_VERSION,
    assess_assurance,
    evaluate_assurance,
    link_provenance,
    read_p1_result,
)

P1_TIME = "2026-12-01T13:00:00+03:00"
P2_TIME = "2026-12-01T13:01:00+03:00"


def _make_p1_result(
    *,
    record_id: str = "p1-rec-001",
    sensor_id: str | None = "TEMP-A-101",
    temperature: float | None = 22.5,
    unit: str | None = "C",
    status: str = "PASS",
    reason_code: str = "VALID_IN_RANGE",
    reason: str = "Temperature 22.5 C is within inclusive range [-20, 60] C.",
) -> dict[str, object]:
    return {
        "contract_version": "1.0.0",
        "record_id": record_id,
        "sensor_id": sensor_id,
        "temperature": temperature,
        "unit": unit,
        "status": status,
        "reason_code": reason_code,
        "reason": reason,
        "evaluated_at": P1_TIME,
    }


class TestP2AssuranceEngine(unittest.TestCase):
    """Covers P2-REQ-001 (P2-TST-001), P2-REQ-002 (P2-TST-002), P2-REQ-003 (P2-TST-003)."""

    # --- P2-TST-001: P2-REQ-001 read & validate P1 result ---

    def test_p2_tst_001_positive_reads_valid_p1_result(self) -> None:
        payload = json.dumps(
            {
                "p1_result": _make_p1_result(temperature=-20.0),
                "provenance": {
                    "source_id": "campus-bldg-a-gw-01",
                    "evidence_ids": ["EV-101"],
                    "evidence_timestamp": P1_TIME,
                },
            }
        )
        outcome = read_p1_result(payload)
        self.assertEqual(outcome.state, "OK")
        assert outcome.p1_result is not None
        self.assertEqual(outcome.p1_result["record_id"], "p1-rec-001")

    def test_p2_tst_001_negative_malformed_p1_results(self) -> None:
        bad_version = _make_p1_result()
        bad_version["contract_version"] = "2.0.0"
        bad_status = _make_p1_result()
        bad_status["status"] = "OK"

        malformed_payloads = [
            "{bad json",
            "[]",
            json.dumps({"provenance": {"source_id": "gw", "evidence_ids": ["EV-1"]}}),
            json.dumps({"p1_result": bad_version}),
            json.dumps({"p1_result": bad_status}),
        ]
        for payload in malformed_payloads:
            with self.subTest(payload=payload):
                res = assess_assurance(payload, "p2-asr-err", P2_TIME)
                self.assertEqual(res["status"], "FAIL")
                self.assertEqual(res["reason_code"], "MALFORMED_P1_RESULT")

    def test_p2_tst_001_boundary_derived_upstream_p1_pass_and_fail(self) -> None:
        for temp in (-20.0, 60.0):
            payload = json.dumps(
                {
                    "p1_result": _make_p1_result(temperature=temp, status="PASS"),
                    "provenance": {"source_id": "gw-01", "evidence_ids": ["EV-1"]},
                }
            )
            res = assess_assurance(payload, "p2-asr-bnd-ok", P2_TIME)
            self.assertEqual(res["status"], "PASS")
            self.assertEqual(res["reason_code"], "ASSURANCE_LINKED_PASS")

        for temp in (-20.1, 60.1):
            payload = json.dumps(
                {
                    "p1_result": _make_p1_result(
                        temperature=temp,
                        status="FAIL",
                        reason_code="OUT_OF_RANGE",
                        reason=f"Temperature {temp} C is outside inclusive range [-20, 60] C.",
                    ),
                    "provenance": {"source_id": "gw-01", "evidence_ids": ["EV-2"]},
                }
            )
            res = assess_assurance(payload, "p2-asr-bnd-fail", P2_TIME)
            self.assertEqual(res["status"], "FAIL")
            self.assertEqual(res["reason_code"], "UPSTREAM_P1_FAIL")

    # --- P2-TST-002: P2-REQ-002 link source_id + evidence_ids ---

    def test_p2_tst_002_positive_deduplicates_and_links_provenance(self) -> None:
        p1 = _make_p1_result()
        prov = link_provenance(
            p1,
            {
                "source_id": " campus-bldg-a-gw-01 ",
                "evidence_ids": ["EV-101", "EV-102", "EV-101"],
                "evidence_timestamp": P1_TIME,
            },
        )
        self.assertEqual(prov.state, "OK")
        self.assertEqual(prov.source_id, "campus-bldg-a-gw-01")
        self.assertEqual(prov.evidence_ids, ["EV-101", "EV-102"])

    def test_p2_tst_002_negative_malformed_provenance_fails(self) -> None:
        bad_provenances = [
            "not-an-object",
            {"source_id": 123, "evidence_ids": ["EV-101"]},
            {"source_id": "gw-01", "evidence_ids": "EV-101"},
            {"source_id": "gw-01", "evidence_ids": [123]},
            {"source_id": "gw-01", "evidence_ids": ["  "]},
            {"source_id": "gw-01", "evidence_ids": ["EV-101"], "evidence_timestamp": "not-iso"},
        ]
        for bad_prov in bad_provenances:
            with self.subTest(provenance=bad_prov):
                payload = json.dumps({"p1_result": _make_p1_result(), "provenance": bad_prov})
                res = assess_assurance(payload, "p2-asr-bad-prov", P2_TIME)
                self.assertEqual(res["status"], "FAIL")
                self.assertEqual(res["reason_code"], "MALFORMED_PROVENANCE")

    # --- P2-TST-003: P2-REQ-003 missing evidence -> UNKNOWN, never PASS ---

    def test_p2_tst_003_unknown_missing_evidence_never_pass(self) -> None:
        missing_cases = [
            None,
            {},
            {"source_id": None, "evidence_ids": ["EV-101"]},
            {"source_id": "   ", "evidence_ids": ["EV-101"]},
            {"source_id": "gw-01", "evidence_ids": []},
            {"source_id": "gw-01", "evidence_ids": None},
        ]
        for prov in missing_cases:
            with self.subTest(provenance=prov):
                payload = json.dumps({"p1_result": _make_p1_result(status="PASS"), "provenance": prov})
                res = assess_assurance(payload, "p2-asr-unk", P2_TIME)
                self.assertEqual(res["status"], "UNKNOWN")
                self.assertNotEqual(res["status"], "PASS")
                self.assertEqual(res["reason_code"], "MISSING_EVIDENCE")

    def test_p2_tst_003_upstream_p1_unknown_remains_unknown(self) -> None:
        payload = json.dumps(
            {
                "p1_result": _make_p1_result(
                    temperature=None,
                    status="UNKNOWN",
                    reason_code="MISSING_FIELD",
                    reason="Missing required field(s): temperature.",
                ),
                "provenance": {"source_id": "gw-01", "evidence_ids": ["EV-103"]},
            }
        )
        res = assess_assurance(payload, "p2-asr-up-unk", P2_TIME)
        self.assertEqual(res["status"], "UNKNOWN")
        self.assertEqual(res["reason_code"], "UPSTREAM_P1_UNKNOWN")

    def test_p2_tst_003_upstream_p1_fail_beats_missing_evidence(self) -> None:
        payload = json.dumps(
            {
                "p1_result": _make_p1_result(
                    temperature=70.0,
                    status="FAIL",
                    reason_code="OUT_OF_RANGE",
                    reason="Temperature 70.0 C is outside inclusive range [-20, 60] C.",
                ),
                "provenance": {"source_id": "gw-01", "evidence_ids": []},
            }
        )
        res = assess_assurance(payload, "p2-asr-fail-prec", P2_TIME)
        self.assertEqual(res["status"], "FAIL")
        self.assertEqual(res["reason_code"], "UPSTREAM_P1_FAIL")

    def test_p2_tst_003_output_contract_keys(self) -> None:
        p1_read = read_p1_result(
            json.dumps(
                {
                    "p1_result": _make_p1_result(),
                    "provenance": {
                        "source_id": "gw-01",
                        "evidence_ids": ["EV-101"],
                        "evidence_timestamp": P1_TIME,
                    },
                }
            )
        )
        assert p1_read.p1_result is not None
        prov = link_provenance(p1_read.p1_result, p1_read.provenance)
        res = evaluate_assurance(p1_read, prov, "p2-asr-001", P2_TIME)
        self.assertEqual(res["contract_version"], CONTRACT_VERSION)
        self.assertEqual(
            set(res.keys()),
            {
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
            },
        )


if __name__ == "__main__":
    unittest.main()
