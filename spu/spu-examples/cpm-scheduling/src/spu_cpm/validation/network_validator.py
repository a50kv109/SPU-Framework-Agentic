"""Module B (Structure Builder) and Module C (Network Validator)."""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from acp_core import (
    CheckOutcome,
    CheckSeverity,
    DiagnosticCategory,
    DiagnosticItem,
    DiagnosticLevel,
    DomainEvaluation,
)

from ..models import ActivityInput, SpuConfig, SpuNetworkInput
from .cycle_detector import detect_cycles


@dataclass(frozen=True, slots=True)
class DirectedGraph:
    """Immutable directed network structure constructed from validated activities."""

    activities: Mapping[str, ActivityInput]
    ordered_ids: tuple[str, ...]
    predecessors: Mapping[str, tuple[str, ...]]
    successors: Mapping[str, tuple[str, ...]]
    source_nodes: tuple[str, ...]
    terminal_nodes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class NetworkValidationResult:
    """Complete structural validation outcome prior to CPM calculation."""

    graph: DirectedGraph
    domain_evaluation: DomainEvaluation
    can_execute_cpm: bool
    checks: tuple[CheckOutcome, ...]
    diagnostics: tuple[DiagnosticItem, ...]
    missing_predecessors: tuple[dict[str, str], ...]
    self_dependencies: tuple[str, ...]
    cycle_path: tuple[str, ...] | None
    connected_components: int


def build_graph(network: SpuNetworkInput) -> tuple[DirectedGraph, list[dict[str, str]]]:
    """Module B — Structure Builder: construct immutable directed graph and edge maps."""
    activities_map: dict[str, ActivityInput] = {
        act.id: act for act in network.activities
    }
    ordered_ids = tuple(sorted(activities_map.keys()))
    known_ids = set(ordered_ids)

    preds_map: dict[str, tuple[str, ...]] = {}
    succs_lists: dict[str, list[str]] = {nid: [] for nid in ordered_ids}
    missing_preds: list[dict[str, str]] = []

    for nid in ordered_ids:
        act = activities_map[nid]
        valid_preds: list[str] = []
        for pred_id in act.predecessors:
            if pred_id not in known_ids:
                missing_preds.append({"activity_id": nid, "missing_predecessor": pred_id})
            else:
                valid_preds.append(pred_id)
                succs_lists[pred_id].append(nid)
        preds_map[nid] = tuple(sorted(valid_preds))

    succs_map: dict[str, tuple[str, ...]] = {
        nid: tuple(sorted(succs_lists[nid])) for nid in ordered_ids
    }

    source_nodes = tuple(nid for nid in ordered_ids if len(preds_map[nid]) == 0)
    terminal_nodes = tuple(nid for nid in ordered_ids if len(succs_map[nid]) == 0)

    graph = DirectedGraph(
        activities=MappingProxyType(activities_map),
        ordered_ids=ordered_ids,
        predecessors=MappingProxyType(preds_map),
        successors=MappingProxyType(succs_map),
        source_nodes=source_nodes,
        terminal_nodes=terminal_nodes,
    )
    return graph, missing_preds


def _count_weakly_connected_components(graph: DirectedGraph) -> int:
    """Count weakly connected components deterministically via BFS."""
    visited: set[str] = set()
    components = 0
    for start_id in graph.ordered_ids:
        if start_id in visited:
            continue
        components += 1
        queue = deque([start_id])
        visited.add(start_id)
        while queue:
            curr = queue.popleft()
            neighbors = set(graph.predecessors[curr]) | set(graph.successors[curr])
            for nxt in sorted(neighbors):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
    return components


def validate_network(
    network: SpuNetworkInput,
    config: SpuConfig,
) -> NetworkValidationResult:
    """Module C — Network Validator: run all structural and topological checks."""
    graph, missing_preds = build_graph(network)
    cycle_res = detect_cycles(graph.ordered_ids, graph.successors)
    components = _count_weakly_connected_components(graph)

    checks: list[CheckOutcome] = []
    diagnostics: list[DiagnosticItem] = []

    # 1. Unique activity IDs (already enforced by Input Adapter, recorded explicitly as check)
    node_count = len(graph.ordered_ids)
    checks.append(
        CheckOutcome(
            id="spu.unique_activity_ids",
            passed=True,
            severity=CheckSeverity.VIOLATION,
            observed=node_count,
            limit=node_count,
            margin=0.0,
            unit="activities",
        )
    )

    # 2. Non-negative durations (already enforced by Input Adapter, recorded explicitly as check)
    min_dur = min(act.duration for act in network.activities)
    checks.append(
        CheckOutcome(
            id="spu.non_negative_durations",
            passed=min_dur >= 0.0,
            severity=CheckSeverity.VIOLATION,
            observed=min_dur,
            limit=0.0,
            margin=min_dur,
            unit=network.unit,
        )
    )

    # 3. Valid predecessor references (missing dependencies)
    missing_count = len(missing_preds)
    preds_ok = missing_count == 0
    checks.append(
        CheckOutcome(
            id="spu.valid_predecessors",
            passed=preds_ok,
            severity=CheckSeverity.VIOLATION,
            observed=missing_count,
            limit=0,
            margin=float(-missing_count),
            unit="edges",
        )
    )
    if not preds_ok:
        for item in missing_preds:
            diagnostics.append(
                DiagnosticItem(
                    code="MISSING_PREDECESSOR",
                    category=DiagnosticCategory.DOMAIN,
                    level=DiagnosticLevel.ERROR,
                    field=f"activities.{item['activity_id']}.predecessors",
                    message=(
                        f"Activity {item['activity_id']!r} references missing predecessor "
                        f"{item['missing_predecessor']!r}"
                    ),
                )
            )

    # 4. No self-dependencies
    self_count = len(cycle_res.self_dependencies)
    self_ok = self_count == 0
    checks.append(
        CheckOutcome(
            id="spu.no_self_dependencies",
            passed=self_ok,
            severity=CheckSeverity.VIOLATION,
            observed=self_count,
            limit=0,
            margin=float(-self_count),
            unit="activities",
        )
    )
    if not self_ok:
        for act_id in cycle_res.self_dependencies:
            diagnostics.append(
                DiagnosticItem(
                    code="SELF_DEPENDENCY",
                    category=DiagnosticCategory.DOMAIN,
                    level=DiagnosticLevel.ERROR,
                    field=f"activities.{act_id}.predecessors",
                    message=f"Activity {act_id!r} cannot depend on itself",
                )
            )

    # 5. Acyclic DAG check
    acyclic_ok = not cycle_res.has_cycles
    checks.append(
        CheckOutcome(
            id="spu.acyclic_graph",
            passed=acyclic_ok,
            severity=CheckSeverity.VIOLATION,
            observed=0 if acyclic_ok else 1,
            limit=0,
            margin=0.0 if acyclic_ok else -1.0,
            unit="cycles",
        )
    )
    if cycle_res.has_cycles and not cycle_res.self_dependencies:
        cycle_str = " -> ".join(cycle_res.cycle_path or ())
        diagnostics.append(
            DiagnosticItem(
                code="CYCLIC_DEPENDENCY",
                category=DiagnosticCategory.DOMAIN,
                level=DiagnosticLevel.ERROR,
                field="activities",
                message=f"Cyclic dependency detected: {cycle_str}",
            )
        )

    # 6. Existence of valid source and terminal nodes
    has_source_and_terminal = (
        len(graph.source_nodes) >= 1 and len(graph.terminal_nodes) >= 1
    )
    checks.append(
        CheckOutcome(
            id="spu.source_and_terminal_nodes",
            passed=has_source_and_terminal,
            severity=CheckSeverity.VIOLATION,
            observed=min(len(graph.source_nodes), len(graph.terminal_nodes)),
            limit=1,
            margin=float(min(len(graph.source_nodes), len(graph.terminal_nodes)) - 1),
            unit="nodes",
        )
    )
    if not has_source_and_terminal:
        diagnostics.append(
            DiagnosticItem(
                code="MISSING_BOUNDARY_NODES",
                category=DiagnosticCategory.DOMAIN,
                level=DiagnosticLevel.ERROR,
                field="activities",
                message="Network must contain at least one source node and one terminal node",
            )
        )

    # 7. Network connectivity (single connected component vs disconnected sub-networks)
    connected_ok = components == 1
    conn_severity = (
        CheckSeverity.WARNING if config.allow_disconnected else CheckSeverity.VIOLATION
    )
    checks.append(
        CheckOutcome(
            id="spu.network_connectivity",
            passed=connected_ok,
            severity=conn_severity,
            observed=components,
            limit=1,
            margin=float(1 - components),
            unit="components",
        )
    )
    if not connected_ok:
        diagnostics.append(
            DiagnosticItem(
                code="DISCONNECTED_NETWORK",
                category=DiagnosticCategory.DOMAIN,
                level=(
                    DiagnosticLevel.WARNING
                    if config.allow_disconnected
                    else DiagnosticLevel.ERROR
                ),
                field="activities",
                message=(
                    f"Network consists of {components} disconnected components"
                ),
            )
        )

    # Informational diagnostic for zero-duration milestones
    zero_acts = [act.id for act in network.activities if act.duration == 0.0]
    if zero_acts:
        diagnostics.append(
            DiagnosticItem(
                code="ZERO_DURATION_ACTIVITY",
                category=DiagnosticCategory.DOMAIN,
                level=DiagnosticLevel.INFO,
                field="activities",
                message=(
                    f"Milestone / zero-duration activities present: {', '.join(sorted(zero_acts))}"
                ),
            )
        )

    hard_violation = (
        not preds_ok
        or not self_ok
        or not acyclic_ok
        or not has_source_and_terminal
        or (not connected_ok and not config.allow_disconnected)
    )

    if hard_violation:
        domain_eval = DomainEvaluation.VIOLATION
        can_execute_cpm = False
    elif not connected_ok:
        domain_eval = DomainEvaluation.DEGRADED
        can_execute_cpm = True
    else:
        domain_eval = DomainEvaluation.VALID
        can_execute_cpm = True

    return NetworkValidationResult(
        graph=graph,
        domain_evaluation=domain_eval,
        can_execute_cpm=can_execute_cpm,
        checks=tuple(checks),
        diagnostics=tuple(diagnostics),
        missing_predecessors=tuple(missing_preds),
        self_dependencies=cycle_res.self_dependencies,
        cycle_path=cycle_res.cycle_path,
        connected_components=components,
    )
