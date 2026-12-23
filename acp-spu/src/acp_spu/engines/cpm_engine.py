"""Module E — CPM Engine: deterministic Critical Path Method (forward/backward pass)."""

from __future__ import annotations

import math
from dataclasses import dataclass

from acp_core import normalize_zero

from ..models import ActivityScheduleRecord, SpuConfig
from ..validation.network_validator import DirectedGraph


class CpmOverflowError(ArithmeticError):
    """Raised when accumulated project duration overflows IEEE-754 binary64."""


@dataclass(frozen=True, slots=True)
class CpmComputationResult:
    """Complete deterministic output of CPM forward and backward passes."""

    topology_order: tuple[str, ...]
    project_duration: float
    activities: tuple[ActivityScheduleRecord, ...]
    critical_activities: tuple[str, ...]
    critical_paths: tuple[tuple[str, ...], ...]
    critical_paths_truncated: bool


def compute_cpm(
    graph: DirectedGraph,
    topology_order: tuple[str, ...],
    config: SpuConfig,
) -> CpmComputationResult:
    """Execute deterministic forward/backward CPM passes and extract critical paths."""
    tol = config.float_tol

    es: dict[str, float] = {}
    ef: dict[str, float] = {}

    # Forward pass
    for nid in topology_order:
        preds = graph.predecessors[nid]
        start = max((ef[p] for p in preds), default=0.0)
        finish = start + graph.activities[nid].duration
        if not (math.isfinite(start) and math.isfinite(finish)):
            raise CpmOverflowError(
                f"Arithmetic overflow in forward pass at activity {nid!r}"
            )
        es[nid] = float(normalize_zero(start))
        ef[nid] = float(normalize_zero(finish))

    project_duration = max((ef[nid] for nid in topology_order), default=0.0)
    if not math.isfinite(project_duration):
        raise CpmOverflowError("Arithmetic overflow in total project duration")
    project_duration = float(normalize_zero(project_duration))

    # Backward pass
    ls: dict[str, float] = {}
    lf: dict[str, float] = {}

    for nid in reversed(topology_order):
        succs = graph.successors[nid]
        late_finish = min((ls[s] for s in succs), default=project_duration)
        late_start = late_finish - graph.activities[nid].duration
        if not (math.isfinite(late_finish) and math.isfinite(late_start)):
            raise CpmOverflowError(
                f"Arithmetic overflow in backward pass at activity {nid!r}"
            )
        # Clamp tiny negative zero or numerical epsilon around 0.0 when appropriate
        if abs(late_start) <= tol and late_start < 0.0:
            late_start = 0.0
        lf[nid] = float(normalize_zero(late_finish))
        ls[nid] = float(normalize_zero(late_start))

    # Float & critical flags
    records_by_id: dict[str, ActivityScheduleRecord] = {}
    for nid in topology_order:
        act = graph.activities[nid]
        tf_raw = ls[nid] - es[nid]
        if abs(tf_raw) <= tol:
            tf = 0.0
            is_critical = True
        else:
            tf = float(normalize_zero(tf_raw))
            is_critical = False

        succs = graph.successors[nid]
        earliest_succ_start = min((es[s] for s in succs), default=project_duration)
        ff_raw = earliest_succ_start - ef[nid]
        if abs(ff_raw) <= tol:
            ff = 0.0
        else:
            ff = float(normalize_zero(ff_raw))

        records_by_id[nid] = ActivityScheduleRecord(
            id=nid,
            name=act.name,
            duration=act.duration,
            predecessors=graph.predecessors[nid],
            successors=graph.successors[nid],
            es=es[nid],
            ef=ef[nid],
            ls=ls[nid],
            lf=lf[nid],
            tf=tf,
            ff=ff,
            critical=is_critical,
        )

    critical_set = {nid for nid, rec in records_by_id.items() if rec.critical}
    critical_activities = tuple(nid for nid in topology_order if nid in critical_set)

    # Enumerate deterministic critical paths from critical sources (ES <= tol)
    # along tight critical edges (|EF[u] - ES[v]| <= tol) to critical terminals (|EF[v] - T| <= tol).
    critical_paths: list[tuple[str, ...]] = []
    truncated = False

    critical_sources = sorted(
        nid for nid in graph.source_nodes if nid in critical_set and abs(es[nid]) <= tol
    )

    def dfs_paths(u: str, path: list[str]) -> None:
        nonlocal truncated
        if len(critical_paths) >= config.max_critical_paths:
            truncated = True
            return

        succs = graph.successors[u]
        is_project_terminal = abs(ef[u] - project_duration) <= tol and len(succs) == 0
        if is_project_terminal:
            critical_paths.append(tuple(path))
            return

        tight_succs = [
            v
            for v in sorted(succs)
            if v in critical_set and abs(ef[u] - es[v]) <= tol
        ]
        if not tight_succs:
            # Handle case where a zero-duration or non-terminal dead-end isn't project end,
            # or if a terminal critical path reaches project_duration even with zero-slack branches.
            if abs(ef[u] - project_duration) <= tol:
                critical_paths.append(tuple(path))
            return

        for v in tight_succs:
            path.append(v)
            dfs_paths(v, path)
            path.pop()
            if truncated:
                return

    for src in critical_sources:
        dfs_paths(src, [src])
        if truncated:
            break

    ordered_records = tuple(records_by_id[nid] for nid in topology_order)

    return CpmComputationResult(
        topology_order=topology_order,
        project_duration=project_duration,
        activities=ordered_records,
        critical_activities=critical_activities,
        critical_paths=tuple(critical_paths),
        critical_paths_truncated=truncated,
    )
