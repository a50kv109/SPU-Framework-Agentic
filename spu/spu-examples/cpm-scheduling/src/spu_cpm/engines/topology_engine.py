"""Module D — Topology Engine: deterministic Kahn topological sorting."""

from __future__ import annotations

import heapq

from ..validation.network_validator import DirectedGraph


class TopologyOrderError(RuntimeError):
    """Raised if topological sorting is attempted on a cyclic graph."""


def topological_sort(graph: DirectedGraph) -> tuple[str, ...]:
    """Return deterministic topological order using a min-heap for lexicographic tie-breaking."""
    in_degree: dict[str, int] = {
        nid: len(graph.predecessors[nid]) for nid in graph.ordered_ids
    }
    heap: list[str] = [nid for nid in graph.ordered_ids if in_degree[nid] == 0]
    heapq.heapify(heap)

    order: list[str] = []
    while heap:
        u = heapq.heappop(heap)
        order.append(u)
        for v in graph.successors[u]:
            in_degree[v] -= 1
            if in_degree[v] == 0:
                heapq.heappush(heap, v)

    if len(order) != len(graph.ordered_ids):
        raise TopologyOrderError(
            "Cannot compute topological order for graph containing a cycle"
        )

    return tuple(order)
