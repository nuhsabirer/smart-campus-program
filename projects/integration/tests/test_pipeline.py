"""End-to-end P1 -> P2 -> P3 pipeline and JSON contract integration tests."""

from __future__ import annotations

import json
from pathlib import Path
import unittest

from projects.P1.src.validator import validate_sensor_reading
from projects.P2.src.assurance import assess_assurance
from projects.P3.src.reporter import generate_status_report

REPO_ROOT = Path(__file__).resolve().parents[3]
INTEGRATION_CONTRACT_PATH = REPO_ROOT / "architecture" / "INTEGRATION_CONTRACTS.json"
P1_CONTRACT_PATH = REPO_ROOT / "projects" / "P1" / "INTERFACE_CONTRACT.json"
P2_CONTRACT_PATH = REPO_ROOT / "projects" / "P2" / "INTERFACE_CONTRACT.json"
P3_CONTRACT_PATH = REPO_ROOT / "projects" / "P3" / "INTERFACE_CONTRACT.json"

T_P1 = "2026-12-01T13:00:00+03:00"
T_P2 = "2026-12-01T13:01:00+03:00"
T_FRESH_EVAL = "2026-12-01T13:02:00+03:00"
T_STALE_EVAL = "2026-12-01T15:02:00+03:00"


class TestP1ToP3PipelineIntegration(unittest.TestCase):
    """Verifies end-to-end P1 -> P2 -> P3 flow and JSON contract compatibility."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.integration_contract = json.loads(
            INTEGRATION_CONTRACT_PATH.read_text(encoding="utf-8")
        )
        cls.p1_contract = json.loads(P1_CONTRACT_PATH.read_text(encoding="utf-8"))
        cls.p2_contract = json.loads(P2_CONTRACT_PATH.read_text(encoding="utf-8"))
        cls.p3_contract = json.loads(P3_CONTRACT_PATH.read_text(encoding="utf-8"))

    def _run_pipeline(
        self,
        readings_with_provenance: list[tuple[str, dict[str, object] | None]],
        *,
        evaluation_time: str = T_FRESH_EVAL,
        max_age_seconds: int = 3600,
    ) -> tuple[list[dict[str, object]], list[dict[str, object]], dict[str, object]]:
        p1_records: list[dict[str, object]] = []
        p2_records: list[dict[str, object]] = []

        p1_required = set(self.p1_contract["output_contract"]["required"])
        p2_required = set(self.p2_contract["output_contract"]["required"])
        p3_required = set(self.p3_contract["output_contract"]["required"])
        handoff_fields = set(
            self.integration_contract["stage_handoffs"]["P1_to_P2"]["required_fields"]
        )

        for idx, (raw_sensor_json, provenance) in enumerate(readings_with_provenance, start=1):
            p1_dict = validate_sensor_reading(raw_sensor_json, f"p1-rec-{idx:03d}", T_P1)
            # Round-trip through JSON text per ADR-001 boundary contract.
            p1_json = json.dumps(p1_dict)
            p1_parsed = json.loads(p1_json)
            self.assertTrue(p1_required.issubset(p1_parsed.keys()))
            self.assertTrue(handoff_fields.issubset(p1_parsed.keys()))
            p1_records.append(p1_parsed)

            p2_input_json = json.dumps(
                {
                    "p1_result": p1_parsed,
                    "provenance": provenance,
                }
            )
            p2_dict = assess_assurance(p2_input_json, f"p2-asr-{idx:03d}", T_P2)
            p2_json = json.dumps(p2_dict)
            p2_parsed = json.loads(p2_json)
            self.assertTrue(p2_required.issubset(p2_parsed.keys()))
            self.assertEqual(p2_parsed["p1_record_id"], p1_parsed["record_id"])
            self.assertEqual(p2_parsed["sensor_id"], p1_parsed["sensor_id"])
            self.assertEqual(p2_parsed["p1_status"], p1_parsed["status"])
            p2_records.append(p2_parsed)

        p3_input_json = json.dumps(
            {
                "contract_version": "1.0.0",
                "evaluation_time": evaluation_time,
                "max_evidence_age_seconds": max_age_seconds,
                "p1_records": p1_records,
                "p2_records": p2_records,
            }
        )
        p3_report = generate_status_report(p3_input_json, "p3-rpt-int-001")
        p3_parsed = json.loads(json.dumps(p3_report))
        self.assertTrue(p3_required.issubset(p3_parsed.keys()))
        self.assertEqual(p3_parsed["contract_version"], "1.0.0")
        self.assertEqual(p3_parsed["policy_version"], "P3-POLICY-1.0")
        return p1_records, p2_records, p3_parsed

    def test_all_pass_to_green_with_boundary_temperatures(self) -> None:
        prov = {
            "source_id": "campus-bldg-a-gw-01",
            "evidence_ids": ["EV-001"],
            "evidence_timestamp": T_P1,
        }
        p1_recs, p2_recs, report = self._run_pipeline(
            [
                (json.dumps({"sensor_id": "TEMP-A-101", "temperature": -20, "unit": "C"}), prov),
                (json.dumps({"sensor_id": "TEMP-A-102", "temperature": 22.5, "unit": "C"}), prov),
                (json.dumps({"sensor_id": "TEMP-A-103", "temperature": 60, "unit": "C"}), prov),
            ]
        )
        self.assertTrue(all(r["status"] == "PASS" for r in p1_recs))
        self.assertTrue(all(r["status"] == "PASS" for r in p2_recs))
        self.assertEqual(report["overall_rag_status"], "GREEN")
        self.assertEqual(report["flags"], [])
        self.assertEqual(report["summary_counts"]["p1_pass"], 3)
        self.assertEqual(report["summary_counts"]["p2_pass"], 3)

    def test_out_of_range_to_red(self) -> None:
        prov = {
            "source_id": "campus-bldg-a-gw-01",
            "evidence_ids": ["EV-002"],
            "evidence_timestamp": T_P1,
        }
        for bad_temp in (-20.1, 60.1):
            with self.subTest(temperature=bad_temp):
                p1_recs, p2_recs, report = self._run_pipeline(
                    [
                        (
                            json.dumps(
                                {"sensor_id": "TEMP-A-101", "temperature": bad_temp, "unit": "C"}
                            ),
                            prov,
                        )
                    ]
                )
                self.assertEqual(p1_recs[0]["status"], "FAIL")
                self.assertEqual(p1_recs[0]["reason_code"], "OUT_OF_RANGE")
                self.assertEqual(p2_recs[0]["status"], "FAIL")
                self.assertEqual(p2_recs[0]["reason_code"], "UPSTREAM_P1_FAIL")
                self.assertEqual(report["overall_rag_status"], "RED")

    def test_missing_field_to_unknown(self) -> None:
        prov = {
            "source_id": "campus-bldg-a-gw-01",
            "evidence_ids": ["EV-003"],
            "evidence_timestamp": T_P1,
        }
        p1_recs, p2_recs, report = self._run_pipeline(
            [(json.dumps({"sensor_id": "TEMP-A-101", "unit": "C"}), prov)]
        )
        self.assertEqual(p1_recs[0]["status"], "UNKNOWN")
        self.assertEqual(p1_recs[0]["reason_code"], "MISSING_FIELD")
        self.assertEqual(p2_recs[0]["status"], "UNKNOWN")
        self.assertEqual(p2_recs[0]["reason_code"], "UPSTREAM_P1_UNKNOWN")
        self.assertEqual(report["overall_rag_status"], "UNKNOWN")

    def test_missing_evidence_to_unknown_never_pass(self) -> None:
        p1_recs, p2_recs, report = self._run_pipeline(
            [
                (
                    json.dumps({"sensor_id": "TEMP-A-101", "temperature": 22.5, "unit": "C"}),
                    {"source_id": "campus-bldg-a-gw-01", "evidence_ids": []},
                )
            ]
        )
        self.assertEqual(p1_recs[0]["status"], "PASS")
        self.assertEqual(p2_recs[0]["status"], "UNKNOWN")
        self.assertEqual(p2_recs[0]["reason_code"], "MISSING_EVIDENCE")
        self.assertEqual(report["overall_rag_status"], "UNKNOWN")
        self.assertGreaterEqual(report["summary_counts"]["missing_flags"], 1)

    def test_stale_evidence_to_amber(self) -> None:
        prov = {
            "source_id": "campus-bldg-a-gw-01",
            "evidence_ids": ["EV-004"],
            "evidence_timestamp": T_P1,
        }
        p1_recs, p2_recs, report = self._run_pipeline(
            [(json.dumps({"sensor_id": "TEMP-A-101", "temperature": 22.5, "unit": "C"}), prov)],
            evaluation_time=T_STALE_EVAL,
            max_age_seconds=3600,
        )
        self.assertEqual(p1_recs[0]["status"], "PASS")
        self.assertEqual(p2_recs[0]["status"], "PASS")
        self.assertEqual(report["overall_rag_status"], "AMBER")
        self.assertEqual(report["summary_counts"]["stale_flags"], 1)


if __name__ == "__main__":
    unittest.main()
