"""Generate reproducible supplemental instances with exactly 50 customers."""

import argparse
import csv
import math
from pathlib import Path
import random

from utils import positive_count


SEEDS = {"medium": 24051, "hard": 24052}
CUSTOMERS = 50


def generate(difficulty, count, output):
    rng = random.Random(SEEDS[difficulty])
    size = CUSTOMERS + 1
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["instance", "id", "x", "y", "l", "u"])
        for index in range(1, count + 1):
            coordinates = [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(size)]
            if difficulty == "medium":
                horizon = size * 55
                windows = [(0, 2 * horizon)]
                for _ in range(CUSTOMERS):
                    opening = rng.randrange(horizon)
                    windows.append((opening, opening + round(horizon * rng.uniform(.10, .20))))
            else:
                order = list(range(1, size))
                rng.shuffle(order)
                windows = [(0, 100_000)] * size
                arrival, previous = 0.0, 0
                for node in order:
                    arrival += math.dist(coordinates[previous], coordinates[node])
                    windows[node] = (arrival - rng.uniform(0, 50), arrival + rng.uniform(0, 50))
                    previous = node
            name = f"{difficulty}_50_customers:{index:05d}"
            for node, ((x, y), (opening, closing)) in enumerate(zip(coordinates, windows)):
                writer.writerow([name, node, x, y, opening, closing])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=positive_count, default=500)
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    for difficulty in SEEDS:
        generate(difficulty, args.count, args.output_dir / f"{difficulty}_50_customers.csv")
