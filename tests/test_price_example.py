import unittest

from warehouse.model import audit_path, fixture
from warehouse.oracle import shortest_feasible_length
from warehouse.planners import solve


class SoftPriceExampleTests(unittest.TestCase):
    def test_fixed_price_can_miss_a_feasible_detour(self):
        grid = fixture("price")
        for method, expected in (("shortest", (2, 1)), ("soft", (2, 1)), ("hard", (12, 0))):
            with self.subTest(method=method):
                result = solve(grid, method, budget=0, weight=8)
                self.assertIsNotNone(result.path)
                self.assertEqual(audit_path(grid, result.path), expected)
                self.assertEqual((result.length, result.exposure), expected)
        self.assertEqual(shortest_feasible_length(grid, budget=0), 12)
