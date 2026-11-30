# Live demonstration | Risk-budgeted warehouse routing

**Audience and timing.** The audience knows AI search and is seeing this application for the first time. The Dec 7–11 demonstration has eight minutes for the walkthrough and five for technical questions. The student confirms the assigned appointment, rehearses with a microphone and projected terminal, and assigns speaking roles if presenting as a group.

## Before the appointment

Open PowerShell in the project directory, activate the environment from the README, and use a legible monospace font. A width of 115 columns fits the three 12-by-12 overlays side by side. Smaller windows wrap whole panels. Run the following commands to prepare the seeded map and check that the development weight loads. The demo reads local files and runs without network access.

```powershell
python -m warehouse.demo generate --size 12 --density 0.25 --seed 73 --out demo/scenario.json
python -m warehouse.demo run --case detour --budget 0
```

At budget zero, the shortest-distance route has 4 moves and exposure 3. The hard-budget route has 6 moves and exposure 0. The heading should say `development lock`.

## Eight-minute walkthrough

| Time | Action and talking points |
|---|---|
| 0:00–0:50 | Start the live command below on `clear`. A robot drives from S to G. Each cardinal move costs one unit of distance. Entering a numbered tile adds its score to cumulative exposure. Ask how much extra travel is needed to honor a ceiling. Show the square brackets marking the route. All three plans arrive in four moves with zero exposure. |
| 0:50–2:05 | Type `detour`. Trace the shortest route through the tile numbered 3. With a zero cap the constrained search takes six moves around it. Compare the soft objective, which prices exposure, with the hard objective, which enforces the ceiling. Point to “over by 3” and the two extra moves. |
| 2:05–3:15 | Invite a prediction, then enter `3`. The shorter corridor becomes admissible. The hard route saves two moves. The soft route is unchanged because its optimization uses the fixed weight and the cap only grades its output. If time permits, let the TA choose another budget and read the result. |
| 3:15–4:30 | Enter `0`, then `infeasible`. The only corridor crosses a tile numbered 2. Show that a route exists but the cap prevents a compliant arrival. Enter `2` to make that same corridor feasible. Enter `blocked`. A wall now separates both sides and all three planners return no route. Type `q`. |
| 4:30–5:45 | Run the seeded-map command below. All three routes take 22 moves. The shortest-distance route accumulates exposure 13. The other two return exposure 7 and meet the cap. Compare expanded states (24, 74 and 34 respectively). The JSON preserves every tile for replay. This teaching seed is separate from the development and test seeds. |
| 5:45–7:05 | Display the held-out table below. Read compliant returns over all cases, then explain how counting compliant routes only among returned routes changes the denominator. Describe the paired detour on cases where the constrained planner can reach the goal. Use the measured answers below. |
| 7:05–8:00 | Explain how the independent small-map graph checks both feasibility and optimal length. Individual paths are separately audited. Close by connecting the distance trade-off to the cap, and explain that field deployment would require calibrated exposures and a more realistic map model. Stop the walkthrough at eight minutes. |

The exact live command is

```powershell
python -m warehouse.demo live --case clear --budget 0
```

Enter the following lines at the demo prompt, one at a time. A case change keeps the current budget.

```text
detour
3
0
infeasible
2
blocked
q
```

After quitting, use these commands from PowerShell.

```powershell
python -m warehouse.demo run --input demo/scenario.json --budget 7
Import-Csv results/summary.csv | Format-Table method,cases,returned,compliant,returned_over_cap,no_path
```

If live input is inconvenient on the projector, each transition is also available as a single command, for example `python -m warehouse.demo run --case infeasible --budget 0`. A hyphen in the results table means the planner returned no route and the path metrics are undefined.

**Held-out results to explain.** There were 120 test maps and three caps per map. Hard search returned 217 compliant routes in 360 attempts. Its compliance among returned routes was 217/217. Soft search matched that all-case yield, then returned 101 more routes that breached the cap. Distance-only search met the cap in 58/360 cases. On the 217 hard-feasible pairs, 193 could keep the unrestricted shortest distance and 24 required a detour. The mean increase was 0.46 moves, with a maximum of 10. On the 217 pairs where both soft and hard met the cap, soft took more steps in 80 cases. These statements describe this test split.

**Command rehearsal.** A local Windows PowerShell run using Python 3.15.2 timed the two preflight commands together at 0.43 seconds. The scripted live sequence, seeded run and CSV display took 0.41 seconds together with output captured. The additional Q&A case took 0.18 seconds. The run showed every transition and the expected status of both failure cases. These are one-run machine timings with the listed keystrokes piped to standard input. The eight-minute table budgets the student's narration, interaction and screen sharing. The presenter still needs to clock a spoken rehearsal with the equipment for the appointment.

## Five minutes of technical questions

**Optional live answer.** If asked whether the soft planner can miss a feasible route, run this hand-built teaching example. It is outside the development and test sets.

```powershell
python -m warehouse.demo run --case price --budget 0
```

The direct route takes 2 moves and incurs 1 unit of exposure. With the locked weight of 8, its soft cost is 10. The clean detour takes 12 moves and costs 12. Soft search therefore picks the direct route and breaches the cap. Hard search returns the 12-move detour with zero exposure. This example shows why equal compliant counts on the held-out grids were an empirical result.

| Topic | Presenter answer |
|---|---|
| Why Manhattan distance? | Each cardinal move changes Manhattan distance by at most one. Every objective charges at least one per step, so Manhattan distance is a consistent lower bound, including across exposure layers. With nonnegative penalties, the first nonstale goal removed from the priority queue is optimal for the chosen objective. |
| Why store exposure in the state? | Two routes can reach one cell by different distances while consuming different amounts of the cap. A longer prefix with lower exposure may be the only prefix that can still reach the goal. Hard A* stores best distance for each position and exact exposure used. Skipping an over-cap transition is sound because exposure cannot decrease. |
| How does the budget affect cost? | For V free tiles and integer cap B, the expanded graph has at most V(B+1) states and at most four outgoing transitions per state. Heap-based search takes O(V(B+1) log(V(B+1))) worst-case time and O(V(B+1)) space on this grid. The practical search may visit a smaller subset. |
| What does the soft comparison measure? | A soft path minimizes moves plus a fixed weight times exposure. A weight expresses a price per unit of exposure and can still produce an over-budget route. Seven predeclared weights competed on 48 development maps and three caps. Selection maximized compliant returns, broke ties by lower total returned length and then smaller weight. The winning weight was 8, with 86/144 compliant development outcomes. It was fixed for every held-out map. |
| How do you know the hard result is correct? | The oracle materializes vertices for each free tile at every allowed exposure. It builds legal edges directly from the raw matrix and uses Dijkstra to any goal layer. The tests compare both hard-route existence and shortest feasible length on small grids. A separate path audit recomputes endpoint validity, four-neighbor adjacency, walls, length and accumulated exposure. |
| Why keep disconnected cases and compare paired distances? | Return rate counts every attempted map-budget case. Conditional compliance counts returned routes only. Compliant yield counts every attempted case. Each paired hard-vs-shortest detour uses the same map and cap where a hard route exists. Omitted distances on infeasible cases stay visible as no-route counts. |
| Which assumptions affect the conclusion? | Penalties are synthetic additive scores on a static grid. A score of 3 records three simulation units. The shortest route may have several equal-length alternatives, so the reported exposure of one tied baseline depends on tie-breaking. Repeated caps on a map share that map. A useful extension compares structured warehouse layouts and calibrated, time-varying penalties. |
