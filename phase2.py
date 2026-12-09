"""Phase 2: depth-first CSP search with forward checking and slack ordering."""

from time import process_time

from utils import (
    DEFAULT_CPU_LIMIT, EPS, Result, SearchTimeout, bits, check_deadline, finish, solver_cli,
)


def solve(instance, cpu_limit=DEFAULT_CPU_LIMIT):
    started = process_time()
    deadline = started + cpu_limit
    n = instance.size
    opening, closing, distances = instance.opening, instance.closing, instance.distances
    customers = (1 << n) - 2
    departure = max(0.0, opening[0])
    route = [0]
    stats = dict(expanded=0, backtracks=0, forward_prunes=0, precedence_skips=0, dominated=0)
    failed_at = {}

    def search(current, current_time, remaining, deadline_probe=False):
        check_deadline(deadline)
        if not remaining:
            return True
        key = (current, remaining)
        if current_time >= failed_at.get(key, float("inf")):
            stats["dominated"] += 1
            return False
        stats["expanded"] += 1
        row = distances[current]
        candidates = []
        for node in bits(remaining):
            service_start = max(opening[node], current_time + row[node])
            if service_start > latest[node] + EPS:
                stats["forward_prunes"] += 1
                failed_at[key] = current_time
                return False
            if predecessors[node] & remaining:
                stats["precedence_skips"] += 1
            else:
                priority = ((closing[node], node) if deadline_probe
                            else (closing[node] - service_start, row[node], node))
                candidates.append((priority, node, service_start))

        if deadline_probe and candidates:
            candidates = [min(candidates)]
        else:
            candidates.sort()
        for _, node, service_start in candidates:
            route.append(node)
            if search(node, service_start, remaining ^ (1 << node), deadline_probe):
                return True
            route.pop()
            stats["backtracks"] += 1

        # A probe only tries one child, so it cannot prove the whole state impossible.
        if not deadline_probe or not candidates:
            failed_at[key] = current_time
        return False

    try:
        # Even an immediate return must fit, so tighten each customer's latest start.
        latest = tuple(min(closing[i], closing[0] - distances[i][0]) for i in range(n))
        earliest = tuple(max(opening[i], departure + distances[0][i]) for i in range(n))
        predecessors = [0] * n
        for node in range(1, n):
            check_deadline(deadline)
            row = distances[node]
            for other in range(1, n):
                # If node precedes other, their direct leg lower-bounds the intervening travel.
                if node != other and earliest[node] + row[other] > latest[other] + EPS:
                    predecessors[node] |= 1 << other

        if departure <= closing[0] + EPS:
            if search(0, departure, customers, deadline_probe=True) or search(0, departure, customers):
                return finish(instance, [*route, 0], started, deadline, **stats)
        elapsed = check_deadline(deadline) - started
        return Result("exhausted", "no_feasible_tour", (), None, elapsed, **stats)
    except SearchTimeout:
        return Result("timeout", "cpu_limit", (), None, process_time() - started, **stats)


if __name__ == "__main__":
    solver_cli(solve, __doc__)
