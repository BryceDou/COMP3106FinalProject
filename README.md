# Risk-budgeted path planning for a simulated warehouse robot

How many extra steps does a robot need to stay under an exposure cap? This COMP 3106 A project compares shortest-distance A*, soft-penalty A*, and A* over position and exposure used. The simulation, evaluation, figures and interactive terminal demo run offline with Python's standard library.

Across 360 held-out map-budget cases, the exact planner returned 217 compliant routes. Of these, 193 matched the unrestricted shortest distance and 24 required a detour. The development-tuned soft planner met the cap in the same 217 cases and returned 101 additional routes that exceeded it. [Full report](output/pdf/COMP3106_Report.pdf) · [New proposal](output/pdf/COMP3106_Proposal.pdf) · [Rubric and submission status](RUBRIC.md) · [Presenter guide](DEMO.md)

## Install and run a first case

From the project root in PowerShell, create a Python 3.11+ virtual environment. Prepending its Scripts directory makes the following commands use the isolated interpreter in this shell. On macOS or Linux the equivalent activation command is `source .venv/bin/activate`.

```powershell
python -m venv .venv
$env:Path = (Resolve-Path .venv/Scripts).Path + [IO.Path]::PathSeparator + $env:Path
python --version
python -m warehouse.demo run --case detour --budget 0
```

The output prints three route overlays. Square brackets mark the path, digits give the penalty for entering a tile, and `#` marks a wall. With the supplied development lock (weight 8), the expected result is

| Planner | Moves | Exposure | Budget 0 |
|---|---:|---:|---|
| Shortest distance | 4 | 3 | Over by 3 |
| Soft penalty | 6 | 0 | Within cap |
| Hard budget | 6 | 0 | Within cap |

## Generate, replay and interact

```powershell
python -m warehouse.demo generate --size 12 --density 0.25 --seed 73 --out demo/scenario.json
python -m warehouse.demo run --input demo/scenario.json --budget 7
python -m warehouse.demo live --case clear --budget 0
```

The generator saves settings, cells and endpoints. On seed 73, the three planners take 22 moves and accumulate exposures of 13, 7 and 7, respectively. In the live prompt, enter `detour` and then `3` to open the shorter aisle. Enter `infeasible` at budget 1 for a connected but unaffordable corridor, or `blocked` for disconnected endpoints. The `price` fixture at budget 0 demonstrates a soft route that misses an available compliant detour. Enter `q` to quit. See the presenter guide for the exact eight-minute sequence, five-minute Q&A and measured command timings.

## Reproduce the experiment

```powershell
python -m unittest discover -v
python -m warehouse.evaluate tune
python -m warehouse.evaluate test
python -m warehouse.evaluate figures
```

An equivalent complete run into a fresh output directory is

```powershell
python -m warehouse.evaluate all --output tmp/replay
```

The three stages default to `results/`. Staged runs into a custom directory use the same `--output` value for every stage. Tuning evaluates seven weights on 48 development maps and saves the winner and source fingerprints. Testing reads that lock, evaluates 120 distinct held-out maps under three preset caps each, and saves all 1,080 planner outcomes. The 3,240 wall-clock trials rotate planner order. Figures regenerate from the saved CSVs. Re-running the default pipeline refreshes the recorded timings. All route outcomes, expansion counts and paired comparisons are deterministic for the checked implementation and settings.

| Output | Contents |
|---|---|
| [Design](experiments/design.json) and [metric definitions](experiments/metrics.md) | Seed formulas, factor levels, cap values, selection rule, comparison populations and denominators. |
| [Development scores](results/tuning.csv) and [locked weight](results/locked_lambda.json) | Scores at each candidate and the selected weight. |
| [Raw test runs](results/test_runs.csv) and [provenance](results/provenance.json) | Map hashes, seeds, outcomes, route metrics, queue expansions, individual timings, platform and code fingerprints. |
| [Overall](results/summary.csv), [by cap](results/caps.csv) and [by condition](results/conditions.csv) | Return rate, compliance given return, compliant yield, failures and medians. |
| [Paired cases](results/pairs.csv), [per-map detours](results/by_map.csv) and [paired statistics](results/paired_summary.json) | Distance/exposure differences, missing comparisons, spread across maps and caps. |
| [Compliance figure](results/compliance.svg) and [detour figure](results/detour.svg) | Standalone vector figures for the held-out data. Open in a browser offline. |

## Code and correctness

- [Grid and fixtures](warehouse/model.py) define the four-neighbor model, independent tile draws and entry penalties. Endpoints are free and have zero penalty. All three searches receive the same grid.
- [Planners](warehouse/planners.py) share heap search and a Manhattan lower bound. The hard planner retains separate labels for each reachable exposure at a cell. The soft planner uses an exactly scaled integer priority for the supplied weight.
- [Reference search](warehouse/oracle.py) builds a full resource-expanded graph independently from the raw cells and runs Dijkstra. [Planner tests](tests/test_planners.py) check 288 hard-search results and 80 baseline objectives, plus route audits, fixtures and edge cases. [Fixed-price counterexample](tests/test_price_example.py) checks the additional teaching fixture.
- [Evaluation](warehouse/evaluate.py) validates every returned route and checks optimality inequalities, seed separation and agreement across timing repetitions. [Figure code](warehouse/figures.py) reads saved results. [Terminal demo](warehouse/demo.py) shows routes and allows live changes.

## Rebuild the course PDFs

The PDFs and editable Python sources are included. Only PDF generation requires an additional package. In the activated environment, run

```powershell
python -m pip install -r report/requirements.txt
python -m report.build all
```

Use `python -m report.build proposal` or `python -m report.build report` to regenerate one document. The report uses data from `results/` and checks its illustrated path against the measured CSV row. Both PDFs are written to `output/pdf/`.

To fill the front matter, create `report/student.local.json` using the structure below. Replace the empty values with verified information. List every member, or one entry for an individual project. For a group, the contribution statement should identify each member's work and address significant and approximately equal participation. For an individual project the builder omits that section. Use the verified GitHub repository URL and rebuild the PDFs.

```json
{
  "members": [{"name": "", "student_number": ""}],
  "contributions": "",
  "github_url": ""
}
```

The workspace began without a Git repository or remote. The local history records preparation by Codex under its own authorship. The student supplies the GitHub repository, reviews the visibility of any files containing student numbers, and confirms the actual contribution history. The new November 30 proposal does not establish an earlier Brightspace submission.
