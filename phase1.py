"""Phase 1: choose the reachable customer with the earliest closing window."""

from time import process_time

from utils import (
    DEFAULT_CPU_LIMIT, EPS, Result, SearchTimeout, check_deadline, finish, solver_cli,
)


def solve(instance, cpu_limit=DEFAULT_CPU_LIMIT):
    started = process_time()
    deadline = started + cpu_limit
    opening, closing, distances = instance.opening, instance.closing, instance.distances
    current, current_time = 0, max(0.0, opening[0])
    route = [0]
    remaining = sorted(range(1, instance.size), key=lambda node: (closing[node], node))

    def failure(reason, blocked=()):
        elapsed = check_deadline(deadline) - started
        return Result("dead_end", reason, tuple(route), None, elapsed,
                      expanded=len(route) - 1, blocked=tuple(blocked))

    try:
        if current_time > closing[0] + EPS:
            return failure("depot_closed_at_departure", (0,))
        while remaining:
            check_deadline(deadline)
            for node in remaining:
                service_start = max(opening[node], current_time + distances[current][node])
                if service_start <= closing[node] + EPS:
                    break
            else:
                return failure("no_reachable_customer", remaining)
            route.append(node)
            remaining.remove(node)
            current, current_time = node, service_start
        if current_time + distances[current][0] > closing[0] + EPS:
            return failure("late_depot_return", (0,))
        return finish(instance, [*route, 0], started, deadline, expanded=len(route) - 1)
    except SearchTimeout:
        return Result("timeout", "cpu_limit", tuple(route), None, process_time() - started,
                      expanded=len(route) - 1)


if __name__ == "__main__":
    solver_cli(solve, __doc__)
