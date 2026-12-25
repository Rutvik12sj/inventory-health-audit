import io
import json
import unittest

from inventory_health_audit.audit import (
    audit_csv,
    audit_rows,
    report_to_json,
    report_to_markdown,
)

SAMPLE = """sku,on_hand,unit_cost,avg_daily_demand,lead_time_days,last_sale_days_ago
A-100,500,20.00,10,14,1
B-200,2000,5.00,10,21,3
C-300,300,50.00,0,30,240
D-400,40,15.00,8,10,0
E-500,120,8.00,2,7,200
F-600,0,12.00,5,9,2
"""


def row_by_sku(report, sku):
    return next(row for row in report.rows if row.sku == sku)


class TestAudit(unittest.TestCase):
    def setUp(self):
        self.report = audit_csv(io.StringIO(SAMPLE), target_days=60)

    def test_days_of_supply_and_value(self):
        row = row_by_sku(self.report, "A-100")
        self.assertEqual(row.days_of_supply, 50)
        self.assertEqual(row.inventory_value, 10000)

    def test_excess_flag_and_value(self):
        row = row_by_sku(self.report, "B-200")
        self.assertIn("excess", row.flags)
        self.assertEqual(row.excess_units, 1400)
        self.assertEqual(row.excess_value, 7000)

    def test_dead_stock_no_demand(self):
        row = row_by_sku(self.report, "C-300")
        self.assertIn("dead_stock", row.flags)
        self.assertIsNone(row.days_of_supply)

    def test_dead_stock_no_recent_sale(self):
        row = row_by_sku(self.report, "E-500")
        self.assertIn("dead_stock", row.flags)

    def test_understock_below_lead_time(self):
        row = row_by_sku(self.report, "D-400")
        self.assertEqual(row.days_of_supply, 5)
        self.assertIn("understock", row.flags)

    def test_out_of_stock(self):
        row = row_by_sku(self.report, "F-600")
        self.assertIn("out_of_stock", row.flags)
        self.assertIn("understock", row.flags)

    def test_summary_totals(self):
        summary = self.report.summary
        self.assertEqual(summary["sku_count"], 6)
        self.assertEqual(summary["total_value"], 10000 + 10000 + 15000 + 600 + 960)
        self.assertEqual(summary["dead_value"], 15000 + 960)
        self.assertEqual(summary["dead_sku_count"], 2)

    def test_target_days_changes_excess(self):
        report = audit_csv(io.StringIO(SAMPLE), target_days=30)
        row = row_by_sku(report, "A-100")
        self.assertEqual(row.excess_units, 200)

    def test_optional_column_missing(self):
        text = "sku,on_hand,unit_cost,avg_daily_demand,lead_time_days\nX-1,10,2,1,5\n"
        report = audit_csv(io.StringIO(text))
        self.assertIsNone(report.rows[0].last_sale_days_ago)
        self.assertEqual(report.rows[0].flags, [])

    def test_missing_required_column(self):
        with self.assertRaises(ValueError):
            audit_csv(io.StringIO("sku,on_hand\nX-1,10\n"))

    def test_duplicate_sku_rejected(self):
        rows = [
            {
                "sku": "X-1",
                "on_hand": "10",
                "unit_cost": "2",
                "avg_daily_demand": "1",
                "lead_time_days": "5",
            },
            {
                "sku": "X-1",
                "on_hand": "4",
                "unit_cost": "2",
                "avg_daily_demand": "1",
                "lead_time_days": "5",
            },
        ]
        with self.assertRaises(ValueError):
            audit_rows(rows)

    def test_bad_number_rejected(self):
        text = (
            "sku,on_hand,unit_cost,avg_daily_demand,lead_time_days\n"
            "X-1,many,2,1,5\n"
        )
        with self.assertRaises(ValueError):
            audit_csv(io.StringIO(text))

    def test_markdown_report(self):
        text = report_to_markdown(self.report)
        self.assertIn("# Inventory Health Audit", text)
        self.assertIn("Dead stock value: 15960.00", text)
        self.assertIn("C-300", text)

    def test_json_report(self):
        payload = json.loads(report_to_json(self.report))
        self.assertEqual(payload["target_days"], 60)
        self.assertEqual(len(payload["rows"]), 6)
        self.assertTrue(payload["findings"])


if __name__ == "__main__":
    unittest.main()
