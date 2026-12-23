"""Module G — ACP Contract Interface: spu.cpm_schedule ComputationBlock."""

from __future__ import annotations

from typing import Any

from acp_core import (
    CONTRACT_VERSION,
    CORE_VERSION,
    BlockKind,
    BlockSpec,
    ComputationReport,
    DiagnosticCategory,
    DiagnosticItem,
    DiagnosticLevel,
    DomainEvaluation,
    ExecutionOutcome,
    InputValidity,
    Status,
    ToleranceSpec,
)

from .engines.cpm_engine import CpmOverflowError, compute_cpm
from .engines.topology_engine import topological_sort
from .models import parse_network_input, parse_spu_config
from .reporting.report_generator import build_computation_report
from .validation.network_validator import validate_network

SPU_BLOCK_ID = "spu.cpm_schedule"
SPU_DOMAIN = "spu"
SPU_BLOCK_VERSION = "0.1.0"

DEFAULT_SPU_SPEC = BlockSpec(
    id=SPU_BLOCK_ID,
    domain=SPU_DOMAIN,
    block_version=SPU_BLOCK_VERSION,
    contract_version=CONTRACT_VERSION,
    kind=BlockKind.EVALUATOR,
    deterministic=True,
    stateless=True,
    units={
        "duration": "time_unit",
        "ef": "time_unit",
        "es": "time_unit",
        "ff": "time_unit",
        "float_tol": "time_unit",
        "lf": "time_unit",
        "ls": "time_unit",
        "project_duration": "time_unit",
        "tf": "time_unit",
    },
    input_schema_ref="schemas/input.json",
    config_schema_ref="schemas/config.json",
    output_schema_ref="schemas/output.json",
    failure_codes=(
        "CRITICAL_PATHS_TRUNCATED",
        "CYCLIC_DEPENDENCY",
        "DISCONNECTED_NETWORK",
        "DUPLICATE_ACTIVITY_ID",
        "EMPTY_NETWORK",
        "INVALID_CONFIG",
        "INVALID_FIELD",
        "INVALID_TYPE",
        "INVALID_UNIT",
        "MISSING_BOUNDARY_NODES",
        "MISSING_FIELD",
        "MISSING_PREDECESSOR",
        "NEGATIVE_DURATION",
        "NON_FINITE_DURATION",
        "NUMERIC_OVERFLOW",
        "SELF_DEPENDENCY",
        "ZERO_DURATION_ACTIVITY",
    ),
    golden_vectors_ref="tests/golden_vectors/spu_001.json",
    numeric_tolerance=ToleranceSpec(abs_tol=1e-9, rel_tol=1e-12),
)


class SpuCpmScheduleBlock:
    """ACP 2.0 deterministic stateless block implementing spu.cpm_schedule."""

    def __init__(self, spec: BlockSpec = DEFAULT_SPU_SPEC) -> None:
        self._spec = spec

    @property
    def spec(self) -> BlockSpec:
        return self._spec

    def validate_input(self, input_data: Any, config: Any) -> list[DiagnosticItem]:
        """Optional ACP safe_invoke() input_validator hook."""
        _, cfg_diags = parse_spu_config(config)
        _, in_diags = parse_network_input(input_data)
        return cfg_diags + in_diags

    def compute(self, input_data: Any, config: Any) -> ComputationReport[Any]:
        """Execute deterministic structural validation and CPM scheduling."""
        parsed_cfg, cfg_diags = parse_spu_config(config)
        parsed_net, in_diags = parse_network_input(input_data)
        all_input_diags = cfg_diags + in_diags

        if all_input_diags or parsed_cfg is None or parsed_net is None:
            return ComputationReport(
                contract_version=CONTRACT_VERSION,
                core_version=CORE_VERSION,
                block_id=self._spec.id,
                block_version=self._spec.block_version,
                execution_outcome=ExecutionOutcome.COMPLETED,
                input_validity=InputValidity.INVALID,
                domain_evaluation=DomainEvaluation.NOT_EVALUATED,
                status=Status.INVALID_INPUT,
                confidence=None,
                payload=None,
                checks=(),
                diagnostics=tuple(all_input_diags),
            )

        validation = validate_network(parsed_net, parsed_cfg)
        if not validation.can_execute_cpm:
            return build_computation_report(
                spec=self._spec,
                network=parsed_net,
                validation=validation,
                cpm_result=None,
            )

        try:
            topo_order = topological_sort(validation.graph)
            cpm_result = compute_cpm(validation.graph, topo_order, parsed_cfg)
        except CpmOverflowError as exc:
            return ComputationReport(
                contract_version=CONTRACT_VERSION,
                core_version=CORE_VERSION,
                block_id=self._spec.id,
                block_version=self._spec.block_version,
                execution_outcome=ExecutionOutcome.FAILED,
                input_validity=InputValidity.VALID,
                domain_evaluation=DomainEvaluation.NOT_EVALUATED,
                status=Status.ERROR,
                confidence=None,
                payload=None,
                checks=validation.checks,
                diagnostics=(
                    DiagnosticItem(
                        code="NUMERIC_OVERFLOW",
                        category=DiagnosticCategory.EXECUTION,
                        level=DiagnosticLevel.ERROR,
                        field="duration",
                        message=str(exc),
                    ),
                ),
            )

        return build_computation_report(
            spec=self._spec,
            network=parsed_net,
            validation=validation,
            cpm_result=cpm_result,
        )
