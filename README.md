# Warehouse robot path planning

COMP 3106 A final project. On a grid with walls and hazardous tiles, how many extra moves does a robot need to stay within an exposure budget? Three A* planners solve the same map. One minimizes distance, one minimizes distance plus a penalty for exposure, and one finds the shortest route within the budget.

## Run the demo

Use Python 3.11 or newer. All commands run from the repository root and use the Python standard library.

```sh
python -m warehouse.demo run --case detour --budget 0
```

The direct route takes four moves and accumulates three units of exposure. With a budget of zero, the shortest feasible route takes six moves. To change the budget while the demo is running, use the interactive version and enter `3`. Enter `q` to quit.

```sh
python -m warehouse.demo live --case detour --budget 0
```

## Check the results

```sh
python -m unittest discover -v
python -m warehouse.evaluate all
```

The tests compare the planners with independent reference searches on small maps. The experiment selects the soft penalty weight on 48 development maps, then compares all three planners on 120 held-out maps at three budgets each. The hard-budget planner finds a compliant route in 217 of the 360 cases. In 24 of those 217 cases, meeting the budget requires a longer route.

The experiment writes per-run measurements, summary tables and two figures to `results/`. Start with `results/summary.csv` for counts by planner. The demo reads the supplied weight from `results/locked_lambda.json`, so it can run before the experiment.

The grid model and planners are in `warehouse/model.py` and `warehouse/planners.py`. Map sizes, seeds and budgets are in `experiments/design.json`. The commit history records Codex's work on the implementation.
