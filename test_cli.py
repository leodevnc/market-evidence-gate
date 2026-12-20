import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent


class CliTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads((ROOT / "example.json").read_text(encoding="utf-8"))

    def run_case(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            path.write_text(json.dumps(self.case), encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(ROOT / "evidence_gate.py"), str(path)],
                capture_output=True, text=True, timeout=10,
            )

    def expect_result(self):
        run = self.run_case()
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        self.assertEqual(len(run.stdout.splitlines()), 1)
        return json.loads(run.stdout)

    def expect_invalid(self, diagnostic):
        run = self.run_case()
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")
        self.assertIn(diagnostic, run.stderr)

    def test_receipt_boundary(self):
        for clock, ident, price, reasons in (
            ("18:00:59", "eligible", "42.50", {"old": "stale", "late": "not_yet_available"}),
            ("18:01:00", "late", "90.00", {"old": "stale", "eligible": "superseded"}),
        ):
            with self.subTest(clock=clock):
                self.case["as_of"] = f"2027-01-01T{clock}Z"
                self.assertEqual(self.expect_result(), {
                    "status": "selected", "evidence_id": ident,
                    "price_usd_per_mwh": price, "rejected": reasons,
                })

    def test_age_boundary_and_abstention(self):
        self.case["as_of"] = "2027-01-01T18:29:00Z"
        self.assertEqual(self.expect_result(), {
            "status": "selected", "evidence_id": "late", "price_usd_per_mwh": "90.00",
            "rejected": {"old": "stale", "eligible": "stale"},
        })
        self.case["as_of"] = "2027-01-01T18:29:01Z"
        self.assertEqual(self.expect_result(), {
            "status": "abstain",
            "rejected": {"old": "stale", "eligible": "stale", "late": "stale"},
        })

    def test_duplicate_id_fails_without_result(self):
        self.case["evidence"][0]["id"] = self.case["evidence"][1]["id"]
        self.expect_invalid("unique nonempty strings")

    def test_boolean_prices_fail_without_result(self):
        for price in (False, True):
            with self.subTest(price=price):
                self.case["evidence"][1]["price_usd_per_mwh"] = price
                self.expect_invalid("price cannot be a boolean")

    def test_numeric_zero_is_selected(self):
        self.case["evidence"][1]["price_usd_per_mwh"] = 0
        result = self.expect_result()
        self.assertEqual((result["status"], result["evidence_id"], result["price_usd_per_mwh"]),
                         ("selected", "eligible", "0"))
