import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "evidence_registry.py"
SPEC = importlib.util.spec_from_file_location("evidence_registry", SCRIPT)
evidence_registry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evidence_registry)


class EvidenceRegistryTests(unittest.TestCase):
    def test_invalid_evidence_collection_returns_failure_without_crashing(self):
        for value in (None, {"r1": True}, "r1", [["r1"]], [None]):
            with self.subTest(value=value):
                data = evidence_registry.empty_registry()
                data["claims"].append({
                    "claim_id": "c1", "status": "paper_ready", "evidence_ids": value,
                })
                report = evidence_registry.validate_registry(data)
                self.assertFalse(report["ok"], report)
                self.assertTrue(any("evidence_ids" in item for item in report["blocking_issues"]))

    def test_empty_registry_is_valid(self):
        report = evidence_registry.validate_registry(evidence_registry.empty_registry())
        self.assertTrue(report["ok"], report)

    def test_paper_ready_claim_requires_paper_ready_evidence(self):
        data = evidence_registry.empty_registry()
        data["results"].append({
            "result_id": "r1",
            "metric": "objective",
            "value": 1.2,
            "unit": "s",
            "scenario": "baseline",
            "source_path": "results/q1.csv",
            "source_type": "computed",
            "run_id": "run-1",
            "validation_status": "checked",
        })
        data["claims"].append({
            "claim_id": "c1",
            "location": "abstract",
            "claim_text": "目标值为 1.2 s",
            "evidence_ids": ["r1"],
            "status": "paper_ready",
        })
        report = evidence_registry.validate_registry(data)
        self.assertFalse(report["ok"])
        self.assertTrue(any("未就绪证据 r1" in item for item in report["blocking_issues"]))

    def test_frozen_result_supersession_must_point_to_existing_result(self):
        data = evidence_registry.empty_registry()
        data["results"].append({
            "result_id": "r1",
            "validation_status": "superseded",
            "frozen_at": "2026-08-25T00:00:00+00:00",
            "superseded_by": "r2",
        })
        report = evidence_registry.validate_registry(data)
        self.assertFalse(report["ok"])
        self.assertTrue(any("superseded_by" in item for item in report["blocking_issues"]))

    def test_open_p1_consistency_finding_blocks(self):
        data = evidence_registry.empty_registry()
        data["consistency_findings"].append({
            "finding_id": "f1",
            "severity": "P1",
            "status": "open",
        })
        report = evidence_registry.validate_registry(data)
        self.assertFalse(report["ok"])
        self.assertTrue(any("P0/P1" in item for item in report["blocking_issues"]))

    def test_cited_paper_ready_result_must_be_frozen(self):
        data = evidence_registry.empty_registry()
        data["results"].append({
            "result_id": "r1",
            "metric": "objective",
            "value": 1.2,
            "unit": "s",
            "scenario": "baseline",
            "source_path": "results/q1.csv",
            "source_type": "computed",
            "run_id": "run-1",
            "validation_status": "paper_ready",
        })
        data["claims"].append({
            "claim_id": "c1",
            "location": "abstract",
            "claim_text": "目标值为 1.2 s",
            "evidence_ids": ["r1"],
            "status": "paper_ready",
        })
        report = evidence_registry.validate_registry(data)
        self.assertFalse(report["ok"])
        self.assertTrue(any("frozen_at" in item for item in report["blocking_issues"]))

    def test_init_writes_validateable_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state" / "evidence_registry.json"
            args = type("Args", (), {"output": str(path), "force": False})()
            self.assertEqual(evidence_registry.command_init(args), 0)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(evidence_registry.validate_registry(data)["ok"])


if __name__ == "__main__":
    unittest.main()
