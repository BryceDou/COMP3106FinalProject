import math
import unittest

from warehouse.model import Grid, audit_path, fixture, generate
from warehouse.oracle import shortest_feasible_length
from warehouse.planners import solve


def baseline_reference(grid, weight):
    """Bellman-Ford relaxation directly on the raw tiles for baseline tests."""
    tiles = {(r, c): penalty for r, row in enumerate(grid.cells)
             for c, penalty in enumerate(row) if penalty >= 0}
    # Build edges by pairwise Manhattan distance, independent of Grid.neighbors.
    edges = [(u, v, 1 + weight * tiles[v]) for u in tiles for v in tiles
             if abs(u[0] - v[0]) + abs(u[1] - v[1]) == 1]
    dist = {v: math.inf for v in tiles}
    dist[grid.start] = 0
    for _ in range(len(tiles) - 1):
        changed = False
        for u, v, edge_cost in edges:
            if dist[u] + edge_cost < dist[v]:
                dist[v] = dist[u] + edge_cost
                changed = True
        if not changed:
            break
    return dist[grid.goal]


class PlannerTests(unittest.TestCase):
    def verify_result(self, grid, result):
        if result.path is None:
            self.assertIsNone(result.length)
            self.assertIsNone(result.exposure)
        else:
            self.assertEqual(audit_path(grid, result.path), (result.length, result.exposure))
        self.assertGreaterEqual(result.expanded, 1)

    def test_fixture_outcomes(self):
        expected = [
            ("clear", 0, (4, 0), (4, 0), (4, 0)),
            ("detour", 2, (4, 3), (6, 0), (6, 0)),
            ("detour", 3, (4, 3), (6, 0), (4, 3)),
            ("infeasible", 1, (4, 2), (4, 2), (None, None)),
            ("infeasible", 2, (4, 2), (4, 2), (4, 2)),
            ("blocked", 9, (None, None), (None, None), (None, None)),
        ]
        for name, budget, *objectives in expected:
            grid = fixture(name)
            for method, outcome in zip(("shortest", "soft", "hard"), objectives):
                with self.subTest(name=name, budget=budget, method=method):
                    result = solve(grid, method, budget, weight=1)
                    self.verify_result(grid, result)
                    self.assertEqual((result.length, result.exposure), outcome)
            self.assertEqual(shortest_feasible_length(grid, budget), objectives[-1][0])

    def test_longer_prefix_must_survive_at_a_merge(self):
        grid = Grid(((0, 0, 0, -1, -1), (0, 2, 0, 1, 0)), (1, 0), (1, 4))
        # Both prefixes can reach (1,2). Only the longer clean prefix leaves
        # enough budget for the compulsory hazard directly before the goal.
        result = solve(grid, "hard", 2)
        self.verify_result(grid, result)
        self.assertEqual((result.length, result.exposure), (6, 1))
        self.assertEqual(shortest_feasible_length(grid, 2), 6)

    def test_small_maps_against_explicit_dijkstra(self):
        for size in (3, 4, 5, 6):
            for seed in range(12):
                grid = generate(size, 0.45, seed)
                previous = math.inf
                for budget in (0, 1, 2, 3, 5, 8):
                    with self.subTest(size=size, seed=seed, budget=budget):
                        expected = shortest_feasible_length(grid, budget)
                        result = solve(grid, "hard", budget)
                        self.verify_result(grid, result)
                        self.assertEqual(result.length, expected)
                        distance = math.inf if result.path is None else result.length
                        self.assertLessEqual(distance, previous)
                        if result.path is not None:
                            self.assertLessEqual(result.exposure, budget)
                        previous = distance

    def test_baseline_objectives_against_bellman_ford(self):
        for seed in range(20):
            grid = generate(5, 0.4, seed)
            for method, weight in (("shortest", 0), ("soft", 0), ("soft", 0.5), ("soft", 3)):
                with self.subTest(seed=seed, method=method, weight=weight):
                    optimum = baseline_reference(grid, weight)
                    result = solve(grid, method, 0, weight=weight)
                    self.verify_result(grid, result)
                    measured = math.inf if result.path is None else result.length + weight * result.exposure
                    self.assertEqual(measured, optimum)

    def test_single_tile_and_pop_definition(self):
        grid = generate(1, 1, 17)
        for method in ("shortest", "soft", "hard"):
            result = solve(grid, method, 0)
            self.verify_result(grid, result)
            self.assertEqual((result.path, result.length, result.exposure, result.expanded),
                             (((0, 0),), 0, 0, 1))
        self.assertEqual(shortest_feasible_length(grid, 0), 0)

    def test_extreme_finite_weights_preserve_soft_objective(self):
        # A required hazard remains traversable even when its priced cost
        # would overflow a float. A tiny positive price still breaks a tie.
        forced = fixture("infeasible")
        result = solve(forced, "soft", 0, weight=1e308)
        self.verify_result(forced, result)
        self.assertEqual((result.length, result.exposure), (4, 2))
        tied = Grid(((0, 1), (0, 0)), (0, 0), (1, 1))
        result = solve(tied, "soft", 0, weight=5e-324)
        self.verify_result(tied, result)
        self.assertEqual((result.length, result.exposure), (2, 0))

    def test_route_audit_handles_invalid_steps_and_repeated_entries(self):
        grid = Grid(((0, 2, 0), (0, -1, 0)), (0, 0), (0, 2))
        walk = ((0, 0), (0, 1), (0, 0), (0, 1), (0, 2))
        self.assertEqual(audit_path(grid, walk), (4, 4))
        for path in (
            (), ((0, 0),), ((0, 1), (0, 2)), ((0, 0), (0, 2)),
            ((0, 0), (1, 0), (1, 1), (1, 2), (0, 2)),
            ((0, 0), (-1, 0), (-1, 1), (-1, 2), (0, 2)),
        ):
            with self.subTest(path=path), self.assertRaises(ValueError):
                audit_path(grid, path)

    def test_generator_control(self):
        grid = generate(10, 0.25, 99)
        self.assertEqual(grid, generate(10, 0.25, 99))
        low, high = (generate(10, density, 99) for density in (0.0, 1.0))
        for r in range(10):
            for c in range(10):
                self.assertEqual(low.cells[r][c] == -1, high.cells[r][c] == -1)
                if (r, c) not in (high.start, high.goal) and high.cells[r][c] != -1:
                    self.assertIn(high.cells[r][c], (1, 2, 3))
                    self.assertEqual(low.cells[r][c], 0)

    def test_invalid_inputs(self):
        grid = fixture("clear")
        for invalid in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                solve(grid, "hard", invalid)
            with self.assertRaises(ValueError):
                shortest_feasible_length(grid, invalid)
        for invalid in (-0.5, math.inf, math.nan):
            with self.assertRaises(ValueError):
                solve(grid, "soft", 0, invalid)
        with self.assertRaises(ValueError):
            generate(0, 0.2, 1)
        with self.assertRaises(ValueError):
            generate(3, 1.1, 1)
        with self.assertRaises(ValueError):
            Grid(((1, 0),), (0, 0), (0, 1))
        with self.assertRaises(ValueError):
            Grid(((0, 0), (0,)), (0, 0), (1, 0))


if __name__ == "__main__":
    unittest.main()
