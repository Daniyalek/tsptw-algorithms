# TSPTW Algorithms

**Implementation and Evaluation of Algorithms for the Traveling Salesman Problem with Time Windows (TSPTW)**

This repository contains the implementation and experimental evaluation of algorithms for solving the **Traveling Salesman Problem with Time Windows (TSPTW)** as part of an Artificial Intelligence course project.

The current implementation covers **Phase 1 (Greedy-C)** and **Phase 2 (Constraint Satisfaction Problem - CSP)**.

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
├── phase1.py
├── phase2.py
├── utils.py
├── evaluate.py
├── generate_extra.py
│
├── README.md
└── TSPTW_Report_Phases_1_2.pdf
```

## Requirements

- Python 3.10 or later.
- No external Python packages are required.
- All dependencies are included in the Python standard library.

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

### Run Experimental Evaluation

Evaluate both algorithms using the default datasets:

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

## Datasets

The project uses two main benchmark datasets:

- **Medium:** 10,000 instances with 49 customers and one depot.
- **Hard:** 10,000 instances with 49 customers and one depot.

Additional datasets containing 500 instances each, with 50 customers and one depot, are also provided.

The benchmark datasets originate from the PIP-constraint repository. The corresponding MIT license is included in `data/PIP-LICENSE.txt`.

Reference tour lengths are provided in the corresponding `lkh_*.csv` files.

## Additional Dataset Generation

Additional test instances can be generated using:

```bash
python generate_extra.py --count 500 --output-dir data
```

This script generates medium and hard datasets using a fixed random seed.

## Project Report

The detailed report for the first two project phases is available here:

**[TSPTW Report — Phases 1 & 2](TSPTW_Report_Phases_1_2.pdf)**

## Current Development Status

| Phase | Description | Status |
|---|---|---|
| Phase 1 | Greedy-C | Completed |
| Phase 2 | CSP / Backtracking Search | Completed |
| Phase 3 | Upcoming | Planned |
| Phase 4 | Upcoming | Planned |

---

## References

1. Bi et al., *PIP-Constraint: Learning to Solve Routing Problems with Time Windows*, NeurIPS 2024.
2. [PIP-Constraint — Official Repository](https://github.com/jieyibi/PIP-constraint)

---

**Project:** Traveling Salesman Problem with Time Windows (TSPTW)  
**Language:** Python  
**Course:** Artificial Intelligence