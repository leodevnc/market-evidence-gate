import json
from pathlib import Path
import unittest

from evidence_gate import evaluate


class EvidenceGateTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(Path(__file__).with_name("example.json").read_text())
        self.old, self.eligible, self.late = self.case["evidence"]

    def test_late_arrival_never_selected(self):
        self.assertEqual(evaluate(self.case), {
            "status": "selected", "evidence_id": "eligible",
            "price_usd_per_mwh": "42.50",
            "rejected": {"old": "stale", "late": "not_yet_available"},
        })

    def test_abstains_without_eligible_evidence(self):
        self.eligible["node"] = "OTHER"
        self.assertEqual(evaluate(self.case), {
            "status": "abstain",
            "rejected": {"old": "stale", "eligible": "wrong_target", "late": "not_yet_available"},
        })

    def test_inclusive_receipt_and_age_boundaries(self):
        self.eligible["published_at"] = "2027-01-01T17:30:00Z"
        self.eligible["received_at"] = self.case["as_of"]
        self.assertEqual(evaluate(self.case)["evidence_id"], "eligible")

    def test_publication_order_not_receipt_order(self):
        self.old["published_at"] = "2027-01-01T17:40:00Z"
        self.old["received_at"] = "2027-01-01T17:58:00Z"
        self.case["evidence"].reverse()
        result = evaluate(self.case)
        self.assertEqual(result["evidence_id"], "eligible")
        self.assertEqual(result["rejected"]["old"], "superseded")

    def test_ambiguous_vintage_rejected(self):
        self.old["published_at"] = self.eligible["published_at"]
        self.old["received_at"] = self.eligible["received_at"]
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            evaluate(self.case)

    def test_duplicate_ids_rejected(self):
        self.old["id"] = self.eligible["id"]
        with self.assertRaisesRegex(ValueError, "unique"):
            evaluate(self.case)

    def test_broken_timestamp_order_rejected(self):
        self.eligible["received_at"] = self.old["published_at"]
        with self.assertRaisesRegex(ValueError, "cannot precede"):
            evaluate(self.case)

    def test_wrong_delivery_rejected(self):
        self.eligible["delivery"] = "2027-01-01T20:00:00Z"
        self.assertEqual(evaluate(self.case)["rejected"]["eligible"], "wrong_target")

    def test_nonfinite_price_rejected(self):
        self.eligible["price_usd_per_mwh"] = "NaN"
        with self.assertRaisesRegex(ValueError, "finite"):
            evaluate(self.case)
