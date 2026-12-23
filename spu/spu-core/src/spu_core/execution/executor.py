"""Execution Interface: orchestrates validation, compatibility, and ACP safe_invoke()."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from acp_core import (
    CONTRACT_VERSION,
    CORE_VERSION,
    ComputationReport,
    DiagnosticItem,
    DomainEvaluation,
    ExecutionOutcome,
    InputValidity,
    Status,
    safe_invoke,
)

from ..contracts.descriptors import PrimitiveRegistration, StructuralModelAdapter
from ..models.constraints import ConstraintSpec
from ..models.parameters import ParameterSpec
from ..models.structure import StructureModel
from ..registry.registries import PrimitiveRegistry, StructuralModelRegistry
from ..reporting.report_adapter import SpuExecutionResult
from ..validation.validator import validate_compatibility, validate_generic_structure


class SpuExecutor:
    """Stateless execution coordinator connecting StructureModel, Adapter, Primitive, and ACP Core."""

    def __init__(
        self,
        model_registry: StructuralModelRegistry,
        primitive_registry: PrimitiveRegistry,
    ) -> None:
        self._model_registry = model_registry
        self._primitive_registry = primitive_registry

    def _resolve_model_adapter(
        self,
        structure: StructureModel,
        structural_model_id: str | None,
    ) -> StructuralModelAdapter | None:
        if structural_model_id is not None:
            return self._model_registry.get(structural_model_id)
        matches = self._model_registry.find_for_structure_type(structure.structure_type)
        return matches[0] if matches else None

    def validate_task(
        self,
        structure: StructureModel,
        *,
        primitive_id: str,
        structural_model_id: str | None = None,
        parameters: Sequence[ParameterSpec] = (),
        constraints: Sequence[ConstraintSpec] = (),
    ) -> tuple[bool, list[DiagnosticItem], StructuralModelAdapter | None, PrimitiveRegistration | None]:
        """Run generic structure validation, adapter validation, and primitive compatibility checks."""
        primitive = self._primitive_registry.get(primitive_id)
        adapter = self._resolve_model_adapter(structure, structural_model_id)

        all_diags: list[DiagnosticItem] = []

        # Allow structural adapter to declare whether open/external refs are handled by domain block
        allow_dangling = bool(
            adapter is not None and "external_references_checked_by_primitive" in adapter.descriptor.capabilities
        )
        gen_res = validate_generic_structure(
            structure,
            parameters,
            constraints,
            allow_dangling_relationships=allow_dangling,
        )
        all_diags.extend(gen_res.diagnostics)

        if primitive is None:
            from acp_core import DiagnosticCategory, DiagnosticLevel

            all_diags.append(
                DiagnosticItem(
                    code="PRIMITIVE_NOT_FOUND",
                    category=DiagnosticCategory.COMPATIBILITY,
                    level=DiagnosticLevel.ERROR,
                    field="primitive_id",
                    message=f"Primitive {primitive_id!r} is not registered in SPU PrimitiveRegistry",
                )
            )
            return False, all_diags, adapter, None

        compat = validate_compatibility(structure, adapter, primitive)
        all_diags.extend(compat.diagnostics)

        if adapter is not None and compat.compatible and gen_res.valid:
            adapter_diags = adapter.validate_structure(structure, parameters, constraints)
            all_diags.extend(adapter_diags)

        has_error = any(d.level.value == "ERROR" for d in all_diags)
        return (not has_error), all_diags, adapter, primitive

    def execute(
        self,
        structure: StructureModel,
        *,
        primitive_id: str,
        structural_model_id: str | None = None,
        parameters: Sequence[ParameterSpec] = (),
        constraints: Sequence[ConstraintSpec] = (),
        config: Any = None,
    ) -> SpuExecutionResult:
        """Validate task, check compatibility, adapt input, and invoke ACP safe_invoke()."""
        ok, diags, adapter, primitive = self.validate_task(
            structure,
            primitive_id=primitive_id,
            structural_model_id=structural_model_id,
            parameters=parameters,
            constraints=constraints,
        )

        adapter_id = adapter.descriptor.model_id if adapter is not None else (structural_model_id or "unresolved")

        if not ok or primitive is None:
            # Construct a clean ACP-aligned report when SPU pre-flight fails
            is_compat_err = any(d.category.value == "COMPATIBILITY" for d in diags)
            report = ComputationReport(
                contract_version=CONTRACT_VERSION,
                core_version=CORE_VERSION,
                block_id=primitive.block_spec.id if primitive is not None else "spu.framework",
                block_version=primitive.block_spec.block_version if primitive is not None else "0.2.0",
                execution_outcome=(
                    ExecutionOutcome.FAILED if is_compat_err else ExecutionOutcome.COMPLETED
                ),
                input_validity=(
                    InputValidity.NOT_CHECKED if is_compat_err else InputValidity.INVALID
                ),
                domain_evaluation=DomainEvaluation.NOT_EVALUATED,
                status=Status.ERROR if is_compat_err else Status.INVALID_INPUT,
                confidence=None,
                payload=None,
                checks=(),
                diagnostics=tuple(diags),
            )
            return SpuExecutionResult(
                structure_id=structure.structure_id,
                structure_type=structure.structure_type,
                structural_model_id=adapter_id,
                primitive_id=primitive_id,
                primitive_version=primitive.descriptor.primitive_version if primitive else "0.0.0",
                domain_id=primitive.descriptor.domain_id if primitive else "unresolved",
                visualization_kind=primitive.descriptor.visualization_kind if primitive else "generic_summary",
                spu_validation_passed=False,
                spu_diagnostics=tuple(diags),
                report=report,
            )

        prepared_input = primitive.input_adapter(structure, parameters, constraints)
        report = safe_invoke(
            primitive.block,
            prepared_input,
            config,
            include_config_fingerprint=True,
        )

        return SpuExecutionResult(
            structure_id=structure.structure_id,
            structure_type=structure.structure_type,
            structural_model_id=adapter_id,
            primitive_id=primitive.descriptor.primitive_id,
            primitive_version=primitive.descriptor.primitive_version,
            domain_id=primitive.descriptor.domain_id,
            visualization_kind=primitive.descriptor.visualization_kind,
            spu_validation_passed=True,
            spu_diagnostics=tuple(diags),
            report=report,
        )
