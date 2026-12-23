"""Module F — Report Generator: constructs ACP ComputationReport payloads."""

from __future__ import annotations

from typing import Any

from acp_core import (
    CONTRACT_VERSION,
    CORE_VERSION,
    BlockSpec,
    CheckOutcome,
    CheckSeverity,
    ComputationReport,
    DiagnosticCategory,
    DiagnosticItem,
    DiagnosticLevel,
    DomainEvaluation,
    ExecutionOutcome,
    InputValidity,
    derive_status,
)

from ..engines.cpm_engine import CpmComputationResult
from ..models import SpuNetworkInput
from ..validation.network_validator import NetworkValidationResult


def build_computation_report(
    spec: BlockSpec,
    network: SpuNetworkInput,
    validation: NetworkValidationResult,
    cpm_result: CpmComputationResult | None,
) -> ComputationReport[dict[str, Any]]:
    """Build deterministic ACP ComputationReport from validation and CPM outcomes."""
    checks = list(validation.checks)
    diagnostics = list(validation.diagnostics)

    if cpm_result is not None:
        schedule_ok = all(
            rec.ef >= rec.es and rec.lf >= rec.ls and rec.tf >= 0.0
            for rec in cpm_result.activities
        )
        checks.append(
            CheckOutcome(
                id="spu.cpm_schedule_integrity",
                passed=schedule_ok and len(cpm_result.critical_paths) >= 1,
                severity=CheckSeverity.VIOLATION,
                observed=len(cpm_result.critical_paths),
                limit=1,
                margin=float(len(cpm_result.critical_paths) - 1),
                unit="paths",
            )
        )
        if cpm_result.critical_paths_truncated:
            diagnostics.append(
                DiagnosticItem(
                    code="CRITICAL_PATHS_TRUNCATED",
                    category=DiagnosticCategory.DOMAIN,
                    level=DiagnosticLevel.INFO,
                    field="critical_paths",
                    message=(
                        f"Critical path enumeration capped at {len(cpm_result.critical_paths)} paths"
                    ),
                )
            )

        payload: dict[str, Any] = {
            "activities": [rec.to_dict() for rec in cpm_result.activities],
            "connected_components": validation.connected_components,
            "cpm_executed": True,
            "critical_activities": list(cpm_result.critical_activities),
            "critical_paths": [list(p) for p in cpm_result.critical_paths],
            "critical_paths_truncated": cpm_result.critical_paths_truncated,
            "cycle_path": None,
            "input_valid": True,
            "missing_predecessors": [],
            "network_valid": True,
            "project_duration": cpm_result.project_duration,
            "project_id": network.project_id,
            "self_dependencies": [],
            "source_nodes": list(validation.graph.source_nodes),
            "terminal_nodes": list(validation.graph.terminal_nodes),
            "topology_order": list(cpm_result.topology_order),
            "unit": network.unit,
        }
    else:
        payload = {
            "activities": [],
            "connected_components": validation.connected_components,
            "cpm_executed": False,
            "critical_activities": [],
            "critical_paths": [],
            "critical_paths_truncated": False,
            "cycle_path": (
                list(validation.cycle_path) if validation.cycle_path is not None else None
            ),
            "input_valid": True,
            "missing_predecessors": list(validation.missing_predecessors),
            "network_valid": False,
            "project_duration": None,
            "project_id": network.project_id,
            "self_dependencies": list(validation.self_dependencies),
            "source_nodes": list(validation.graph.source_nodes),
            "terminal_nodes": list(validation.graph.terminal_nodes),
            "topology_order": [],
            "unit": network.unit,
        }

    status = derive_status(
        ExecutionOutcome.COMPLETED,
        InputValidity.VALID,
        validation.domain_evaluation,
    )

    return ComputationReport(
        contract_version=CONTRACT_VERSION,
        core_version=CORE_VERSION,
        block_id=spec.id,
        block_version=spec.block_version,
        execution_outcome=ExecutionOutcome.COMPLETED,
        input_validity=InputValidity.VALID,
        domain_evaluation=validation.domain_evaluation,
        status=status,
        confidence=None,
        payload=payload,
        checks=tuple(checks),
        diagnostics=tuple(diagnostics),
    )
