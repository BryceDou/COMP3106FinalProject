"""A static four-neighbor grid with exposure charged on entry to each tile."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from random import Random


Position = tuple[int, int]
WALL = -1
WALL_PROBABILITY = 0.18
FIXTURES = {
    "clear": ("S...G", ".###.", "....."),
    "detour": (".....", "S.3.G", ".###."),
    "infeasible": ("#####", "S.2.G", "#####"),
    "blocked": ("..#..", "S.#.G", "..#.."),
    "price": ("S1G", ".#.", ".#.", ".#.", ".#.", "..."),
}


@dataclass(frozen=True)
class Grid:
    cells: tuple[tuple[int, ...], ...]
    start: Position
    goal: Position

    def __post_init__(self) -> None:
        if not self.cells or not self.cells[0]:
            raise ValueError("A grid must contain at least one tile.")
        for row in self.cells:
            if len(row) != len(self.cells[0]):
                raise ValueError("Grid rows must have equal width.")
            if any(type(value) is not int or value < WALL for value in row):
                raise ValueError("Tiles must be walls (-1) or nonnegative integers.")
        for endpoint in (self.start, self.goal):
            if not self.contains(endpoint) or self.penalty(endpoint) != 0:
                raise ValueError("Each endpoint must be a free, zero-penalty tile.")

    def contains(self, pos: Position) -> bool:
        row, col = pos
        return 0 <= row < len(self.cells) and 0 <= col < len(self.cells[0])

    def penalty(self, pos: Position) -> int:
        row, col = pos
        return self.cells[row][col]

    def neighbors(self, pos: Position) -> Iterator[Position]:
        """Yield traversable neighbors in north, east, south, west order."""
        row, col = pos
        for neighbor in ((row - 1, col), (row, col + 1), (row + 1, col), (row, col - 1)):
            if self.contains(neighbor) and self.penalty(neighbor) != WALL:
                yield neighbor


def generate(size: int, density: float, seed: int) -> Grid:
    """Draw one square map without conditioning on reachability.

    Draw wall flag, hazard flag and magnitude for every cell in row-major
    order. A fixed seed retains its wall layout when hazard density changes.
    """
    if type(size) is not int or size < 1:
        raise ValueError("Grid size must be a positive integer.")
    if not 0 <= density <= 1:
        raise ValueError("Hazard density must be between 0 and 1.")
    rng = Random(seed)
    rows = []
    for _ in range(size):
        row = []
        for _ in range(size):
            wall = rng.random() < WALL_PROBABILITY
            hazard = rng.random() < density
            magnitude = rng.randint(1, 3)
            penalty = magnitude if hazard else 0
            row.append(WALL if wall else penalty)
        rows.append(row)
    rows[0][0] = rows[-1][-1] = 0
    return Grid(tuple(tuple(row) for row in rows), (0, 0), (size - 1, size - 1))


def fixture(name: str) -> Grid:
    """Return an instructional map. Digits give the cost of entering a tile."""
    if name not in FIXTURES:
        raise ValueError(f"Unknown fixture {name!r}. Choose from {', '.join(FIXTURES)}.")
    symbols = {"S": 0, "G": 0, ".": 0, "#": WALL}
    cells = []
    endpoints = {}
    for row, line in enumerate(FIXTURES[name]):
        cells.append(tuple(symbols[ch] if ch in symbols else int(ch) for ch in line))
        for col, ch in enumerate(line):
            if ch in ("S", "G"):
                endpoints[ch] = (row, col)
    return Grid(tuple(cells), endpoints["S"], endpoints["G"])


def audit_path(grid: Grid, path: Sequence[Position]) -> tuple[int, int]:
    """Independently verify a returned walk and recompute (moves, exposure)."""
    if not path or path[0] != grid.start or path[-1] != grid.goal:
        raise ValueError("The path must run from the given start to the given goal.")
    exposure = 0
    for index, (row, col) in enumerate(path):
        if not (0 <= row < len(grid.cells) and 0 <= col < len(grid.cells[row])):
            raise ValueError("The path leaves the grid.")
        value = grid.cells[row][col]
        if value < 0:
            raise ValueError("The path enters a wall.")
        if index:
            prev_row, prev_col = path[index - 1]
            if abs(row - prev_row) + abs(col - prev_col) != 1:
                raise ValueError("Every move must be to a cardinally adjacent tile.")
            exposure += value
    return len(path) - 1, exposure
