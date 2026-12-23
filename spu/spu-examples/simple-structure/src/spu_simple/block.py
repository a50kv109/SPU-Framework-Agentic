"""Example A (Simple Structure Primitive) and Digital SPU workflow primitive."""

from __future__ import annotations

from collections import Counter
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

GENERIC_DOMAIN_DESCRIPTOR = DomainDescriptor(
    domain_id="generic",
    domain_name="Generic Structural",
    version="0.2.0",
    description="Domain-neutral structural inspection and verification primitives.",
    primary_structure_types=("entity_relation", "generic_structure"),
)

DIGITAL_DOMAIN_DESCRIPTOR = DomainDescriptor(
    domain_id="digital",
    domain_name="Digital SPU",
    version="0.2.0",
    description=(
        "Digital workflow, AI agent coordination, and tool-routing structural primitives "
        "built on SPU Core 0.2.0."
    ),
    primary_structure_types=("workflow_graph", "directed_graph"),
)


class SimpleStructureSummaryBlock:
    """Example A: evaluates any generic StructureModel without CPM fields."""

    _spec = BlockSpec(
        id="simple.structure_summary",
        domain="simple",
        block_version="0.2.0",
        contract_version=CONTRACT_VERSION,
        kind=BlockKind.EVALUATOR,
        deterministic=True,
        stateless=True,
        units={
            "element_count": "elements",
            "isolated_elements": "elements",
            "relationship_count": "relationships",
        },
        input_schema_ref="schemas/simple_input.json",
        config_schema_ref="schemas/simple_config.json",
        output_schema_ref="schemas/simple_output.json",
        failure_codes=("EMPTY_ELEMENTS", "INVALID_INPUT_PAYLOAD", "ISOLATED_ELEMENTS_PRESENT"),
    )

    @property
    def spec(self) -> BlockSpec:
        return self._spec

    def compute(self, input_data: Any, config: Any) -> ComputationReport[Any]:
        del config
        if not isinstance(input_data, Mapping) or "elements" not in input_data:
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
                        message="Expected prepared structure mapping with 'elements'",
                    ),
                ),
            )

        elements = list(input_data.get("elements") or [])
        relationships = list(input_data.get("relationships") or [])
        parameters = list(input_data.get("parameters") or [])
        constraints = list(input_data.get("constraints") or [])

        if len(elements) == 0:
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
                        code="EMPTY_ELEMENTS",
                        category=DiagnosticCategory.INPUT,
                        level=DiagnosticLevel.ERROR,
                        field="elements",
                        message="Structure must contain at least one element",
                    ),
                ),
            )

        element_kinds = dict(sorted(Counter(str(el.get("kind", "element")) for el in elements).items()))
        rel_kinds = dict(sorted(Counter(str(rel.get("kind", "relation")) for rel in relationships).items()))

        connected_ids: set[str] = set()
        degree: dict[str, int] = {str(el["id"]): 0 for el in elements}
        for rel in relationships:
            src = str(rel.get("source_id", ""))
            tgt = str(rel.get("target_id", ""))
            if src in degree:
                degree[src] += 1
                connected_ids.add(src)
            if tgt in degree:
                degree[tgt] += 1
                connected_ids.add(tgt)

        isolated = sorted(eid for eid, deg in degree.items() if deg == 0)
        all_connected = len(isolated) == 0 or len(elements) == 1
        domain_eval = DomainEvaluation.VALID if all_connected else DomainEvaluation.DEGRADED

        diagnostics: list[DiagnosticItem] = []
        if not all_connected:
            diagnostics.append(
                DiagnosticItem(
                    code="ISOLATED_ELEMENTS_PRESENT",
                    category=DiagnosticCategory.DOMAIN,
                    level=DiagnosticLevel.WARNING,
                    field="elements",
                    message=f"Isolated elements without relationships: {', '.join(isolated)}",
                )
            )

        checks = (
            CheckOutcome(
                id="simple.non_empty_elements",
                passed=True,
                severity=CheckSeverity.VIOLATION,
                observed=len(elements),
                limit=1,
                margin=float(len(elements) - 1),
                unit="elements",
            ),
            CheckOutcome(
                id="simple.element_connectivity",
                passed=all_connected,
                severity=CheckSeverity.WARNING,
                observed=len(isolated),
                limit=0,
                margin=float(-len(isolated)),
                unit="elements",
            ),
        )

        payload = {
            "constraint_count": len(constraints),
            "degrees": {k: degree[k] for k in sorted(degree.keys())},
            "element_count": len(elements),
            "element_kinds": element_kinds,
            "isolated_elements": isolated,
            "parameter_count": len(parameters),
            "relationship_count": len(relationships),
            "relationship_kinds": rel_kinds,
            "structure_id": str(input_data.get("structure_id", "")),
            "structure_type": str(input_data.get("structure_type", "")),
        }

        return ComputationReport(
            contract_version=CONTRACT_VERSION,
            core_version=CORE_VERSION,
            block_id=self._spec.id,
            block_version=self._spec.block_version,
            execution_outcome=ExecutionOutcome.COMPLETED,
            input_validity=InputValidity.VALID,
            domain_evaluation=domain_eval,
            status=derive_status(ExecutionOutcome.COMPLETED, InputValidity.VALID, domain_eval),
            payload=payload,
            checks=checks,
            diagnostics=tuple(diagnostics),
        )


class DigitalWorkflowCheckBlock:
    """Digital SPU demo primitive: validates agent/tool workflow connectivity and handoffs."""

    _spec = BlockSpec(
        id="digital.workflow_check",
        domain="digital",
        block_version="0.2.0",
        contract_version=CONTRACT_VERSION,
        kind=BlockKind.VALIDATOR,
        deterministic=True,
        stateless=True,
        units={"entry_nodes": "nodes", "exit_nodes": "nodes", "steps": "nodes"},
        input_schema_ref="schemas/digital_workflow_input.json",
        config_schema_ref="schemas/digital_workflow_config.json",
        output_schema_ref="schemas/digital_workflow_output.json",
        failure_codes=("INVALID_INPUT_PAYLOAD", "NO_ENTRY_STEP", "NO_EXIT_STEP"),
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
                        message="Expected non-empty workflow structure",
                    ),
                ),
            )

        elements = list(input_data["elements"])
        relationships = list(input_data.get("relationships") or [])
        ids = sorted(str(el["id"]) for el in elements)
        in_deg = {eid: 0 for eid in ids}
        out_deg = {eid: 0 for eid in ids}

        for rel in relationships:
            src = str(rel.get("source_id", ""))
            tgt = str(rel.get("target_id", ""))
            if src in out_deg and tgt in in_deg:
                out_deg[src] += 1
                in_deg[tgt] += 1

        entry_nodes = [eid for eid in ids if in_deg[eid] == 0]
        exit_nodes = [eid for eid in ids if out_deg[eid] == 0]

        diags: list[DiagnosticItem] = []
        if not entry_nodes:
            diags.append(
                DiagnosticItem(
                    code="NO_ENTRY_STEP",
                    category=DiagnosticCategory.DOMAIN,
                    level=DiagnosticLevel.ERROR,
                    field="elements",
                    message="Digital workflow has no entry node (in-degree 0)",
                )
            )
        if not exit_nodes:
            diags.append(
                DiagnosticItem(
                    code="NO_EXIT_STEP",
                    category=DiagnosticCategory.DOMAIN,
                    level=DiagnosticLevel.ERROR,
                    field="elements",
                    message="Digital workflow has no terminal exit node (out-degree 0)",
                )
            )

        valid_workflow = bool(entry_nodes and exit_nodes)
        domain_eval = DomainEvaluation.VALID if valid_workflow else DomainEvaluation.VIOLATION
        checks = (
            CheckOutcome(
                id="digital.entry_steps",
                passed=bool(entry_nodes),
                severity=CheckSeverity.VIOLATION,
                observed=len(entry_nodes),
                limit=1,
                margin=float(len(entry_nodes) - 1),
                unit="nodes",
            ),
            CheckOutcome(
                id="digital.exit_steps",
                passed=bool(exit_nodes),
                severity=CheckSeverity.VIOLATION,
                observed=len(exit_nodes),
                limit=1,
                margin=float(len(exit_nodes) - 1),
                unit="nodes",
            ),
        )

        role_counts = dict(sorted(Counter(str(el.get("kind", "step")) for el in elements).items()))
        payload = {
            "entry_nodes": entry_nodes,
            "exit_nodes": exit_nodes,
            "handoff_count": len(relationships),
            "role_counts": role_counts,
            "step_count": len(elements),
            "structure_id": str(input_data.get("structure_id", "")),
            "workflow_valid": valid_workflow,
        }

        return ComputationReport(
            contract_version=CONTRACT_VERSION,
            core_version=CORE_VERSION,
            block_id=self._spec.id,
            block_version=self._spec.block_version,
            execution_outcome=ExecutionOutcome.COMPLETED,
            input_validity=InputValidity.VALID,
            domain_evaluation=domain_eval,
            status=derive_status(ExecutionOutcome.COMPLETED, InputValidity.VALID, domain_eval),
            payload=payload,
            checks=checks,
            diagnostics=tuple(diags),
        )


def _adapt_structure(
    structure: StructureModel,
    parameters: Sequence[ParameterSpec],
    constraints: Sequence[ConstraintSpec],
) -> dict[str, Any]:
    return {
        "constraints": [c.to_dict() for c in constraints],
        "elements": [e.to_dict() for e in structure.elements],
        "metadata": dict(structure.metadata),
        "parameters": [p.to_dict() for p in parameters],
        "relationships": [r.to_dict() for r in structure.relationships],
        "structure_id": structure.structure_id,
        "structure_type": structure.structure_type,
    }


def register_simple_and_digital_primitives(
    primitive_registry: PrimitiveRegistry,
    domain_registry: DomainRegistry | None = None,
) -> tuple[PrimitiveRegistration, PrimitiveRegistration]:
    """Register simple.structure_summary and digital.workflow_check with SPU Core."""
    if domain_registry is not None:
        if domain_registry.get("generic") is None:
            domain_registry.register(GENERIC_DOMAIN_DESCRIPTOR)
        if domain_registry.get("digital") is None:
            domain_registry.register(DIGITAL_DOMAIN_DESCRIPTOR)

    simple_block = SimpleStructureSummaryBlock()
    simple_reg = PrimitiveRegistration(
        descriptor=PrimitiveDescriptor(
            primitive_id=simple_block.spec.id,
            primitive_version=simple_block.spec.block_version,
            domain_id="generic",
            description=(
                "Domain-neutral structural summary evaluator operating on entity-relation and "
                "generic structures without scheduling assumptions."
            ),
            supported_structure_types=("entity_relation", "generic_structure", "workflow_graph", "directed_graph", "dag"),
            required_capabilities=(),
            acp_contract_version=simple_block.spec.contract_version,
            uses_acp_safe_invoke=True,
            visualization_kind="generic_summary",
        ),
        block=simple_block,
        input_adapter=_adapt_structure,
    )

    digital_block = DigitalWorkflowCheckBlock()
    digital_reg = PrimitiveRegistration(
        descriptor=PrimitiveDescriptor(
            primitive_id=digital_block.spec.id,
            primitive_version=digital_block.spec.block_version,
            domain_id="digital",
            description=(
                "Digital SPU workflow evaluator validating agent/tool handoff graphs for "
                "entry points, terminal exits, and structural role distribution."
            ),
            supported_structure_types=("workflow_graph", "directed_graph", "dag"),
            required_capabilities=(),
            acp_contract_version=digital_block.spec.contract_version,
            uses_acp_safe_invoke=True,
            visualization_kind="digital_workflow",
        ),
        block=digital_block,
        input_adapter=_adapt_structure,
    )

    if primitive_registry.get(simple_reg.descriptor.primitive_id) is None:
        primitive_registry.register(simple_reg)
    if primitive_registry.get(digital_reg.descriptor.primitive_id) is None:
        primitive_registry.register(digital_reg)

    return simple_reg, digital_reg
