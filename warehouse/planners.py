"""Three A* objectives with a common Manhattan heuristic and tie rule."""

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from math import inf, isfinite

from .model import Grid, Position


State = tuple[Position, int]


@dataclass(frozen=True)
class Result:
    path: tuple[Position, ...] | None
    expanded: int
    length: int | None
    exposure: int | None


def solve(grid: Grid, method: str, budget: int, weight: float = 1.0) -> Result:
    """Search for minimum distance, penalized cost, or budget-feasible distance.

    A baseline stores one label per position (the resource key stays zero).
    Hard A* treats each position/exposure pair as a distinct state. Priorities
    break ties by smaller Manhattan distance, then FIFO insertion order.
    Expanded counts all nonstale heap pops, including a selected goal.
    """
    if method not in ("shortest", "soft", "hard"):
        raise ValueError("Use method 'shortest', 'soft', or 'hard'.")
    if type(budget) is not int or budget < 0:
        raise ValueError("Budget must be a nonnegative integer.")
    if weight < 0 or (not isinstance(weight, int) and not isfinite(weight)):
        raise ValueError("Weight must be finite and nonnegative.")

    goal_row, goal_col = grid.goal
    # Scale the weighted objective and its heuristic by the same positive
    # denominator. Exact integer priorities avoid overflow and lost unit costs
    # for extreme but finite soft weights, preserving the order of paths.
    penalty_price, step_price = weight.as_integer_ratio() if method == "soft" else (0, 1)

    def heuristic(position: Position) -> int:
        return step_price * (abs(position[0] - goal_row) + abs(position[1] - goal_col))

    source: State = (grid.start, 0)
    best = {source: 0}
    parent: dict[State, State] = {}
    sequence = count()
    initial_h = heuristic(grid.start)
    frontier = [(initial_h, initial_h, next(sequence), 0, source)]
    expanded = 0
    while frontier:
        _, _, _, cost, state = heappop(frontier)
        if cost != best[state]:
            continue
        expanded += 1
        position, used = state
        if position == grid.goal:
            path = [position]
            while state != source:
                state = parent[state]
                path.append(state[0])
            path.reverse()
            exposure = sum(grid.penalty(tile) for tile in path[1:])
            return Result(tuple(path), expanded, len(path) - 1, exposure)

        for neighbor in grid.neighbors(position):
            penalty = grid.penalty(neighbor)
            new_used = used + penalty if method == "hard" else 0
            if new_used > budget:
                continue
            successor = (neighbor, new_used)
            new_cost = cost + step_price + penalty_price * penalty
            if new_cost >= best.get(successor, inf):
                continue
            best[successor] = new_cost
            parent[successor] = state
            h = heuristic(neighbor)
            heappush(frontier, (new_cost + h, h, next(sequence), new_cost, successor))
    return Result(None, expanded, None, None)
