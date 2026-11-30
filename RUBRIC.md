# COMP 3106 A rubric and evidence map

The assignment has three pages and the rubric has six. The workspace initially contained those PDFs and the Codex prompt. It contained no submission receipt, proposal, instructor comments, source code, or Git checkout. The student said they had no proposal and requested a new one. The November 30 warehouse-routing proposal appears in [the two-page draft](output/pdf/COMP3106_Proposal.pdf). The status of any earlier submission and instructor feedback remains **unknown**. If an earlier submission or feedback surfaces, reconcile the scope before presenting or submitting.

| Component and rubric row | Evidence to inspect or supply |
|---|---|
| Proposal (12%), background and objectives | New proposal p. 1 defines the dispatcher decision and three measurable objectives. Historical submission would require a Brightspace record. |
| Proposal, methods | New proposal p. 1 gives all three search objectives, states and the heuristic. |
| Proposal, dataset or environment | New proposal p. 1 specifies the map generator, endpoints, exposure semantics and factor levels. |
| Proposal, validation | New proposal p. 2 specifies the reference graph, route audits, development tuning, paired evaluation and denominators. |
| Proposal, novelty | New proposal p. 2 compares the proposed empirical contribution with two related studies. |
| Proposal, weekly schedule | New proposal p. 2 lists planned milestones for the weeks of Nov 9, 16, 23, 30 and Dec 7. Earlier weeks are retrospective plans with unverified completion. Original deadline was Nov 6, 2026. The new draft meets the two-page US Letter PDF specification. |
| Demo (20%), background | Walkthrough opens with the simulated decision, exposure units and objective for a TA new to the application. |
| Demo, examples or scenarios | Run several fixtures, change a cap live and distinguish blocked connectivity from an unaffordable route. |
| Demo, features | Show route overlays, distance, exposure and budget status for all three planners. |
| Demo, methods technical questions | Rehearse the heuristic, state, cap pruning, complexity and tuning explanations. |
| Demo, results and validation questions | Rehearse the reference graph, denominators, paired comparisons, limitations and measured results. |
| Implementation (16%), programming practice | Readable Python modules and README with setup, examples and reproduction commands. |
| Implementation, methods functionality | Three executable planners on the same environment and four hand-crafted fixtures. |
| Implementation, validation functionality | Independent expanded-graph Dijkstra, path recomputation, split seeds and reproducible results. |
| Implementation, contributions | Local milestones may document work done here. Review actual student GitHub history, weekly progress and each member's contributions. A local preparation record cannot verify historical participation. |
| Report (52%), background and objectives | Report introduction motivates a shortest route under a cumulative tile-exposure limit and poses measurable questions. |
| Report, prior work | Compare primary peer-reviewed sources with the implemented algorithms and experimental question. |
| Report, methods appropriateness | Explain the objective each baseline optimizes and the hard-cap guarantee. |
| Report, methods complexity | Explain the expanded state, heuristic, optimality and dependence on budget. |
| Report, dataset or environment | Describe generation, fixtures, seeds, costs, budgets and limitations of simulation. |
| Report, validation | Describe the reference graph, path checks, development lock and test design. |
| Report, quantitative results | Include return, conditional compliance, all-case compliant yield, paired length and exposure, expansions and runtime. |
| Report, qualitative results | Annotate routes that illustrate success, a trade-off and failure modes. |
| Report, limitations and future work | Tie each proposed extension to a specific assumption or observed limitation. |
| Report, conclusions | Answer the project questions with measured values and the conditions under which they hold. |
| Report, novelty | Identify the controlled empirical comparison and qualify the scope of the contribution. |
| Report, references | Include traceable peer-reviewed sources and citations in context. |
| Report, formatting | Verify English, US Letter, at most 10 pages total, margins of at least 0.5 inches, at least 10-point type, standard spacing, title, course, member details and GitHub link. |

The live appointment is assigned individually for Dec 7–11, 2026. Allow eight minutes to run the project and five for questions, including setup overhead in the allocated time. The implementation and PDF report are due Dec 11, 2026. The student verifies the GitHub link, fills in names and student numbers, and for a group confirms significant/equal participation and each member's actual work. The student handles Brightspace submission and approves public sharing.

## Where to inspect the completed evidence

| Evidence | Location |
|---|---|
| Proposal, all six criteria | [Two-page proposal](output/pdf/COMP3106_Proposal.pdf) and its [editable text](report/proposal.py). Late submission or acceptance is unverified. |
| Demo, all five criteria | [Timed walkthrough, exact commands and Q&A](DEMO.md), [interactive implementation](warehouse/demo.py) and [saved scenario](demo/scenario.json). Command rehearsal completed. Student delivery is pending. |
| Implementation, reading and running | [Root README](README.md), [model](warehouse/model.py) and [planners](warehouse/planners.py). |
| Implementation, validation | [Expanded-graph oracle](warehouse/oracle.py), [regressions](tests/test_planners.py), [paired evaluation](warehouse/evaluate.py) and [metric definitions](experiments/metrics.md). The local Git log records actual preparation milestones. |
| Report, questions, prior work, methods and complexity | [Report](output/pdf/COMP3106_Report.pdf) pp. 1–3. Six works are cited in context and linked on p. 7. |
| Report, environment and validation | pp. 3–4. [Fixed design](experiments/design.json), [weight lock](results/locked_lambda.json) and [individual test observations](results/test_runs.csv) support the procedure. |
| Report, quantitative and qualitative results | pp. 4–6. Tables 1–3 define populations, Figure 1 contrasts routes on one measured map, and Table 4 explains failures and a fixed-price counterexample. [Paired cases](results/pairs.csv) and [map-specific detours](results/by_map.csv) retain underlying measurements. |
| Report, limitations, future work, conclusions, novelty, references and format | pp. 1–2 and 7 explain scope, literature and implications. The seven-page Letter PDF includes its references. Names, numbers, group statement if applicable, and GitHub URL await student confirmation. |

## Verification on November 30, 2026

| Check | Observed result |
|---|---|
| Fresh local checkout and new Python 3.15.2 virtual environment | The documented installation, generation, single-case, interactive and PDF-build commands ran successfully. The checkout preserved the supplied PDFs byte for byte. |
| `python -m unittest discover -v` | All 10 tests passed, including 288 explicit expanded-graph Dijkstra comparisons and 80 independent baseline comparisons. |
| `python -m warehouse.evaluate tune`, then `test`, then `figures` | The development stage locked weight 8. The test stage produced 1,080 planner records for 360 held-out cases with 3,240 timing trials. Both SVGs regenerated. |
| `python -m warehouse.evaluate all --output tmp/replay` | Every non-timing CSV field, both figures, the tuning lock and paired statistics matched the published outputs. Each recorded test runtime equals the median of its three positive clock measurements. |
| Scripted live sequence and separate fixed-price example | Fixtures distinguished a detour, an unaffordable connected route, a disconnected goal and a soft violation with a feasible alternative. The student still needs to time the spoken delivery. |
| PDF inspection | Every output page was rendered and inspected. Both PDFs use US Letter. All visible text is at least 10 pt and at least 37.9 pt from the nearest page edge. The report has six distinct linked scholarly references. |
