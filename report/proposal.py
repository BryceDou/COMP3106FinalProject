"""Project proposal prepared after the original deadline."""

from .layout import Document, front_matter, link


def build():
    doc = Document("COMP3106_Proposal.pdf", "Risk-budgeted path planning for a simulated warehouse robot", "Project proposal")
    doc.begin("Risk-budgeted path planning for a simulated warehouse robot")
    front_matter(doc)
    doc.caption("Prepared November 30, 2026. The original proposal deadline was November 6. Submission history and instructor feedback are unverified.")
    doc.heading("Decision and objectives")
    doc.para("A simulated robot can take a short aisle past a spill-prone tile or use a longer, clear aisle. Suppose a dispatcher sets a maximum cumulative exposure score for the trip. How many extra grid steps buy compliance, when does the cap prevent a trip entirely, and how does the cost of enforcing it grow?")
    doc.para("The project will implement three planners, test whether the constrained planner returns a shortest feasible route, and measure compliance, detour length and search effort across matched scenarios. A live demonstration will let a viewer change the cap on the same floor plan.")
    doc.heading("AI methods")
    doc.table(["Planner", "Search objective and state"], [
        ["Distance A*", "Use a position as the state and charge one unit per move. Its path gives the unrestricted distance lower bound."],
        ["Soft-penalty A*", "Use a position as the state. Entering a tile with penalty p costs 1 + w × p. Choose a single nonnegative weight w on development maps."],
        ["Hard-budget A*", "Track position and cumulative exposure. Discard moves above the cap. Search remaining states with unit move cost to minimize steps."],
    ], [112, 398])
    doc.para("All three will use Manhattan distance to the goal. Each move costs at least one and reduces Manhattan distance by at most one. The estimate is therefore a lower bound for every planner. Separate exposure labels let a longer, cleaner prefix reach the same tile with enough budget to finish.")
    doc.heading("Environment")
    doc.para("Generate square four-neighbor maps with sides of 12, 24 and 36 tiles. Sample walls with probability 0.18. Each free cell receives a penalty of 1, 2 or 3 with probability 0.15 or 0.35, otherwise zero. Force opposite-corner endpoints to be free and penalty-free. Charge each tile on entry. Retain disconnected maps. Exposure is a synthetic score with no physical calibration.")
    doc.end()
    doc.begin("Validation and weekly milestones")
    doc.heading("Experiment and evidence")
    doc.para("Use 48 development maps to choose a soft weight from 0, 0.25, 0.5, 1, 2, 4 and 8. Maximize the number of compliant routes, then minimize total returned length and finally the weight. Lock the weight before evaluating 120 held-out maps. Each map gets three budgets: zero, the integer part of (side - 1)/3, and side - 1. This gives 360 matched test cases per planner.")
    doc.para("On small maps, explicitly build the position-exposure graph and use an independent Dijkstra search to check feasibility and optimal length. Recalculate adjacency, wall avoidance, length and exposure from every returned path. Demonstrate a clear route, a detour, a connected route over budget, and a disconnected goal.")
    doc.para("Report returned/all, compliant/returned and compliant/all, including failed cases. Pair hard and distance results by map and budget to estimate extra steps and summarize differences across maps. Pair soft and hard only where both comply for the route-quality comparison. Record expanded states and repeated wall-clock timings.")
    doc.heading("Contribution in context")
    doc.para("Handler and Zang (1980) studied a resource limit with Lagrangian relaxation. Dumitrescu and Boland (2003) compared scaling and label-setting techniques. This project asks an application-specific question: on the same generated grids, when does one development-tuned penalty reproduce the distance or compliance of an exact cap? The contribution is the controlled comparison, its paired data and an interactive explanation. " +
             link("https://doi.org/10.1002/net.3230100403", "Handler & Zang") + " · " +
             link("https://doi.org/10.1002/net.10090", "Dumitrescu & Boland") + ".")
    doc.heading("Course schedule")
    doc.caption("Planned milestones by week, beginning after the original deadline. The dates below describe the intended sequence. Historical completion for earlier weeks is unverified.")
    doc.table(["Week of 2026", "Planned milestone and evidence"], [
        ["November 9", "Define tile costs, fixtures and experiment controls. Save generator settings."],
        ["November 16", "Complete the three planners and trace a constrained detour by hand."],
        ["November 23", "Check the reference graph and route audits. Fix the tuning rule and seed split."],
        ["November 30", "Lock the development weight, evaluate test maps, draft the report and rehearse the scenarios."],
        ["December 7", "Present during the assigned Dec 7–11 appointment. Finalize the GitHub implementation and submit the report through Brightspace by Dec 11."],
    ], [107, 403])
    doc.end()
    doc.finish()
