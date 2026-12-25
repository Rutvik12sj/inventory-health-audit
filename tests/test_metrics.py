import unittest

from inventory_health_audit.metrics import (
    abc_classes,
    annual_usage_value,
    days_of_supply,
    excess_units,
    inventory_value,
)


class TestDaysOfSupply(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(days_of_supply(500, 10), 50)

    def test_no_demand_returns_none(self):
        self.assertIsNone(days_of_supply(300, 0))

    def test_zero_stock(self):
        self.assertEqual(days_of_supply(0, 5), 0)

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            days_of_supply(-1, 5)
        with self.assertRaises(ValueError):
            days_of_supply(10, -1)


class TestValues(unittest.TestCase):
    def test_inventory_value(self):
        self.assertEqual(inventory_value(500, 20), 10000)

    def test_annual_usage_value(self):
        self.assertEqual(annual_usage_value(10, 20), 10 * 365 * 20)

    def test_excess_units(self):
        self.assertEqual(excess_units(2000, 10, 60), 1400)
        self.assertEqual(excess_units(500, 10, 60), 0)

    def test_excess_with_no_demand_is_all_stock(self):
        self.assertEqual(excess_units(300, 0, 60), 300)


class TestAbcClasses(unittest.TestCase):
    def test_ranking(self):
        values = {"big": 800, "mid": 150, "small": 50}
        classes = abc_classes(values)
        self.assertEqual(classes["big"], "A")
        self.assertEqual(classes["mid"], "B")
        self.assertEqual(classes["small"], "C")

    def test_dominant_sku_is_a(self):
        classes = abc_classes({"only": 1000, "tiny": 1})
        self.assertEqual(classes["only"], "A")

    def test_zero_total_all_c(self):
        classes = abc_classes({"a": 0, "b": 0})
        self.assertEqual(classes, {"a": "C", "b": "C"})


if __name__ == "__main__":
    unittest.main()
