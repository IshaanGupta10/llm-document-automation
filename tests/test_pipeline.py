import unittest
from datetime import date
from pathlib import Path

from docauto.llm_client import MockLLMClient, _parse_json
from docauto.pipeline import process_directory, process_file
from docauto.validate import validate_record

SAMPLE = """Supplier Name: Acme Industrial Supplies LLC
Certificate ID: CERT-2026-001
Jurisdiction: CA
Exemption Type: Resale
Issue Date: 2026-01-15
Expiry Date: 2028-01-14
Verified: Yes
"""

class TestMockExtraction(unittest.TestCase):
    def test_extracts_all_fields(self):
        result = MockLLMClient().extract(SAMPLE)
        self.assertEqual(result["supplier_name"], "Acme Industrial Supplies LLC")
        self.assertEqual(result["certificate_id"], "CERT-2026-001")
        self.assertEqual(result["jurisdiction"], "CA")
        self.assertEqual(result["expiry_date"], "2028-01-14")
        self.assertIs(result["verified"], True)

    def test_missing_fields_are_none(self):
        result = MockLLMClient().extract("Supplier Name: Only Name Co")
        self.assertIsNone(result["certificate_id"])
        self.assertIsNone(result["verified"])

    def test_parse_json_strips_code_fences(self):
        parsed = _parse_json('```json\n{"supplier_name": "X"}\n```')
        self.assertEqual(parsed["supplier_name"], "X")
        self.assertIsNone(parsed["expiry_date"])

class TestValidation(unittest.TestCase):
    def base(self):
        return MockLLMClient().extract(SAMPLE)

    def test_valid_record_ok(self):
        status, issues = validate_record(self.base(), today=date(2026, 12, 30))
        self.assertEqual(status, "ok")
        self.assertEqual(issues, [])

    def test_expired_flagged(self):
        record = self.base(); record["expiry_date"] = "2026-06-09"
        status, issues = validate_record(record, today=date(2026, 12, 30))
        self.assertEqual(status, "needs_review")
        self.assertIn("expired", issues)

    def test_missing_and_unverified_flagged(self):
        record = self.base(); record["certificate_id"] = None; record["verified"] = False
        _, issues = validate_record(record, today=date(2026, 12, 30))
        self.assertIn("missing:certificate_id", issues)
        self.assertIn("not_verified", issues)

class TestBatch(unittest.TestCase):
    def test_sample_directory(self):
        here = Path(__file__).parent.parent
        records = process_directory(here / "sample_data", MockLLMClient())
        self.assertEqual(len(records), 6)
        by_name = {r["source_file"]: r for r in records}
        # cert_003 expired 2026-06-09; cert_005 is unverified.
        self.assertEqual(by_name["cert_003.txt"]["status"], "needs_review")
        self.assertIn("not_verified", by_name["cert_005.txt"]["issues"])

if __name__ == "__main__":
    unittest.main()
