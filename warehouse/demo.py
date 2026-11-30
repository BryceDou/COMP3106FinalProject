"""Offline CLI for generating a scenario and comparing routes under a live budget."""

import argparse
import json
import math
import shutil
from pathlib import Path

from .model import FIXTURES, WALL, WALL_PROBABILITY, Grid, audit_path, fixture, generate
from .planners import solve


LOCK_FILE = Path(__file__).resolve().parents[1] / "results" / "locked_lambda.json"
METHODS = {"shortest": "Shortest distance", "soft": "Soft penalty", "hard": "Hard budget"}


def load_scenario(path: Path) -> Grid:
    data = json.loads(path.read_text(encoding="utf-8"))
    try:
        cells = tuple(tuple(row) for row in data["cells"])
        start, goal = tuple(data["start"]), tuple(data["goal"])
        if any(len(p) != 2 or any(type(v) is not int for v in p) for p in (start, goal)):
            raise ValueError("Endpoints must be integer coordinate pairs.")
        return Grid(cells, start, goal)
    except (KeyError, TypeError) as error:
        raise ValueError("Scenario JSON must contain cells, start and goal.") from error


def write_scenario(args) -> None:
    grid = generate(args.size, args.density, args.seed)
    data = {"size": args.size, "density": args.density, "seed": args.seed,
            "wall_probability": WALL_PROBABILITY, "start": grid.start,
            "goal": grid.goal, "cells": grid.cells}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {args.size} x {args.size} map, density {args.density:g}, seed {args.seed} to {args.out}")


def resolve_weight(weight: float | None) -> tuple[float, str]:
    if weight is None:
        if not LOCK_FILE.is_file():
            raise ValueError("Run the development tuning command in the README or supply --weight.")
        weight = json.loads(LOCK_FILE.read_text(encoding="utf-8"))["lambda"]
        source = "development lock"
    else:
        source = "manual override"
    if not isinstance(weight, (int, float)) or not math.isfinite(weight) or weight < 0:
        raise ValueError("The soft penalty weight must be finite and nonnegative.")
    return weight, source


def overlay(grid: Grid, path) -> list[str]:
    route = set(path or ())
    width = 2 + max(len(str(max(0, value))) for row in grid.cells for value in row)
    rows = []
    for r, row in enumerate(grid.cells):
        tiles = []
        for c, value in enumerate(row):
            pos = (r, c)
            if pos == grid.start == grid.goal:
                tile = "SG"
            elif pos == grid.start or pos == grid.goal:
                tile = "S" if pos == grid.start else "G"
            elif value == WALL:
                tile = "#"
            else:
                floor = str(value) if value else "."
                tile = f"[{floor}]" if pos in route else floor
            tiles.append(tile.center(width))
        rows.append("".join(tiles))
    return rows


def show(grid: Grid, name: str, budget: int, weight: float, source: str) -> None:
    if budget < 0:
        raise ValueError("Budget must be a nonnegative integer.")
    print(f"\n{name}  |  budget {budget}  |  soft weight {weight:g} ({source})")
    print(f"{'Planner':<18} {'Moves':>6} {'Exposure':>9} {'Expanded':>9}   Budget outcome")
    panels = []
    results = {}
    for method, title in METHODS.items():
        result = solve(grid, method, budget, weight)
        results[method] = result
        length, exposure, status = "-", "-", "no route"
        if result.path is not None:
            moves, score = audit_path(grid, result.path)
            if (moves, score) != (result.length, result.exposure):
                raise RuntimeError(f"Reported metrics differ from route audit for {title}.")
            length, exposure = str(moves), str(score)
            status = "within cap" if score <= budget else f"over by {score - budget}"
        print(f"{title:<18} {length:>6} {exposure:>9} {result.expanded:>9}   {status}")
        panels.append([title, *overlay(grid, result.path)])

    print("\nS start   G goal   # wall   . floor   digit exposure   [ ] route tile")
    width = max(len(line) for panel in panels for line in panel)
    columns = max(1, (shutil.get_terminal_size((100, 24)).columns + 3) // (width + 3))
    for first in range(0, len(panels), columns):
        print()
        for lines in zip(*panels[first:first + columns]):
            print("   ".join(line.ljust(width) for line in lines).rstrip())
    shortest, hard = results["shortest"], results["hard"]
    if shortest.path is None:
        print("Start and goal are disconnected.")
    elif hard.path is None:
        print("Start and goal are connected. Every route exceeds this cap.")
    else:
        extra = hard.length - shortest.length
        print(f"Minimum extra moves to meet this budget = {extra}.")


def run(args) -> None:
    grid = load_scenario(args.input) if args.input else fixture(args.case)
    name = str(args.input) if args.input else args.case
    budget = args.budget
    weight, source = resolve_weight(args.weight)
    while True:
        show(grid, name, budget, weight, source)
        if args.command != "live":
            return
        while True:
            try:
                reply = input(f"\nBudget, case ({', '.join(FIXTURES)}), or q > ").strip().lower()
            except EOFError:
                return
            if reply in {"q", "quit"}:
                return
            if reply in FIXTURES:
                grid, name = fixture(reply), reply
                break
            try:
                new_budget = int(reply)
            except ValueError:
                new_budget = -1
            if new_budget >= 0:
                budget = new_budget
                break
            print("Enter a nonnegative whole number, a listed case name, or q.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("generate", help="save a seeded scenario as JSON")
    make.add_argument("--size", type=int, required=True)
    make.add_argument("--density", type=float, required=True, help="hazard probability on open tiles")
    make.add_argument("--seed", type=int, required=True)
    make.add_argument("--out", type=Path, required=True)
    for command, summary in (("run", "compare once"), ("live", "change budgets or fixtures interactively")):
        sub = commands.add_parser(command, help=summary)
        scenarios = sub.add_mutually_exclusive_group()
        scenarios.add_argument("--case", choices=tuple(FIXTURES), default="detour")
        scenarios.add_argument("--input", type=Path, help="scenario JSON from generate")
        sub.add_argument("--budget", type=int, default=0)
        sub.add_argument("--weight", type=float, help="override development-locked soft weight for this run")
    args = parser.parse_args()
    try:
        if args.command == "generate":
            write_scenario(args)
        else:
            run(args)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    main()
