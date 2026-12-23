"""Example B — Custom Primitive demonstrating extension without modifying SPU Core or ACP Core."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from acp_core import (
    CONTRACT_VERSION,
    CORE_VERSION,
    BlockKind,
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
    Status,
    derive_status,
)
from spu_core import (
    ConstraintSpec,
    DomainDescriptor,
    DomainRegistry,
    ParameterSpec,
    PrimitiveDescriptor,
    PrimitiveRegistration,
    PrimitiveRegistry,
    StructureModel,
)

CUSTOM_DOMAIN_DESCRIPTOR = DomainDescriptor(
    domain_id="custom",
    domain_name="Custom Extension",
    version="0.2.0",
    description="Developer extension demonstration showing pluggable primitives on SPU Core.",
    primary_structure_types=("entity_relation", "generic_structure"),
)


class CustomAttributeAuditBlock:
    """Minimal ACP ComputationBlock auditing whether elements declare a required attribute."""

    _spec = BlockSpec(
        id="custom.attribute_audit",
        domain="custom",
        block_version="0.2.0",
        contract_version=CONTRACT_VERSION,
        kind=BlockKind.EVALUATOR,
        deterministic=True,
        stateless=True,
        units={"coverage_ratio": "ratio", "missing_count": "elements"},
        input_schema_ref="schemas/custom_audit_input.json",
        config_schema_ref="schemas/custom_audit_config.json",
        output_schema_ref="schemas/custom_audit_output.json",
        failure_codes=("INVALID_INPUT_PAYLOAD", "MISSING_REQUIRED_ATTRIBUTE"),
    )

    @property
    def spec(self) -> BlockSpec:
        return self._spec

    def compute(self, input_data: Any, config: Any) -> ComputationReport[Any]:
        del config
        if not isinstance(input_data, Mapping) or not input_data.get("elements"):
            return ComputationReport(
                contract_version=CONTRACT_VERSION,
                core_version=CORE_VERSION,
                block_id=self._spec.id,
                block_version=self._spec.block_version,
                execution_outcome=ExecutionOutcome.COMPLETED,
                input_validity=InputValidity.INVALID,
                domain_evaluation=DomainEvaluation.NOT_EVALUATED,
                status=Status.INVALID_INPUT,
                payload=None,
                diagnostics=(
                    DiagnosticItem(
                        code="INVALID_INPUT_PAYLOAD",
                        category=DiagnosticCategory.INPUT,
                        level=DiagnosticLevel.ERROR,
                        field="input",
                        message="Expected non-empty elements list for attribute audit",
                    ),
                ),
            )

        elements = list(input_data["elements"])
        required_attr = str(input_data.get("required_attribute", "owner")).strip() or "owner"

        missing_ids: list[str] = []
        present_ids: list[str] = []
        for el in elements:
            eid = str(el["id"])
            attrs = el.get("attributes") or {}
            if required_attr in attrs and attrs[required_attr] not in (None, ""):
                present_ids.append(eid)
            else:
                missing_ids.append(eid)

        missing_ids.sort()
        present_ids.sort()
        total = len(elements)
        coverage = len(present_ids) / total
        passed = len(missing_ids) == 0

        domain_eval = DomainEvaluation.VALID if passed else DomainEvaluation.VIOLATION
        diags = () if passed else (
            DiagnosticItem(
                code="MISSING_REQUIRED_ATTRIBUTE",
                category=DiagnosticCategory.DOMAIN,
                level=DiagnosticLevel.ERROR,
                field=f"elements[*].attributes.{required_attr}",
                message=(
                    f"{len(missing_ids)} element(s) missing required attribute {required_attr!r}: "
                    f"{', '.join(missing_ids)}"
                ),
            ),
        )

        checks = (
            CheckOutcome(
                id="custom.attribute_coverage",
                passed=passed,
                severity=CheckSeverity.VIOLATION,
                observed=coverage,
                limit=1.0,
                margin=coverage - 1.0,
                unit="ratio",
            ),
        )

        return ComputationReport(
            contract_version=CONTRACT_VERSION,
            core_version=CORE_VERSION,
            block_id=self._spec.id,
            block_version=self._spec.block_version,
            execution_outcome=ExecutionOutcome.COMPLETED,
            input_validity=InputValidity.VALID,
            domain_evaluation=domain_eval,
            status=derive_status(ExecutionOutcome.COMPLETED, InputValidity.VALID, domain_eval),
            payload={
                "coverage_ratio": coverage,
                "missing_element_ids": missing_ids,
                "present_element_ids": present_ids,
                "required_attribute": required_attr,
                "total_elements": total,
            },
            checks=checks,
            diagnostics=diags,
        )


def _adapt_custom_input(
    structure: StructureModel,
    parameters: Sequence[ParameterSpec],
    constraints: Sequence[ConstraintSpec],
) -> dict[str, Any]:
    del constraints
    param_map = {p.name: p.value for p in parameters}
    return {
        "elements": [e.to_dict() for e in structure.elements],
        "required_attribute": str(param_map.get("required_attribute", "owner")),
    }


def register_custom_primitive(
    primitive_registry: PrimitiveRegistry,
    domain_registry: DomainRegistry | None = None,
) -> PrimitiveRegistration:
    """Register custom.attribute_audit with SPU Core."""
    if domain_registry is not None and domain_registry.get("custom") is None:
        domain_registry.register(CUSTOM_DOMAIN_DESCRIPTOR)

    block = CustomAttributeAuditBlock()
    reg = PrimitiveRegistration(
        descriptor=PrimitiveDescriptor(
            primitive_id=block.spec.id,
            primitive_version=block.spec.block_version,
            domain_id="custom",
            description=(
                "Custom extension example checking that every structural element defines a "
                "named required attribute."
            ),
            supported_structure_types=("entity_relation", "generic_structure", "workflow_graph", "directed_graph", "dag"),
            required_capabilities=(),
            acp_contract_version=block.spec.contract_version,
            uses_acp_safe_invoke=True,
            visualization_kind="generic_summary",
        ),
        block=block,
        input_adapter=_adapt_custom_input,
    )
    if primitive_registry.get(reg.descriptor.primitive_id) is None:
        primitive_registry.register(reg)
    return reg
