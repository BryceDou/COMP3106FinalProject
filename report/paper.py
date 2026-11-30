"""Prepare the TA report from the saved test measurements and planner paths."""

import csv
import json
from collections import Counter

from reportlab.lib import colors

from warehouse.model import fixture, generate
from warehouse.planners import solve
from .layout import Document, INK, MARGIN, MUTED, ROOT, TEAL, front_matter, link


RESULTS = ROOT / "results"
NAMES = {"shortest": "Distance", "soft": "Soft penalty", "hard": "Hard budget"}


def rows(name):
    with (RESULTS / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def read_json(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def introduction(doc, gap, hard, soft):
    doc.begin("Risk-budgeted path planning for a simulated warehouse robot")
    front_matter(doc, report=True)
    doc.heading("How much farther must a robot travel to stay within a cap?")
    doc.para("Consider a robot dispatched from one corner of a warehouse to another. A short aisle may pass several spill-prone tiles. Taking a longer aisle can avoid them. A third possibility matters to the dispatcher: the goal is reachable, but every trip would exceed the allowed exposure. The planner must be able to report that outcome.")
    doc.para("This study models one trip on a known grid. A move counts as one step. Each entry to a marked tile adds its integer penalty to the trip's exposure score. A dispatcher chooses the maximum total score. Exposure units represent an invented planning preference. Interpreting them as incident probabilities would require observations and a calibrated risk model.")
    doc.heading("Study objectives")
    doc.para("First, find the shortest budget-feasible route or establish that none exists. Second, measure how often a distance-only route or a route chosen with a fixed exposure price meets the same cap. Third, quantify the extra travel on matched trips and the computation each method requires.")
    doc.heading("Main findings")
    doc.para(f"Of {hard['cases']} held-out map-budget pairs, {hard['returned']} admitted a route within the cap. The exact planner met the cap on every return. The tuned soft planner matched its compliant coverage on these maps and also returned {soft['returned_over_cap']} routes that exceeded their cap. On feasible trips the exact planner added {gap['mean']:.2f} steps on average over the unrestricted shortest distance. Only {gap['positive_count']} trips required a longer route.")
    doc.para("For a dispatcher, the consequence depends on what the cap means. An exposure price can select a particularly clean route. A hard allowance lets the robot spend the allowance when it saves travel and gives the dispatcher an explicit infeasibility result.")
    doc.end()


def methods(doc):
    doc.begin("Prior work and search formulation")
    doc.heading("Where this comparison fits")
    doc.para("Wurman, D'Andrea and Mountz [1] describe a warehouse system coordinating many robots that move inventory. That application motivates routing, while this experiment isolates the choice between distance and exposure for one robot. Its results say nothing about fleet throughput.")
    doc.para("Hart, Nilsson and Raphael [2] supply the heuristic search framework. Dijkstra's least-distance search [3] gives an independent reference when the constrained problem is written out as a finite graph. Both optimize a single accumulated cost on the graph they are given. Choosing that graph is the central modeling decision here.")
    doc.para("Handler and Zang [4] use a Lagrangian relaxation to help solve a constrained shortest-path problem. A fixed price on exposure resembles one weighted subproblem. Their dual algorithm uses the relaxation within a larger procedure. Our soft baseline uses one development-selected price and returns the resulting route. Hassin [5] studies approximation schemes for the restricted shortest-path problem. The modest integer budgets here make exact solutions practical, giving an exact distance against which to score the soft baseline.")
    doc.para("Dumitrescu and Boland [6] compare scaling and label-setting algorithms and show that preprocessing can reduce time and memory. This study holds the search implementation and heuristic fixed to examine a different outcome: how often the same simulated trips are compliant and how much distance they require. The contribution is this reproducible comparison and its failure accounting. The search algorithms themselves are established.")
    doc.heading("Three objectives on the same grid")
    doc.table(["Planner", "Priority g + h and state"], [
        ["Distance", "One label per position. Accumulated cost g is the number of moves L. This gives a lower bound on the length of any cap-feasible trip."],
        ["Soft penalty", "One label per position. With exposure E, g = L + w × E. Entering a tile of penalty p costs 1 + w × p. The budget is used to score the returned path."],
        ["Hard budget", "One label for each (row, column, exposure used). Start at exposure zero. Entering a tile adds its penalty. Drop the move if its new exposure exceeds B. On retained transitions g increases by one."],
    ], [100, 410])
    doc.para("Two arrivals at the same cell can leave different exposure allowances for the rest of the trip. Discarding the longer prefix can lose the only feasible completion. The hard planner retains distinct exposure levels. Parent pointers reconstruct the route after the first goal label is popped. For soft weights, scaling both g and h by the weight's exact denominator preserves priorities using integer arithmetic.")
    doc.end()


def design(doc, lock):
    doc.begin("Search guarantees and experiment design")
    doc.heading("Why the first goal gives the desired optimum")
    doc.para("Let h be the Manhattan distance to the goal. Each cardinal move changes h by at most one, and every edge costs at least one. Thus h(u) is at most c(u,v) + h(v), including on the resource-expanded graph. With h(goal) = 0, this makes h consistent and admissible. Nonnegative penalties make every prefix of a feasible route affordable. Each such route therefore appears in the layer graph, and every path to a goal layer obeys the budget. A* returns an optimal route for its own objective. Exhaustion of the hard search proves infeasibility on this finite model.")
    doc.para("For V traversable cells and integer budget B, the hard graph has at most N = V(B + 1) states and at most 4N directed edges. With a binary heap, worst-case time is O(N log N) and memory O(N), including heap entries on a bounded-degree grid. Baselines replace N with V. Growth with the numerical value of B is pseudo-polynomial. The implementation generates successors on demand, skips stale queue entries, and breaks priority ties by lower h, then insertion order. Neighbor order is north, east, south, west.")
    doc.heading("Seeded environment")
    doc.para("For each cell in row-major order, a seeded Python generator draws a wall flag (probability 0.18), a hazard flag, and a uniformly sampled integer from 1 to 3. A free hazardous tile takes that integer penalty. All other free tiles cost zero exposure. Start and goal occupy opposite corners and are reset to zero. There are no diagonal moves, connectivity repairs or rejected maps. Revisits incur the entry penalty again.")
    doc.table(["Design choice", "Values fixed before test evaluation"], [
        ["Map settings", "Sides of 12, 24 or 36 cells, crossed with hazard probabilities 0.15 or 0.35. Each of the six settings uses 8 development and 20 held-out maps."],
        ["Seed identity", "Seed = base + 1000 × size index + 100 × density index + replicate index. Indices begin at zero. Development base is 10000 and test base is 50000."],
        ["Caps per map", "Zero, floor((side - 1)/3), and side - 1. The resulting sets are {0,3,11}, {0,7,23} and {0,11,35}. All planners see identical cells and caps."],
    ], [108, 402])
    doc.para(f"On 48 development maps, choose among weights 0, 0.25, 0.5, 1, 2, 4 and 8 by maximizing compliant returns across all three caps. Break ties by total returned length, then smaller weight. Weight {lock['lambda']} won with {lock['scores']['compliant']}/144 compliant cases. The evaluation saved that choice before opening test maps. All 120 held-out maps contribute three observations each.")
    doc.end()


def validation(doc, sums, platform_info):
    doc.begin("Correctness, coverage and search effort")
    doc.heading("Independent checks")
    doc.para("For each free cell and resource level, the reference implementation builds an explicit adjacency list directly from the raw tile matrix. Dijkstra searches that graph with unit edges and no heuristic. Hard A* agreed on feasibility and optimal length in 288 comparisons across 48 grids of side 3–6 and six budgets. Eighty further baseline comparisons checked objective values against independent Bellman-Ford relaxations. Regression cases include a longer prefix that alone can finish, a one-tile trip, and repeated entry to a hazard.")
    doc.para("For each returned test route an external audit checked endpoints, bounds, wall avoidance and cardinal adjacency, then recomputed length and exposure. Across repeated runs the paths and expansions agreed. The large-grid labels for disconnected and budget-infeasible cases come from the distance and exact hard searches. The exhaustive reference is used on small maps.")
    doc.heading("Table 1. What each planner returned")
    outcome_rows = []
    effort_rows = []
    for method, name in NAMES.items():
        s = sums[method]
        counts = [f"{s['returned']}/{s['cases']}", f"{s['compliant']}/{s['returned']}", f"{s['compliant']}/{s['cases']}"]
        rates = [s[k] for k in ("return_rate", "compliance_given_return", "compliant_yield")]
        outcome_rows.append([name, *[f"{c} ({float(rate):.1%})" for c, rate in zip(counts, rates)]])
        effort_rows.append([name, *[f"{float(s[k]):g}" for k in ("median_length_returned", "median_exposure_returned", "median_expanded_all")],
                            f"{float(s['median_runtime_ms_all']):.3f}"])
    doc.table(["Planner", "Returned / all", "Compliant / returned", "Compliant / all"], outcome_rows, [95, 130, 151, 134])
    h = sums["hard"]
    doc.para(f"Of {h['no_path']} hard-search failures, {h['disconnected_cases']} cases had disconnected endpoints (14 maps at three caps). In the other {h['budget_infeasible_cases']}, a geometric path existed but every route exceeded that case's allowance. Both baselines issued routes for those connected cases.")
    doc.heading("Table 2. Typical route and computation")
    doc.table(["Planner", "Moves", "Exposure", "Expanded", "Runtime (ms)"], effort_rows, [110, 78, 90, 104, 128])
    doc.caption("Moves and exposure are medians over returned routes. Expansions and runtime are medians over all 360 cases per planner. An expansion counts a nonstale pop, including the goal. Each case runtime is the median of three solver calls in rotated order, including path reconstruction and excluding map generation, external audits and file I/O. Machine timings vary.")
    doc.caption(f"Recorded environment: Python {platform_info['python'].split()[0]}, {platform_info['platform']}, {platform_info['machine']}.")
    doc.end()


def panels(doc, grid, routes):
    """Draw two exact grid overlays, each with a measured result label."""
    cell = 15
    wall = colors.HexColor("#4a5965")
    hazard = colors.HexColor("#f5d3a5")
    for i, (label, result) in enumerate(routes):
        x = MARGIN + 20 + 258*i
        y = doc.y - 24
        doc.pdf.setFillColor(INK)
        doc.pdf.setFont("Helvetica-Bold", 11)
        doc.pdf.drawString(x, doc.y - 10, label)
        for r, values in enumerate(grid.cells):
            for c, value in enumerate(values):
                xx, yy = x + c * cell, y - (r + 1) * cell
                doc.pdf.setFillColor(wall if value < 0 else hazard if value else colors.white)
                doc.pdf.setStrokeColor(colors.HexColor("#c5d0d4"))
                doc.pdf.setLineWidth(0.45)
                doc.pdf.rect(xx, yy, cell, cell, fill=1, stroke=1)
        doc.pdf.setStrokeColor(TEAL)
        doc.pdf.setLineWidth(2.75)
        path = doc.pdf.beginPath()
        for step, (r, c) in enumerate(result.path):
            point = x + (c + 0.5) * cell, y - (r + 0.5) * cell
            if step == 0:
                path.moveTo(*point)
            else:
                path.lineTo(*point)
        doc.pdf.drawPath(path)
        for (r, c), tag in ((grid.start, "S"), (grid.goal, "G")):
            xx, yy = x + (c + 0.5)*cell, y - (r + 0.5)*cell
            doc.pdf.setFillColor(TEAL)
            doc.pdf.circle(xx, yy, 7, stroke=0, fill=1)
            doc.pdf.setFillColor(colors.white)
            doc.pdf.setFont("Helvetica-Bold", 10)
            doc.pdf.drawCentredString(xx, yy-3.5, tag)
        doc.pdf.setFillColor(MUTED)
        doc.pdf.setFont("Helvetica", 10)
        doc.pdf.drawString(x, y-len(grid.cells)*cell-15, f"{result.length} moves  /  {result.exposure} exposure")
    doc.y -= 24 + len(grid.cells)*cell + 26


def route_quality(doc, paired, lock, pairs):
    doc.begin("What a hard cap cost in distance")
    extra = paired["all_feasible_hard_vs_shortest"]["hard_extra_steps_vs_shortest"]
    pct = paired["all_feasible_hard_vs_shortest"]["hard_extra_pct_vs_shortest"]
    exposure = paired["all_feasible_hard_vs_shortest"]["hard_exposure_saved_vs_shortest"]
    other = paired["both_compliant_hard_soft"]
    soft_len = other["soft_extra_steps_vs_hard"]
    soft_exp = other["hard_minus_soft_exposure"]
    maps = paired["per_map_mean_detour"]
    doc.para(f"Pair each feasible hard route with the distance baseline on its own map and cap. The hard route matched the unrestricted length in {extra['n'] - extra['positive_count']}/{extra['n']} cases. Extra distance ranged from {extra['min']} to {extra['max']} steps (median {extra['median']}, middle half {extra['q1']:g}–{extra['q3']:g}). The mean was {extra['mean']:.2f} steps, or {pct['mean']:.2f}% averaging the percentage detour per case. Exposure fell by {exposure['mean']:.2f} units on average relative to the particular shortest route returned.")
    doc.para(f"Comparing hard and soft only where both complied gave {soft_len['n']} pairs. Soft took more steps in {soft_len['positive_count']} cases, averaging {soft_len['mean']:.2f} extra steps across all pairs. It also used {soft_exp['mean']:.2f} fewer exposure units on average. Both behaviors follow from a fixed price that still rewards lower exposure after the cap is met.")
    doc.para(f"Give each map equal weight by averaging hard detours over its feasible caps. Among {maps['n']} eligible maps the median map mean was {maps['median']:g}, the middle half {maps['q1']:g}–{maps['q3']:g}, and the range {maps['min']:g}–{maps['max']:g} steps. Sixteen maps had no feasible cap. Counting them as zero detours would understate the cost of requiring a feasible route.")
    example = next(r for r in pairs if r["seed"] == "50119" and r["cap_level"] == "tight")
    grid = generate(int(example["size"]), float(example["density"]), int(example["seed"]))
    budget = int(example["budget"])
    routes = []
    for method in ("shortest", "hard"):
        result = solve(grid, method, budget, lock["lambda"])
        if (result.length, result.exposure) != (int(example[method + "_length"]), int(example[method + "_exposure"])):
            raise ValueError("Report route overlay disagrees with saved case.")
        routes.append((NAMES[method] + " A*", result))
    doc.heading("Figure 1. A ten-step detour on one held-out map")
    panels(doc, grid, routes)
    doc.caption("Seed 50119, side 12, hazard probability 0.35, budget 3. Teal lines connect the start (S) and goal (G). Slate cells are walls and amber cells carry positive penalties. The left route crosses seven marked tiles. The route on the right descends the west side, turns north in the interior and crosses just two.")
    doc.para("This map was selected to illustrate the largest relative detour in the test set. The hard route adds ten moves to a 22-move lower bound (45.45%). The tuned soft planner also finds a 32-move route with exposure 3 here.")
    test_runs = rows("test_runs.csv")
    extreme = max((r for r in test_runs if r["method"] == "hard"), key=lambda r: int(r["expanded"]))
    doc.para(f"Search effort also varied. The most expensive hard case by expansions visited {int(extreme['expanded']):,} states (seed {extreme['seed']}, B = {extreme['budget']}) and took {float(extreme['runtime_ms']):.2f} ms on this machine. Table 2's median of 82 expansions conceals that tail.")
    doc.end()


def conditions(doc, pairs, caps, lock):
    doc.begin("When no route meets the budget")
    doc.heading("Table 3. Feasibility as the cap changes")
    levels = ("zero", "tight", "loose")
    cap_rows = []
    for level in levels:
        h = caps[level, "hard"]
        cap_rows.append([level.capitalize(), *[caps[level, m]["compliant"] for m in NAMES],
                         h["budget_infeasible_cases"], h["disconnected_cases"]])
    doc.table(["Cap", "Distance within", "Soft within", "Hard within", "Connected, infeasible", "Disconnected"], cap_rows, [61, 77, 75, 75, 121, 101])
    doc.caption("Each row uses the same 120 maps. The first three counts are compliant returns. The last two explain hard-search failures.")
    counts = Counter((r["size"], r["density"]) for r in pairs if r["status"] == "feasible")
    low = ", ".join(str(counts[n, "0.15"]) for n in ("12", "24", "36"))
    high = ", ".join(str(counts[n, "0.35"]) for n in ("12", "24", "36"))
    doc.para(f"Across the three caps, the feasible counts at sides 12, 24 and 36 were {low} at hazard probability 0.15 and {high} at 0.35 (each count out of 60). The denser settings returned fewer compliant trips in this sample. Settings use different seeds, so individual layouts also vary. Within a given map, relaxing the cap can only expand the set of feasible routes.")
    doc.heading("Table 4. Teaching maps that explain the outcomes")
    cases = []
    for name, cap, why in [
        ("clear", 0, "The direct aisle has no hazard."),
        ("detour", 0, "A clear upper aisle adds two moves."),
        ("detour", 3, "The direct aisle becomes affordable. Soft still prefers the longer aisle."),
        ("infeasible", 1, "The only corridor contains a compulsory two-unit tile."),
        ("blocked", 9, "A wall disconnects the endpoints even with spare budget."),
        ("price", 0, "The soft price favors crossing one marked tile, even though a clean route exists."),
    ]:
        routes = [solve(fixture(name), method, cap, lock["lambda"]) for method in NAMES]
        scores = [f"{r.length} / {r.exposure}" if r.path else "No route" for r in routes]
        cases.append([f"{name.capitalize()} ({cap})", *scores, why])
    doc.table(["Fixture (B)", "Distance", "Soft", "Hard", "Reading the route"], cases, [95, 72, 69, 69, 205])
    doc.caption("Scores give moves / exposure. Raising B from 1 to 2 opens the connected corridor. The blocked map remains disconnected at every cap.")
    doc.para("Price is excluded from both experiment splits. Its shortcut costs 2 + 8 × 1 = 10, below the clean route's cost of 12. A fixed price can violate a feasible cap.")
    doc.end()


def discussion(doc, gap):
    doc.begin("Implications, limitations and conclusions")
    doc.para("For dispatch under a hard allowance, the constrained planner can spend the allowance to shorten the trip and can report infeasibility. The weighted planner suits a dispatcher who places a price on each exposure unit. Even where the policies agree on compliance, they can choose different routes.")
    doc.heading("Where the evidence ends")
    doc.para("Independent hazards and walls omit aisle structure, traffic and evolving spills. Test aisle-shaped maps with clustered, time-varying hazards. Calibrating penalties against observations would be necessary before interpreting exposure as physical risk.")
    doc.para("Three sizes, two hazard densities and one obstacle probability limit generalization. Caps on one map share geometry. The per-map ranges are descriptive. Test new layout families and larger maps. The development winner was the largest candidate weight. A broader sweep needs a fresh development protocol and untouched test data.")
    doc.para("Fine-grained penalties or several limits multiply the state space. Compare dominance pruning or preprocessing [6] with the exact layer search. Measure peak memory alongside expansions and runtime. The timing here describes one machine and Python implementation.")
    doc.heading("Conclusion")
    doc.para(f"The exact planner agreed with the independent small-map reference and found a compliant route in {gap['n']} held-out cases. Most of those trips needed no extra steps. The mean premium of {gap['mean']:.2f} steps concealed a maximum of {gap['max']}. A fixed penalty matched feasible coverage in this sample, while sometimes spending extra distance on lower exposure and issuing a route when the budget made the trip impossible.")
    doc.heading("References")
    references = [
        ("[1] P. R. Wurman, R. D'Andrea and M. Mountz (2008). Coordinating hundreds of cooperative, autonomous vehicles in warehouses. <i>AI Magazine</i> 29(1), 9–19.", "10.1609/aimag.v29i1.2082"),
        ("[2] P. E. Hart, N. J. Nilsson and B. Raphael (1968). A formal basis for the heuristic determination of minimum cost paths. <i>IEEE Trans. Systems Science and Cybernetics</i> 4(2), 100–107.", "10.1109/TSSC.1968.300136"),
        ("[3] E. W. Dijkstra (1959). A note on two problems in connexion with graphs. <i>Numerische Mathematik</i> 1, 269–271.", "10.1007/BF01386390"),
        ("[4] G. Y. Handler and I. Zang (1980). A dual algorithm for the constrained shortest path problem. <i>Networks</i> 10(4), 293–309.", "10.1002/net.3230100403"),
        ("[5] R. Hassin (1992). Approximation schemes for the restricted shortest path problem. <i>Mathematics of Operations Research</i> 17(1), 36–42.", "10.1287/moor.17.1.36"),
        ("[6] I. Dumitrescu and N. Boland (2003). Improved preprocessing, labeling and scaling algorithms for the weight-constrained shortest path problem. <i>Networks</i> 42(3), 135–153.", "10.1002/net.10090"),
    ]
    for citation, doi in references:
        doc.para(citation + " " + link("https://doi.org/" + doi, "DOI") + ".", size=10.5, leading=13.5, gap=4)
    doc.end()


def build():
    sums = {r["method"]: r for r in rows("summary.csv")}
    caps = {(r["cap_level"], r["method"]): r for r in rows("caps.csv")}
    pairs = rows("pairs.csv")
    lock = read_json("locked_lambda.json")
    paired = read_json("paired_summary.json")
    gap = paired["all_feasible_hard_vs_shortest"]["hard_extra_steps_vs_shortest"]
    doc = Document("COMP3106_Report.pdf", "Risk-budgeted path planning for a simulated warehouse robot", "Project report")
    introduction(doc, gap, sums["hard"], sums["soft"])
    methods(doc)
    design(doc, lock)
    validation(doc, sums, read_json("provenance.json"))
    route_quality(doc, paired, lock, pairs)
    conditions(doc, pairs, caps, lock)
    discussion(doc, gap)
    doc.finish()
