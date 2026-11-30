"""Tune, test, and summarize the grid planners from the repository root."""

import argparse
import csv
import hashlib
import json
import math
import platform
import statistics
import sys
from collections import defaultdict
from itertools import groupby
from pathlib import Path
from time import perf_counter_ns

from .model import audit_path, generate
from .planners import solve


ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "experiments" / "design.json"
METHODS = ("shortest", "soft", "hard")


def write_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def write_rows(path, rows):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def maps(settings, split):
    spec = settings[split]
    for i, size in enumerate(settings["sizes"]):
        for j, density in enumerate(settings["hazard_densities"]):
            for k in range(spec["replicates_per_setting"]):
                seed = spec["seed_base"] + 1000 * i + 100 * j + k
                yield {"size": size, "density": density, "seed": seed}


def budgets(settings, size):
    for label, (numerator, denominator) in settings["budgets"].items():
        yield label, (size - 1) * numerator // denominator


def source_hashes():
    files = (DESIGN, ROOT / "warehouse/model.py", ROOT / "warehouse/planners.py",
             ROOT / "warehouse/evaluate.py")
    # Text-mode normalization keeps a checkout's CRLF/LF convention immaterial.
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
            for p in files}


def audited(grid, result):
    if result.path is None:
        if result.length is not None or result.exposure is not None:
            raise AssertionError("Failed searches must leave length and exposure undefined")
    elif audit_path(grid, result.path) != (result.length, result.exposure):
        raise AssertionError("Route metrics disagree with independent recomputation")


def tune(settings, out):
    scores = {w: {"lambda": w, "cases": 0, "returned": 0, "compliant": 0, "total_length": 0}
              for w in settings["lambda_candidates"]}
    for spec in maps(settings, "development"):
        grid = generate(**spec)
        caps = [cap for _, cap in budgets(settings, spec["size"])]
        for weight, score in scores.items():
            # The soft objective is independent of the budget. Audit one route
            # per weight and map, then apply each cap to that same route.
            result = solve(grid, "soft", caps[0], weight)
            audited(grid, result)
            score["cases"] += len(caps)
            if result.path is not None:
                score["returned"] += len(caps)
                score["total_length"] += len(caps) * result.length
                score["compliant"] += sum(result.exposure <= cap for cap in caps)
    chosen = min(scores.values(), key=lambda r: (-r["compliant"], r["total_length"], r["lambda"]))
    write_rows(out / "tuning.csv", list(scores.values()))
    lock = {"lambda": chosen["lambda"], "split": "development", "scores": chosen,
            "rule": settings["tuning_rule"], "hashes": source_hashes()}
    write_json(out / "locked_lambda.json", lock)
    print(f"Locked development lambda {chosen['lambda']} in {out / 'locked_lambda.json'}")


def map_digest(grid):
    data = json.dumps([grid.cells, grid.start, grid.goal], separators=(",", ":")).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def run_case(grid, case, case_index, repeats, weight):
    times = defaultdict(list)
    outcomes = {}
    for rep in range(repeats):
        start_method = (case_index + rep) % len(METHODS)
        for method in METHODS[start_method:] + METHODS[:start_method]:
            begin = perf_counter_ns()
            result = solve(grid, method, case["budget"], weight)
            elapsed = perf_counter_ns() - begin
            times[method].append(elapsed)
            audited(grid, result)
            # Verify all repetitions agree, even if multiple optimal routes exist.
            if method in outcomes and outcomes[method] != result:
                raise AssertionError("Repeated planner calls produced different results")
            outcomes[method] = result
    shortest, soft, hard = (outcomes[m] for m in METHODS)
    if (shortest.path is None) != (soft.path is None):
        raise AssertionError("Unrestricted baselines disagree about reachability")
    if shortest.path is None:
        status = "disconnected"
    elif hard.path is None:
        status = "budget_infeasible"
    else:
        status = "feasible"
    for method, result in outcomes.items():
        returned = result.path is not None
        compliant = returned and result.exposure <= case["budget"]
        if method == "hard" and returned and (not compliant or shortest.path is None):
            raise AssertionError("Hard planner returned an invalid outcome")
        if compliant and (hard.path is None or hard.length > result.length):
            raise AssertionError("A compliant witness contradicts the hard planner")
        if returned and shortest.length > result.length:
            raise AssertionError("A route is shorter than the unrestricted optimum")
        yield {**case, "method": method, "case_status": status, "returned": int(returned),
               "compliant": int(compliant), "length": result.length, "exposure": result.exposure,
               "expanded": result.expanded, "runtime_ms": statistics.median(times[method]) / 1e6,
               "times_ns": "|".join(str(t) for t in times[method])}


def test(settings, out):
    lockfile = out / "locked_lambda.json"
    if not lockfile.is_file():
        raise ValueError("Run tune first to produce locked_lambda.json in the output directory")
    lock = json.loads(lockfile.read_text(encoding="utf-8"))
    if lock["hashes"] != source_hashes():
        raise ValueError("Design or implementation changed since tuning. Run tune again.")
    weight = lock["lambda"]
    rows = []
    index = 0
    for spec in maps(settings, "test"):
        grid = generate(**spec)
        digest = map_digest(grid)
        for label, cap in budgets(settings, spec["size"]):
            case = {**spec, "map_sha256": digest, "cap_level": label, "budget": cap}
            rows.extend(run_case(grid, case, index, settings["test_repeats"], weight))
            index += 1
    write_rows(out / "test_runs.csv", rows)
    methods = summarize(rows, out)
    paired = paired_cases(rows, out)
    write_json(out / "provenance.json", {
        "python": sys.version, "platform": platform.platform(), "machine": platform.machine(),
        "processor": platform.processor(), "clock": settings["runtime_definition"],
        "lambda": weight, "hashes": source_hashes(), "development_maps": list(maps(settings, "development")),
        "test_maps": list(maps(settings, "test")), "settings": settings,
    })
    print(f"{len(rows)} planner rows, {index} held-out cases, {len(paired)} paired records")
    for r in methods:
        print(f"{r['method']:<9} returned {r['returned']}/{r['cases']}, "
              f"compliant {r['compliant']}/{r['returned']} returned")


def groups(rows, keys):
    def key(row):
        return tuple(row[k] for k in keys)
    for values, members in groupby(sorted(rows, key=key), key=key):
        yield dict(zip(keys, values)), list(members)


def median(values):
    return statistics.median(values) if values else None


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lo = math.floor(position)
    hi = math.ceil(position)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (position - lo)


def metrics(rows):
    n = len(rows)
    ret = sum(r["returned"] for r in rows)
    ok = sum(r["compliant"] for r in rows)
    return {
        "cases": n, "returned": ret, "compliant": ok, "no_path": n-ret,
        "returned_over_cap": ret-ok, "return_rate": ret/n,
        "compliance_given_return": ok/ret if ret else None, "compliant_yield": ok/n,
        "median_length_returned": median([r["length"] for r in rows if r["returned"]]),
        "median_exposure_returned": median([r["exposure"] for r in rows if r["returned"]]),
        "median_expanded_all": median([r["expanded"] for r in rows]),
        "median_runtime_ms_all": median([r["runtime_ms"] for r in rows]),
        "disconnected_cases": sum(r["case_status"] == "disconnected" for r in rows),
        "budget_infeasible_cases": sum(r["case_status"] == "budget_infeasible" for r in rows),
    }


def summarize(rows, out):
    def table(keys):
        return [{**ident, **metrics(group)} for ident, group in groups(rows, keys)]
    overview = table(["method"])
    write_rows(out / "summary.csv", overview)
    write_rows(out / "conditions.csv", table(["size", "density", "cap_level", "budget", "method"]))
    write_rows(out / "caps.csv", table(["cap_level", "method"]))
    return overview


def paired_cases(rows, out):
    pairs = []
    for ident, group in groups(rows, ["size", "density", "seed", "cap_level", "budget"]):
        pack = {r["method"]: r for r in group}
        hard, soft, shortest = (pack[k] for k in ("hard", "soft", "shortest"))
        feasible = bool(hard["returned"])
        both_ok = bool(feasible and soft["compliant"])
        pairs.append({
            **ident, "status": hard["case_status"],
            "shortest_length": shortest["length"], "shortest_exposure": shortest["exposure"],
            "hard_length": hard["length"], "hard_exposure": hard["exposure"],
            "soft_length": soft["length"], "soft_exposure": soft["exposure"],
            "hard_extra_steps_vs_shortest": hard["length"] - shortest["length"] if feasible else None,
            "hard_extra_pct_vs_shortest": (100*(hard["length"] - shortest["length"]) / shortest["length"]
                                           if feasible and shortest["length"] else None),
            "hard_exposure_saved_vs_shortest": shortest["exposure"] - hard["exposure"] if feasible else None,
            "both_budget_compliant_hard_soft": int(both_ok),
            "soft_extra_steps_vs_hard": soft["length"] - hard["length"] if both_ok else None,
            "hard_minus_soft_exposure": hard["exposure"] - soft["exposure"] if both_ok else None,
        })
    write_rows(out / "pairs.csv", pairs)
    map_stats = []
    for ident, group in groups(pairs, ["size", "density", "seed"]):
        extra = [r["hard_extra_steps_vs_shortest"] for r in group if r["status"] == "feasible"]
        map_stats.append({**ident, "caps": len(group), "feasible_caps": len(extra),
                          "mean_extra_steps_over_feasible_caps": statistics.mean(extra) if extra else None})
    write_rows(out / "by_map.csv", map_stats)

    def distribution(values):
        if not values:
            return {"n": 0}
        return {"n": len(values), "mean": statistics.mean(values), "median": median(values),
                "q1": percentile(values, .25), "q3": percentile(values, .75),
                "min": min(values), "max": max(values),
                "positive_count": sum(v > 0 for v in values)}

    def field_stats(group, key):
        return distribution([r[key] for r in group if r[key] is not None])

    analysis = {"all_feasible_hard_vs_shortest": {
                    k: field_stats(pairs, k) for k in ("hard_extra_steps_vs_shortest",
                        "hard_extra_pct_vs_shortest", "hard_exposure_saved_vs_shortest")},
                "both_compliant_hard_soft": {
                    k: field_stats(pairs, k) for k in ("soft_extra_steps_vs_hard", "hard_minus_soft_exposure")},
                "per_map_mean_detour": field_stats(map_stats, "mean_extra_steps_over_feasible_caps"),
                "per_cap_detour": {i["cap_level"]: field_stats(g, "hard_extra_steps_vs_shortest")
                                   for i, g in groups(pairs, ["cap_level"])}}
    write_json(out / "paired_summary.json", analysis)
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("tune", "test", "figures", "all"))
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    settings = json.loads(DESIGN.read_text(encoding="utf-8"))
    seeds = [m["seed"] for split in ("development", "test") for m in maps(settings, split)]
    if len(set(seeds)) != len(seeds):
        parser.error("Scenario seeds repeat across the configured splits or settings")
    if args.stage in ("tune", "all"):
        tune(settings, args.output)
    if args.stage in ("test", "all"):
        test(settings, args.output)
    if args.stage in ("figures", "all"):
        from .figures import render
        render(args.output)


if __name__ == "__main__":
    main()
