"""Helpers shared by the swarm tests."""
from __future__ import annotations

import pytest


def count_routes(table, target, cap=100_000):
    """Simple routes (station sequences) from the start to `target`, by a depth-first walk that never revisits a station.

    Two options that lead to the same next station are one route, not two: test 4's worlds have such pairs."""
    count, stack = 0, [(table["start"], frozenset([table["start"]]))]
    while stack and count < cap:
        station, seen = stack.pop()
        if station == target:
            count += 1
            continue
        for next_station in {outcome[0] for outcome in table["states"][station]["step"].values()}:
            if next_station not in seen:
                stack.append((next_station, seen | {next_station}))
    return count


@pytest.fixture
def routes_to():
    return count_routes
