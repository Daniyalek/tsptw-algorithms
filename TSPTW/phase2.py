"""
phase2.py - Phase 2 (Mandatory - 30 Points): Constraint Satisfaction (CSP) Search
=================================================================================
Objective:
    Overcome the Greedy Trap by formulating tour construction as a Constraint
    Satisfaction Problem (CSP) using:
      1. Chronological Backtracking Search
      2. Forward Checking (1-step look-ahead pruning)
      3. MRV / Minimum Slack variable/value ordering heuristic

Acceptance Criteria:
    - Outperform Phase 1 Greedy-C on both datasets.
    - Failure Rate < 15% on `050_medium` and < 50% on `050_hard` within the fixed CPU time limit.
"""

import time
import argparse
from typing import List, Set
from utils import (
    TSPTWInstance,
    load_dataset,
    evaluate_solver_on_dataset,
    DEFAULT_TIME_LIMIT,
)


def forward_check(
    instance: TSPTWInstance,
    current_node: int,
    current_time: float,
    unvisited: Set[int],
) -> bool:
    """
    Forward Checking (Look-Ahead Pruning):
    Verifies that from `current_node` at `current_time`, EVERY remaining unvisited
    customer k can still be reached directly before its deadline u_k:
        current_time + d(current_node, k) <= u_k

    If even a single unvisited customer k violates this condition, no valid completion
    of the current partial path can ever exist, so this branch MUST be pruned immediately.

    Args:
        instance: TSPTWInstance object.
        current_node: Last visited node ID.
        current_time: Service start time at `current_node`.
        unvisited: Set of unvisited customer node IDs.

    Returns:
        True if all unvisited customers remain directly reachable; False if a dead-end is detected.
    """
    windows = instance.time_windows
    distances = instance.dist_matrix
    depot_due = windows[0][1]
    for node in unvisited:
        opening, due = windows[node]
        start = max(opening, current_time + distances[current_node][node])
        if start > due + 1e-6 or start + distances[node][0] > depot_due + 1e-6:
            return False
    return True


def order_candidates_mrv(
    instance: TSPTWInstance,
    current_node: int,
    current_time: float,
    unvisited: Set[int],
) -> List[int]:
    """
    Minimum Remaining Values (MRV) / Slack-Based Branch Ordering:
    Filters reachable unvisited customers (current_time + d(current_node, k) <= u_k)
    and sorts them in ascending order of remaining time slack:
        Slack(k) = u_k - max(l_k, current_time + d(current_node, k))
    (Tip: breaking ties by travel time d(current_node, k) or due date u_k avoids
     unnecessary long jumps across the map.)

    Ordering tightest-slack nodes first ensures urgent deadlines are satisfied
    before they expire and causes inevitable failures to occur higher in the search tree.

    Args:
        instance: TSPTWInstance object.
        current_node: Current node ID.
        current_time: Service start time at `current_node`.
        unvisited: Set of unvisited customer node IDs.

    Returns:
        Ordered list of feasible next customer node IDs to branch on.
    """
    distance_row = instance.dist_matrix[current_node]
    candidates = []
    for node in unvisited:
        opening, due = instance.time_windows[node]
        travel = distance_row[node]
        start = max(opening, current_time + travel)
        if start <= due + 1e-6:
            candidates.append((max(0.0, due - start), travel, node))
    candidates.sort()
    return [node for _, _, node in candidates]


def solve_csp_backtracking(
    instance: TSPTWInstance,
    time_limit: float = DEFAULT_TIME_LIMIT,
    use_fc: bool = True,
    use_mrv: bool = True,
) -> List[int]:
    """
    Finds a feasible TSPTW tour using Backtracking Search enhanced with
    Forward Checking and MRV ordering.

    Note: The boolean flags `use_fc` and `use_mrv` are intentionally exposed so that
    Phase 4 (`ablation.py`) can systematically toggle each component on and off!

    Args:
        instance: TSPTWInstance object.
        time_limit: Maximum CPU time allowed (in seconds).
        use_fc: If True, apply `forward_check` before recursing into a branch.
        use_mrv: If True, order candidate branches using `order_candidates_mrv`.

    Returns:
        A valid tour [0, c_1, ..., c_n, 0] if found within `time_limit`,
        otherwise an empty list [] (indicating failure/timeout).
    """
    start_time = time.process_time()

    windows = instance.time_windows
    distances = instance.dist_matrix
    depot_open, depot_due = windows[0]
    deadline = start_time + time_limit
    tour = [0]
    unvisited = set(range(1, instance.num_nodes))
    failed_at = {}

    def search(current_node, current_time):
        if time.process_time() >= deadline:
            return False
        if not unvisited:
            return current_time + distances[current_node][0] <= depot_due + 1e-6

        # A later arrival cannot rescue an exhausted state with the same remaining nodes.
        state = current_node, frozenset(unvisited)
        if current_time >= failed_at.get(state, float("inf")):
            return False
        distance_row = distances[current_node]
        if use_mrv:
            candidates = order_candidates_mrv(instance, current_node, current_time, unvisited)
        else:
            candidates = sorted(node for node in unvisited
                                if current_time + distance_row[node] <= windows[node][1] + 1e-6)

        for node in candidates:
            if time.process_time() >= deadline:
                return False
            next_time = max(windows[node][0], current_time + distance_row[node])
            unvisited.remove(node)
            if not use_fc or forward_check(instance, node, next_time, unvisited):
                tour.append(node)
                if search(node, next_time):
                    return True
                tour.pop()
            unvisited.add(node)

        if time.process_time() < deadline:
            failed_at[state] = current_time
        return False

    if depot_open <= depot_due + 1e-6 and search(0, depot_open) and time.process_time() < deadline:
        return tour + [0]
    return []


def main():
    parser = argparse.ArgumentParser(description="Phase 2: CSP Backtracking + FC + MRV for TSPTW")
    parser.add_argument("--data_dir", type=str, default="data", help="Root directory of datasets")
    parser.add_argument("--time_limit", type=float, default=DEFAULT_TIME_LIMIT, help="CPU time limit per instance")
    args = parser.parse_args()

    for split in ["050_medium", "050_hard"]:
        dataset_path = f"{args.data_dir}/{split}"
        instances = load_dataset(dataset_path)
        metrics = evaluate_solver_on_dataset(
            solve_csp_backtracking,
            instances,
            time_limit=args.time_limit,
            use_fc=True,
            use_mrv=True,
        )
        print(f"=== Phase 2 (CSP + FC + MRV) Results on {split} ===")
        print(f"  Feasible Tours : {metrics['feasible_count']}/{metrics['total_instances']}")
        print(f"  Failure Rate   : {metrics['failure_rate']:.2f}%")
        print(f"  Average Cost   : {metrics['avg_cost']}")
        print(f"  Gap to LKH3    : {metrics['avg_gap']}%")
        print(f"  Avg CPU Time   : {metrics['avg_time']:.4f}s\n")


if __name__ == "__main__":
    main()
