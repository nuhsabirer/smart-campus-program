"""Unit tests for P3 Status Reporter (P3-TST-001, P3-TST-002, P3-TST-003)."""

from __future__ import annotations

from datetime import datetime
import json
import unittest

from projects.P3.src.reporter import (
    CONTRACT_VERSION,
    POLICY_VERSION,
    analyze_evidence_flags,
    evaluate_status_policy,
    generate_status_report,
    ingest_p1_p2_records,
)

T0 = "2026-12-01T13:00:00+03:00"
T_EVAL = "2026-12-01T13:02:00+03:00"


def _p1(
    *,
    record_id: str = "p1-rec-001",
    sensor_id: str = "TEMP-A-101",
    temperature: float | None = 22.5,
    status: str = "PASS",
    reason_code: str = "VALID_IN_RANGE",
) -> dict[str, object]:
    return {
        "contract_version": "1.0.0",
        "record_id": record_id,
        "sensor_id": sensor_id,
        "temperature": temperature,
        "unit": "C",
        "status": status,
        "reason_code": reason_code,
        "reason": f"P1 status {status}",
        "evaluated_at": T0,
    }


def _p2(
    *,
    assurance_id: str = "p2-asr-001",
    p1_record_id: str | None = "p1-rec-001",
    sensor_id: str = "TEMP-A-101",
    p1_status: str = "PASS",
    source_id: str | None = "campus-bldg-a-gw-01",
    evidence_ids: list[str] | None = None,
    evidence_timestamp: str | None = T0,
    status: str = "PASS",
    reason_code: str = "ASSURANCE_LINKED_PASS",
) -> dict[str, object]:
    return {
        "contract_version": "1.0.0",
        "assurance_id": assurance_id,
        "p1_record_id": p1_record_id,
        "sensor_id": sensor_id,
        "p1_status": p1_status,
        "source_id": source_id,
        "evidence_ids": ["EV-101"] if evidence_ids is None else evidence_ids,
        "evidence_timestamp": evidence_timestamp,
        "status": status,
        "reason_code": reason_code,
        "reason": f"P2 status {status}",
        "evaluated_at": "2026-12-01T13:01:00+03:00",
    }


class TestP3StatusReporter(unittest.TestCase):
    """Covers P3-REQ-001 (P3-TST-001), P3-REQ-002 (P3-TST-002), P3-REQ-003 (P3-TST-003)."""

    # --- P3-TST-001: P3-REQ-001 read & validate P1/P2 records ---

    def test_p3_tst_001_positive_ingests_valid_records(self) -> None:
        payload = json.dumps(
            {
                "contract_version": "1.0.0",
                "evaluation_time": T_EVAL,
                "max_evidence_age_seconds": 3600,
                "p1_records": [_p1(temperature=-20.0), _p1(record_id="p1-rec-002", temperature=60.0)],
                "p2_records": [
                    _p2(),
                    _p2(assurance_id="p2-asr-002", p1_record_id="p1-rec-002"),
                ],
            }
        )
        ingestion = ingest_p1_p2_records(payload)
        self.assertFalse(ingestion.malformed)
        self.assertEqual(len(ingestion.p1_records), 2)
        self.assertEqual(len(ingestion.p2_records), 2)
        self.assertEqual(ingestion.flags, [])

    def test_p3_tst_001_negative_malformed_inputs_drive_red(self) -> None:
        bad_p2 = _p2()
        bad_p2["contract_version"] = "0.9.0"
        malformed_payloads = [
            "{bad json",
            "[]",
            json.dumps(
                {
                    "contract_version": "1.0.0",
                    "evaluation_time": T_EVAL,
                    "max_evidence_age_seconds": 0,
                    "p1_records": [],
                    "p2_records": [],
                }
            ),
            json.dumps(
                {
                    "contract_version": "1.0.0",
                    "evaluation_time": T_EVAL,
                    "max_evidence_age_seconds": 3600,
                    "p1_records": [_p1()],
                    "p2_records": [bad_p2],
                }
            ),
        ]
        for payload in malformed_payloads:
            with self.subTest(payload=payload):
                report = generate_status_report(payload, "p3-rpt-bad", T_EVAL)
                self.assertEqual(report["overall_rag_status"], "RED")
                self.assertTrue(any(f["flag_type"] == "MALFORMED_RECORD" for f in report["flags"]))

    # --- P3-TST-002: P3-REQ-002 missing, inconsistent, and stale flags ---

    def test_p3_tst_002_flags_missing_inconsistent_and_stale(self) -> None:
        eval_dt = datetime.fromisoformat(T_EVAL)

        # Missing P2 for P1
        missing_flags = analyze_evidence_flags([_p1()], [], eval_dt, 3600)
        self.assertTrue(any(f.flag_type == "MISSING_EVIDENCE" for f in missing_flags))

        # Inconsistent: orphan P2 and status mismatch and future timestamp
        inconsistent_flags = analyze_evidence_flags(
            [_p1(status="FAIL", reason_code="OUT_OF_RANGE", temperature=60.1)],
            [
                _p2(p1_status="PASS", status="PASS"),
                _p2(assurance_id="p2-orphan", p1_record_id="nonexistent"),
                _p2(
                    assurance_id="p2-future",
                    p1_record_id="p1-rec-001",
                    evidence_timestamp="2026-12-01T14:00:00+03:00",
                ),
            ],
            eval_dt,
            3600,
        )
        self.assertTrue(
            all(f.flag_type == "INCONSISTENT_EVIDENCE" for f in inconsistent_flags)
        )
        self.assertGreaterEqual(len(inconsistent_flags), 3)

        # Stale evidence: age 7320s > max 3600s
        stale_flags = analyze_evidence_flags(
            [_p1()],
            [_p2(evidence_timestamp="2026-12-01T11:00:00+03:00")],
            eval_dt,
            3600,
        )
        self.assertEqual(len(stale_flags), 1)
        self.assertEqual(stale_flags[0].flag_type, "STALE_EVIDENCE")

    # --- P3-TST-003: P3-REQ-003 GREEN / AMBER / RED / UNKNOWN policy ---

    def test_p3_tst_003_green_when_all_pass_consistent_and_fresh(self) -> None:
        payload = json.dumps(
            {
                "contract_version": "1.0.0",
                "evaluation_time": T_EVAL,
                "max_evidence_age_seconds": 3600,
                "p1_records": [_p1(temperature=-20.0), _p1(record_id="p1-rec-002", temperature=60.0)],
                "p2_records": [
                    _p2(p1_record_id="p1-rec-001"),
                    _p2(assurance_id="p2-asr-002", p1_record_id="p1-rec-002"),
                ],
            }
        )
        report = generate_status_report(payload, "p3-rpt-green")
        self.assertEqual(report["contract_version"], CONTRACT_VERSION)
        self.assertEqual(report["policy_version"], POLICY_VERSION)
        self.assertEqual(report["overall_rag_status"], "GREEN")
        self.assertEqual(report["flags"], [])
        self.assertEqual(report["summary_counts"]["p1_pass"], 2)
        self.assertEqual(report["summary_counts"]["p2_pass"], 2)

    def test_p3_tst_003_amber_when_stale_only(self) -> None:
        payload = json.dumps(
            {
                "contract_version": "1.0.0",
                "evaluation_time": "2026-12-01T15:02:00+03:00",
                "max_evidence_age_seconds": 3600,
                "p1_records": [_p1()],
                "p2_records": [_p2(evidence_timestamp=T0)],
            }
        )
        report = generate_status_report(payload, "p3-rpt-amber")
        self.assertEqual(report["overall_rag_status"], "AMBER")
        self.assertEqual(report["summary_counts"]["stale_flags"], 1)

    def test_p3_tst_003_red_for_boundary_fail_and_precedence_over_unknown_amber(self) -> None:
        for temp in (-20.1, 60.1):
            payload = json.dumps(
                {
                    "contract_version": "1.0.0",
                    "evaluation_time": "2026-12-01T15:02:00+03:00",
                    "max_evidence_age_seconds": 3600,
                    "p1_records": [
                        _p1(
                            record_id="p1-fail",
                            temperature=temp,
                            status="FAIL",
                            reason_code="OUT_OF_RANGE",
                        ),
                        _p1(record_id="p1-unk", temperature=None, status="UNKNOWN", reason_code="MISSING_FIELD"),
                    ],
                    "p2_records": [
                        _p2(
                            assurance_id="p2-fail",
                            p1_record_id="p1-fail",
                            p1_status="FAIL",
                            status="FAIL",
                            reason_code="UPSTREAM_P1_FAIL",
                        ),
                        _p2(
                            assurance_id="p2-unk",
                            p1_record_id="p1-unk",
                            p1_status="UNKNOWN",
                            evidence_ids=[],
                            evidence_timestamp=None,
                            status="UNKNOWN",
                            reason_code="MISSING_EVIDENCE",
                        ),
                    ],
                }
            )
            report = generate_status_report(payload, "p3-rpt-red")
            self.assertEqual(report["overall_rag_status"], "RED")

    def test_p3_tst_003_unknown_for_empty_or_missing_evidence_beats_amber(self) -> None:
        empty_payload = json.dumps(
            {
                "contract_version": "1.0.0",
                "evaluation_time": T_EVAL,
                "max_evidence_age_seconds": 3600,
                "p1_records": [],
                "p2_records": [],
            }
        )
        empty_report = generate_status_report(empty_payload, "p3-rpt-empty")
        self.assertEqual(empty_report["overall_rag_status"], "UNKNOWN")

        # UNKNOWN (missing evidence) must take precedence over AMBER (stale evidence).
        mixed_payload = json.dumps(
            {
                "contract_version": "1.0.0",
                "evaluation_time": "2026-12-01T15:02:00+03:00",
                "max_evidence_age_seconds": 3600,
                "p1_records": [_p1(record_id="p1-stale"), _p1(record_id="p1-miss")],
                "p2_records": [
                    _p2(assurance_id="p2-stale", p1_record_id="p1-stale", evidence_timestamp=T0),
                    _p2(
                        assurance_id="p2-miss",
                        p1_record_id="p1-miss",
                        evidence_ids=[],
                        evidence_timestamp=None,
                        status="UNKNOWN",
                        reason_code="MISSING_EVIDENCE",
                    ),
                ],
            }
        )
        mixed_report = generate_status_report(mixed_payload, "p3-rpt-mixed")
        self.assertEqual(mixed_report["overall_rag_status"], "UNKNOWN")
        self.assertEqual(mixed_report["summary_counts"]["stale_flags"], 1)
        self.assertEqual(mixed_report["summary_counts"]["missing_flags"], 1)

    def test_p3_tst_003_output_contract_keys(self) -> None:
        ingestion = ingest_p1_p2_records(
            json.dumps(
                {
                    "contract_version": "1.0.0",
                    "evaluation_time": T_EVAL,
                    "max_evidence_age_seconds": 3600,
                    "p1_records": [_p1()],
                    "p2_records": [_p2()],
                }
            )
        )
        assert ingestion.evaluation_time is not None
        assert ingestion.max_evidence_age_seconds is not None
        flags = analyze_evidence_flags(
            ingestion.p1_records,
            ingestion.p2_records,
            ingestion.evaluation_time,
            ingestion.max_evidence_age_seconds,
        )
        report = evaluate_status_policy(ingestion, flags, "p3-rpt-schema")
        self.assertEqual(
            set(report.keys()),
            {
                "contract_version",
                "report_id",
                "policy_version",
                "generated_at",
                "overall_rag_status",
                "summary_counts",
                "flags",
                "policy_reason",
            },
        )


if __name__ == "__main__":
    unittest.main()
