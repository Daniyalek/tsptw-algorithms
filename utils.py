"""Input, Euclidean distances, and independent tour validation for TSPTW."""

import argparse
import csv
from dataclasses import dataclass
from itertools import islice
import json
import math
from pathlib import Path
import pickle
from time import process_time


EPS = 1e-9
DEFAULT_CPU_LIMIT = 0.125


def bits(mask):
    """Yield node IDs represented by the set bits, in increasing order."""
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


@dataclass(frozen=True)
class Instance:
    name: str
    coordinates: tuple
    opening: tuple
    closing: tuple
    distances: tuple

    @classmethod
    def from_nodes(cls, name, nodes):
        nodes = tuple(sorted(nodes, key=lambda row: row[0]))
        if not nodes or any(row[0] != i for i, row in enumerate(nodes)):
            raise ValueError(f"{name}: node IDs must be consecutive from depot 0")
        coordinates = []
        opening, closing = [], []
        for node, x, y, lower, upper in nodes:
            x, y, lower, upper = map(float, (x, y, lower, upper))
            if not all(map(math.isfinite, (x, y, lower, upper))) or lower > upper:
                raise ValueError(f"{name}: invalid coordinates or window at node {node}")
            coordinates.append((x, y))
            opening.append(lower)
            closing.append(upper)
        return cls(
            name, tuple(coordinates), tuple(opening), tuple(closing),
            distance_matrix(coordinates),
        )

    @property
    def size(self):
        return len(self.coordinates)


def distance_matrix(coordinates):
    distances = [[0.0] * len(coordinates) for _ in coordinates]
    for i, (x1, y1) in enumerate(coordinates):
        for j in range(i):
            x2, y2 = coordinates[j]
            distance = math.hypot(x1 - x2, y1 - y2)
            if not math.isfinite(distance):
                raise ValueError("Euclidean distance exceeds the numeric range")
            distances[i][j] = distances[j][i] = distance
    return tuple(tuple(row) for row in distances)


@dataclass(frozen=True)
class Visit:
    node: int
    arrival: float
    start: float
    waiting: float


@dataclass(frozen=True)
class TourCheck:
    valid: bool
    reason: str
    distance: float | None
    visits: tuple


def inspect_tour(instance, tour):
    """Validate shape, start, every customer window, and depot return."""
    n = instance.size
    if (len(tour) != n + 1 or tour[0] != 0 or tour[-1] != 0
            or set(tour[1:-1]) != set(range(1, n))):
        return TourCheck(False, "invalid_route", None, ())

    departure = max(0.0, instance.opening[0])
    visits = [Visit(0, 0.0, departure, departure)]
    if departure > instance.closing[0] + EPS:
        return TourCheck(False, "depot_closed_at_departure", None, tuple(visits))
    current_time = departure
    length = 0.0
    for previous, node in zip(tour, tour[1:]):
        distance = instance.distances[previous][node]
        arrival = current_time + distance
        current_time = max(instance.opening[node], arrival)
        visits.append(Visit(node, arrival, current_time, current_time - arrival))
        length += distance
        if current_time > instance.closing[node] + EPS:
            reason = "late_depot_return" if node == 0 else "customer_window_missed"
            return TourCheck(False, reason, None, tuple(visits))
    return TourCheck(True, "ok", length, tuple(visits))


def is_feasible(instance, tour):
    return inspect_tour(instance, tour).valid


class PrimitiveUnpickler(pickle.Unpickler):
    """The published instance arrays need no pickle globals or classes."""

    def find_class(self, module, name):
        raise pickle.UnpicklingError(f"unsupported pickle global {module}.{name}")


def raw_instances(path):
    """Yield (ID, node rows) from official PIP arrays or portable JSON/CSV."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pkl":
        with path.open("rb") as stream:
            data = PrimitiveUnpickler(stream).load()
        for index, (positions, durations, opening, closing) in enumerate(data, 1):
            name = f"{path.stem}:{index:05d}"
            if not len(positions) == len(durations) == len(opening) == len(closing):
                raise ValueError(f"{name}: inconsistent array lengths")
            if any(float(value) != 0 for value in durations):
                raise ValueError(f"{name}: the model requires zero service time")
            yield name, [
                (i, x, y, lower, upper)
                for i, ((x, y), lower, upper) in enumerate(zip(positions, opening, closing))
            ]
    elif suffix == ".json":
        with path.open(encoding="utf-8-sig") as stream:
            data = json.load(stream)
        for index, item in enumerate(data if isinstance(data, list) else [data], 1):
            yield str(item.get("id", f"{path.stem}:{index:05d}")), [
                (int(node["id"]), node["x"], node["y"], node["l"], node["u"])
                for node in item["nodes"]
            ]
    elif suffix == ".csv":
        groups = {}
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                name = row.get("instance") or path.stem
                groups.setdefault(name, []).append(
                    (int(row["id"]), row["x"], row["y"], row["l"], row["u"])
                )
        yield from groups.items()
    else:
        raise ValueError(f"{path}: expected .pkl, .json, or .csv")


@dataclass
class Result:
    status: str
    reason: str
    route: tuple
    distance: float | None
    cpu_seconds: float
    expanded: int = 0
    backtracks: int = 0
    forward_prunes: int = 0
    precedence_skips: int = 0
    dominated: int = 0
    blocked: tuple = ()


class SearchTimeout(Exception):
    pass


def check_deadline(deadline):
    now = process_time()
    if now >= deadline:
        raise SearchTimeout
    return now


def positive_seconds(value):
    seconds = float(value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise argparse.ArgumentTypeError("CPU limit must be finite and positive")
    return seconds


def positive_count(value):
    count = int(value)
    if count < 1:
        raise argparse.ArgumentTypeError("count must be positive")
    return count


def finish(instance, route, started, deadline, **stats):
    route = tuple(route)
    checked = inspect_tour(instance, route)
    elapsed = check_deadline(deadline) - started
    if not checked.valid:
        raise RuntimeError(f"{instance.name}: invalid solver result ({checked.reason})")
    return Result("success", "ok", route, checked.distance, elapsed, **stats)


def solver_cli(solve, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--cpu-limit", type=positive_seconds, default=DEFAULT_CPU_LIMIT)
    parser.add_argument("--limit", type=positive_count, help="read the first N instances")
    args = parser.parse_args()
    for name, rows in islice(raw_instances(args.dataset), args.limit):
        result = solve(Instance.from_nodes(name, rows), args.cpu_limit)
        print(json.dumps({"instance": name, **vars(result)}, ensure_ascii=False))
