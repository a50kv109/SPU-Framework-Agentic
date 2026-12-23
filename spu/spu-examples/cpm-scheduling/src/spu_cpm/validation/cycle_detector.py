"""Deterministic cycle and self-dependency detector for directed activity graphs."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CycleDetectionResult:
    """Result of deterministic cycle detection on a directed graph."""

    has_cycles: bool
    self_dependencies: tuple[str, ...]
    cycle_path: tuple[str, ...] | None


def detect_cycles(
    node_ids: Sequence[str],
    successors: Mapping[str, tuple[str, ...]],
) -> CycleDetectionResult:
    """Detect self-dependencies and directed cycles using deterministic 3-color DFS.

    Nodes and adjacency lists are traversed in sorted ID order so any reported
    cycle_path is 100% deterministic regardless of input list ordering.
    """
    ordered_nodes = sorted(node_ids)
    self_deps: list[str] = []
    for nid in ordered_nodes:
        if nid in successors.get(nid, ()):
            self_deps.append(nid)

    # 0 = unvisited, 1 = visiting (on stack), 2 = visited
    state: dict[str, int] = {nid: 0 for nid in ordered_nodes}
    stack: list[str] = []
    pos_in_stack: dict[str, int] = {}
    found_cycle: tuple[str, ...] | None = None

    if self_deps:
        first_self = self_deps[0]
        found_cycle = (first_self, first_self)

    def dfs(u: str) -> None:
        nonlocal found_cycle
        if found_cycle is not None:
            return
        state[u] = 1
        pos_in_stack[u] = len(stack)
        stack.append(u)

        for v in sorted(successors.get(u, ())):
            if v not in state:
                continue
            if state[v] == 1:
                idx = pos_in_stack[v]
                found_cycle = tuple(stack[idx:] + [v])
                return
            if state[v] == 0:
                dfs(v)
                if found_cycle is not None:
                    return

        stack.pop()
        pos_in_stack.pop(u, None)
        state[u] = 2

    if found_cycle is None:
        for nid in ordered_nodes:
            if state[nid] == 0:
                dfs(nid)
                if found_cycle is not None:
                    break

    return CycleDetectionResult(
        has_cycles=found_cycle is not None or bool(self_deps),
        self_dependencies=tuple(self_deps),
        cycle_path=found_cycle,
    )
