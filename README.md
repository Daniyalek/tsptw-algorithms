# TSPTW Algorithms

**Implementation and Evaluation of Algorithms for the Traveling Salesman Problem with Time Windows (TSPTW)**

This repository contains the implementation and experimental evaluation of algorithms for solving the **Traveling Salesman Problem with Time Windows (TSPTW)** as part of an Artificial Intelligence course project.

The project covers **Phase 1 (Greedy-C)**, **Phase 2 (Constraint Satisfaction Problem)**, and **Phase 3 (Local Search)**.

---

## Project Overview

The Traveling Salesman Problem with Time Windows (TSPTW) is a routing optimization problem in which a vehicle must visit every customer exactly once, satisfy each customer's time window, and return to the depot while minimizing the total travel distance.

Each customer has:
- A geographical location.
- An earliest service time.
- A latest service time.

A valid solution must respect all time-window constraints while completing the tour.

## Implemented Algorithms

### Phase 1 — Greedy-C

A greedy heuristic that selects the next feasible unvisited customer with the earliest closing time.

**Key Features:**
- Earliest-deadline-first customer selection.
- Customer ID as a tie-breaking rule.
- Detection and reporting of dead ends.
- Analysis of the Greedy Trap phenomenon.

### Phase 2 — Constraint Satisfaction Problem (CSP)

A Backtracking Search algorithm designed to find feasible tours while pruning unpromising search branches.

**Key Features:**
- Depth-First Search with backtracking.
- Feasibility-based pruning.
- Slack-based variable ordering.
- Earliest-deadline-first initial search.
- Detection of infeasible branches.
- Validation of completed tours.

### Phase 3 — Local Search

The [Phase 3 solver](TSPTW/phase3.py) starts from a feasible Phase 2 tour and uses the remaining CPU budget to improve it with **Hill Climbing** or **Simulated Annealing**. It samples Relocate, Swap and 2-Opt moves, checks time-window feasibility before accepting a move, and returns the best feasible tour it found.

---

## Repository Structure

```text
tsptw-algorithms/
│
├── data/
│   ├── hard_050.pkl
│   ├── medium_050.pkl
│   ├── hard_50_customers.csv
│   ├── medium_50_customers.csv
│   ├── lkh_hard_050.csv
│   ├── lkh_medium_050.csv
│   └── PIP-LICENSE.txt
│
├── results/
│   ├── greedy_trap.json
│   ├── instances.csv
│   └── summary.json
│
├── rerun/
│   └── Experimental rerun outputs
│
├── TSPTW/
│   ├── phase1.py, phase2.py, phase3.py
│   ├── data/                     # 50-customer text benchmarks
│   ├── solutions_reference/      # LKH3 reference costs
│   ├── results/                  # Phase 1–3 benchmark outputs
│   └── test_starter_kit.py
│
├── phase1.py
├── phase2.py
├── utils.py
├── evaluate.py
├── generate_extra.py
│
├── README.md
├── TSPTW_Report_Phases_1_2.pdf
└── TSPTW_Phase_3_Report.pdf
```

## Requirements

- Python 3.10 or later.
- The solvers and tests use the Python standard library.
- Install `matplotlib` with `python -m pip install matplotlib` to generate the optional Phase 3 convergence plot.

## Installation

Clone the repository:

```bash
git clone https://github.com/Daniyalek/tsptw-algorithms.git
```

Navigate to the project directory:

```bash
cd tsptw-algorithms
```

## Usage

### Run Phase 1 — Greedy-C

```bash
python phase1.py data/hard_050.pkl --limit 5
```

### Run Phase 2 — CSP Backtracking

```bash
python phase2.py data/hard_050.pkl --limit 5
```

### Run Phase 3 — Hill Climbing or Simulated Annealing

From the repository root, run either solver on the bundled text benchmarks:

```bash
python TSPTW/phase3.py --method hc --time_limit 2.0 --seed 42
python TSPTW/phase3.py --method sa --time_limit 2.0 --seed 42
```

Add `--plot` to write `phase3_convergence.png` in your working directory. The plot compares both methods on the first medium instance. The CPU budget applies per instance. The number of moves evaluated within that budget can vary by machine, even with the same seed.

Run the included tests and the Phase 1–2 solvers on the same text benchmarks:

```bash
python TSPTW/test_starter_kit.py
python TSPTW/phase1.py
python TSPTW/phase2.py --time_limit 2.0
```

### Run Experimental Evaluation

Evaluate the original Phase 1–2 solvers using the default datasets:

```bash
python evaluate.py --output-dir rerun
```

Run evaluation on specific datasets with a CPU time limit:

```bash
python evaluate.py data/medium_050.pkl data/hard_050.pkl --cpu-limit 0.125 --output-dir rerun
```

The `--limit` argument can be used to restrict the number of instances processed.

## Experimental Results

The evaluation framework generates the following outputs:

| File | Description |
|---|---|
| `instances.csv` | Instance-level experimental results |
| `summary.json` | Aggregated performance metrics |
| `greedy_trap.json` | Detailed trace of a difficult Greedy-C instance |

The evaluation distinguishes between:
- `dead_end`: Greedy-C reaches a dead end.
- `exhausted`: CSP exhausts all search branches.
- `timeout`: The CPU time limit is reached.

The evaluation uses a CPU time budget of **0.125 seconds per instance per phase**.

### Phase 3 Benchmark Results

The [archived Phase 3 benchmark](TSPTW/results/phase3/summary.json) used seed 42 and a 2-second CPU budget per instance. The table shows the average reduction from the Phase 2 starting tours.

| Dataset | Method | Feasible tours | Average route-length reduction |
|---|---|---:|---:|
| Medium | Hill Climbing | 20 / 20 | 22.32% |
| Medium | Simulated Annealing | 20 / 20 | 22.92% |
| Hard | Hill Climbing | 20 / 20 | 3.29% |
| Hard | Simulated Annealing | 20 / 20 | 3.30% |

The archive also includes [per-instance routes and costs](TSPTW/results/phase3/instances.csv), [convergence samples](TSPTW/results/phase3/convergence.csv), and a [convergence plot](TSPTW/results/phase3/convergence.png).

## Datasets

The project uses two main benchmark datasets:

- **Medium:** 10,000 instances with 49 customers and one depot.
- **Hard:** 10,000 instances with 49 customers and one depot.

Additional datasets containing 500 instances each, with 50 customers and one depot, are also provided.

The benchmark datasets originate from the PIP-constraint repository. The corresponding MIT license is included in `data/PIP-LICENSE.txt`.

Reference tour lengths are provided in the corresponding `lkh_*.csv` files.

The [`TSPTW/data/`](TSPTW/data/) text benchmarks are a separate set of 20 medium and 20 hard instances, each with 50 customers and a depot. Their [LKH3 reference costs](TSPTW/solutions_reference/lkh3_benchmarks.json) are bundled alongside them.

## Additional Dataset Generation

Additional test instances can be generated using:

```bash
python generate_extra.py --count 500 --output-dir data
```

This script generates medium and hard datasets using a fixed random seed.

## Project Report

- [TSPTW Report — Phases 1 & 2](TSPTW_Report_Phases_1_2.pdf)
- [TSPTW Report — Phase 3](TSPTW_Phase_3_Report.pdf)

## Current Development Status

| Phase | Description | Status |
|---|---|---|
| Phase 1 | Greedy-C | Completed |
| Phase 2 | CSP / Backtracking Search | Completed |
| Phase 3 | Local Search / Simulated Annealing | Completed |
| Phase 4 | Upcoming | Planned |

---

## References

1. Bi et al., *PIP-Constraint: Learning to Solve Routing Problems with Time Windows*, NeurIPS 2024.
2. [PIP-Constraint — Official Repository](https://github.com/jieyibi/PIP-constraint)

---

**Project:** Traveling Salesman Problem with Time Windows (TSPTW)  
**Language:** Python  
**Course:** Artificial Intelligence
