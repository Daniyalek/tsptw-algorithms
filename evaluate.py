"""Run both phases on identical instances and write auditable CSV/JSON results."""

import argparse
from collections import Counter
import csv
from dataclasses import asdict
from itertools import islice
import json
from pathlib import Path
from statistics import mean, median
import sys
from time import get_clock_info

import phase1
import phase2
from utils import (
    DEFAULT_CPU_LIMIT, EPS, Instance, inspect_tour, positive_count, positive_seconds,
    raw_instances,
)


PHASES = (phase1, phase2)
DATASETS = (
    "medium_050.pkl", "hard_050.pkl",
    "medium_50_customers.csv", "hard_50_customers.csv",
)
FIELDS = [
    "dataset", "instance", "customers", "phase", "status", "reason", "distance",
    "reference_length", "gap_pct", "cpu_seconds", "expanded", "backtracks",
    "forward_prunes", "precedence_skips", "dominated", "route", "blocked",
]


def load_reference(path):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        return {row["instance"]: float(row["reference_length"])
                for row in csv.DictReader(stream)}


def greedy_trap(instance, greedy, csp):
    """Find the first chosen edge that made a customer unreachable."""
    current, current_time = 0, max(0.0, instance.opening[0])
    remaining = set(range(1, instance.size))
    steps = []
    first_loss = None
    for step, node in enumerate(greedy.route[1:], 1):
        arrival = current_time + instance.distances[current][node]
        start = max(arrival, instance.opening[node])
        remaining.remove(node)
        steps.append({"step": step, "node": node, "arrival": arrival, "start": start,
                      "waiting": start - arrival, "deadline": instance.closing[node]})
        newly_late = []
        for other in sorted(remaining):
            before = max(instance.opening[other], current_time + instance.distances[current][other])
            after = max(instance.opening[other], start + instance.distances[node][other])
            if before <= instance.closing[other] + EPS < after:
                newly_late.append({"node": other, "before": before, "after": after,
                                   "deadline": instance.closing[other]})
        if first_loss is None and newly_late:
            first_loss = {"step": step, "previous": current, "previous_time": current_time,
                          "choice": steps[-1], "newly_unreachable": newly_late}
        current, current_time = node, start
    if first_loss is None:
        return None
    checked = inspect_tour(instance, csp.route)
    return {
        "instance": instance.name, "first_loss": first_loss, "greedy_steps": steps,
        "greedy_route": greedy.route, "greedy_blocked": greedy.blocked,
        "csp_route": csp.route, "csp_distance": csp.distance,
        "csp_visits": [asdict(visit) for visit in checked.visits],
    }


def summary(rows):
    counts = Counter(row["status"] for row in rows)
    distances = [row["distance"] for row in rows if row["status"] == "success"]
    gaps = [row["gap_pct"] for row in rows if row["gap_pct"] is not None]
    times = [row["cpu_seconds"] for row in rows]
    return {
        "instances": len(rows), "customers": sorted({row["customers"] for row in rows}),
        "success": counts["success"],
        "failures": len(rows) - counts["success"], "status_counts": dict(counts),
        "failure_pct": 100 * (len(rows) - counts["success"]) / len(rows),
        "reference_matches": len(gaps), "mean_gap_pct": mean(gaps) if gaps else None,
        "mean_distance": mean(distances) if distances else None,
        "mean_cpu_seconds": mean(times), "median_cpu_seconds": median(times),
        "max_cpu_seconds": max(times), "total_cpu_seconds": sum(times),
        "expanded": sum(row["expanded"] for row in rows),
        "backtracks": sum(row["backtracks"] for row in rows),
        "forward_prunes": sum(row["forward_prunes"] for row in rows),
        "precedence_skips": sum(row["precedence_skips"] for row in rows),
        "dominated": sum(row["dominated"] for row in rows),
    }


def evaluate(paths, output_dir, cpu_limit, limit):
    output_dir.mkdir(parents=True, exist_ok=True)
    report = {"cpu_limit_seconds": cpu_limit, "timing_clock": "time.process_time",
              "reported_clock_resolution": get_clock_info("process_time").resolution,
              "python": sys.version.split()[0], "datasets": {}}
    trap = None
    with (output_dir / "instances.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for path in paths:
            records = {phase.__name__: [] for phase in PHASES}
            reference = load_reference(path.with_name(f"lkh_{path.stem}.csv"))
            paired = Counter()
            for name, nodes in islice(raw_instances(path), limit):
                instance = Instance.from_nodes(name, nodes)
                outcomes = []
                for phase in PHASES:
                    result = phase.solve(instance, cpu_limit)
                    reference_length = reference.get(name)
                    gap = (100 * (result.distance - reference_length) / reference_length
                           if result.distance is not None and reference_length else None)
                    row = {"dataset": path.stem, "instance": name, "customers": instance.size - 1,
                           "phase": phase.__name__, **vars(result),
                           "reference_length": reference_length, "gap_pct": gap}
                    records[phase.__name__].append(row)
                    writer.writerow({**row, "route": " ".join(map(str, result.route)),
                                     "blocked": " ".join(map(str, result.blocked))})
                    outcomes.append(result)
                greedy, csp = outcomes
                paired[(greedy.status == "success", csp.status == "success")] += 1
                if (trap is None and path.stem == "hard_050"
                        and greedy.reason == "no_reachable_customer" and csp.status == "success"):
                    trap = greedy_trap(instance, greedy, csp)

            if not records["phase1"]:
                raise ValueError(f"{path}: empty dataset")
            report["datasets"][path.stem] = {
                **{phase: summary(rows) for phase, rows in records.items()},
                "paired": {
                    "both_success": paired[(True, True)],
                    "phase2_only": paired[(False, True)],
                    "phase1_only": paired[(True, False)],
                    "both_failed": paired[(False, False)],
                },
            }
            print(json.dumps({path.stem: report["datasets"][path.stem]}), flush=True)
    (output_dir / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    trap_path = output_dir / "greedy_trap.json"
    if trap is not None:
        trap_path.write_text(json.dumps(trap, indent=2), encoding="utf-8")
    elif trap_path.exists():
        trap_path.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("datasets", type=Path, nargs="*")
    parser.add_argument("--cpu-limit", type=positive_seconds, default=DEFAULT_CPU_LIMIT)
    parser.add_argument("--limit", type=positive_count, help="read the first N instances per dataset")
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    if not args.datasets:
        args.datasets = [Path("data") / filename for filename in DATASETS]
    if len({path.stem for path in args.datasets}) != len(args.datasets):
        parser.error("dataset filename stems must be unique")
    evaluate(args.datasets, args.output_dir, args.cpu_limit, args.limit)
