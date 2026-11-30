"""Small-map correctness oracle that builds the complete resource-layer graph."""

from heapq import heappop, heappush
from math import inf

from .model import Grid


def shortest_feasible_length(grid: Grid, budget: int) -> int | None:
    """Run Dijkstra from the start to any goal layer in an explicit graph.

    Construct all vertices and edges before searching, including unreachable
    layers. Read the raw tile matrix independently of the planner's neighbor,
    heuristic, feasibility, and predecessor routines. Use only on small maps.
    """
    if type(budget) is not int or budget < 0:
        raise ValueError("Budget must be a nonnegative integer.")
    height = len(grid.cells)
    width = len(grid.cells[0])
    graph: dict[tuple[int, int, int], list[tuple[int, int, int]]] = {}
    for r in range(height):
        for c in range(width):
            if grid.cells[r][c] < 0:
                continue
            adjacent = ((r, c - 1), (r, c + 1), (r - 1, c), (r + 1, c))
            for layer in range(budget + 1):
                edges = []
                for nr, nc in adjacent:
                    if 0 <= nr < height and 0 <= nc < width:
                        tile = grid.cells[nr][nc]
                        if 0 <= tile <= budget - layer:
                            edges.append((nr, nc, layer + tile))
                graph[r, c, layer] = edges

    start_vertex = (*grid.start, 0)
    distances = {start_vertex: 0}
    queue = [(0, start_vertex)]
    while queue:
        distance, vertex = heappop(queue)
        if distance != distances[vertex]:
            continue
        if vertex[:2] == grid.goal:
            return distance
        for successor in graph[vertex]:
            candidate = distance + 1
            if candidate < distances.get(successor, inf):
                distances[successor] = candidate
                heappush(queue, (candidate, successor))
    return None
