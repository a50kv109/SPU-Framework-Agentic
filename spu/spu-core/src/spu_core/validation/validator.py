"""Domain-neutral structural and compatibility validation for SPU Core 0.2.0."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from acp_core import (
    CONTRACT_VERSION,
    DiagnosticCategory,
    DiagnosticItem,
    DiagnosticLevel,
    is_contract_compatible,
)

from ..contracts.descriptors import PrimitiveRegistration, StructuralModelAdapter
from ..models.constraints import ConstraintSpec, validate_constraint_spec
from ..models.parameters import ParameterSpec
from ..models.structure import StructureModel


@dataclass(frozen=True, slots=True)
class StructureValidationResult:
    valid: bool
    diagnostics: tuple[DiagnosticItem, ...]
    known_element_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CompatibilityCheckResult:
    compatible: bool
    diagnostics: tuple[DiagnosticItem, ...]


def validate_generic_structure(
    structure: StructureModel,
    parameters: Sequence[ParameterSpec] = (),
    constraints: Sequence[ConstraintSpec] = (),
    *,
    allow_dangling_relationships: bool = False,
) -> StructureValidationResult:
    """Validate universal well-formedness of a StructureModel without domain assumptions."""
    diags: list[DiagnosticItem] = []

    if len(structure.elements) == 0:
        diags.append(
            DiagnosticItem(
                code="EMPTY_STRUCTURE",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="structure.elements",
                message="Structure must contain at least one element",
            )
        )

    seen_elements: set[str] = set()
    for idx, el in enumerate(structure.elements):
        if el.id in seen_elements:
            diags.append(
                DiagnosticItem(
                    code="DUPLICATE_ELEMENT_ID",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"structure.elements[{idx}].id",
                    message=f"Duplicate element id {el.id!r}",
                )
            )
        else:
            seen_elements.add(el.id)

    seen_rels: set[str] = set()
    for idx, rel in enumerate(structure.relationships):
        if rel.id in seen_rels:
            diags.append(
                DiagnosticItem(
                    code="DUPLICATE_RELATIONSHIP_ID",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"structure.relationships[{idx}].id",
                    message=f"Duplicate relationship id {rel.id!r}",
                )
            )
        else:
            seen_rels.add(rel.id)

        if not allow_dangling_relationships:
            if rel.source_id not in seen_elements:
                diags.append(
                    DiagnosticItem(
                        code="UNKNOWN_RELATIONSHIP_SOURCE",
                        category=DiagnosticCategory.INPUT,
                        level=DiagnosticLevel.ERROR,
                        field=f"structure.relationships[{idx}].source_id",
                        message=(
                            f"Relationship {rel.id!r} references unknown source_id {rel.source_id!r}"
                        ),
                    )
                )
            if rel.target_id not in seen_elements:
                diags.append(
                    DiagnosticItem(
                        code="UNKNOWN_RELATIONSHIP_TARGET",
                        category=DiagnosticCategory.INPUT,
                        level=DiagnosticLevel.ERROR,
                        field=f"structure.relationships[{idx}].target_id",
                        message=(
                            f"Relationship {rel.id!r} references unknown target_id {rel.target_id!r}"
                        ),
                    )
                )

    seen_params: set[str] = set()
    for p in parameters:
        if p.name in seen_params:
            diags.append(
                DiagnosticItem(
                    code="DUPLICATE_PARAMETER",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"parameters.{p.name}",
                    message=f"Duplicate parameter {p.name!r}",
                )
            )
        else:
            seen_params.add(p.name)

    seen_constraints: set[str] = set()
    for c in constraints:
        if c.constraint_id in seen_constraints:
            diags.append(
                DiagnosticItem(
                    code="DUPLICATE_CONSTRAINT_ID",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"constraints.{c.constraint_id}",
                    message=f"Duplicate constraint id {c.constraint_id!r}",
                )
            )
        else:
            seen_constraints.add(c.constraint_id)
        diags.extend(validate_constraint_spec(c, seen_elements))

    has_error = any(d.level is DiagnosticLevel.ERROR for d in diags)
    return StructureValidationResult(
        valid=not has_error,
        diagnostics=tuple(diags),
        known_element_ids=tuple(sorted(seen_elements)),
    )


def validate_compatibility(
    structure: StructureModel,
    model_adapter: StructuralModelAdapter | None,
    primitive: PrimitiveRegistration,
) -> CompatibilityCheckResult:
    """Validate structural type, capabilities, and ACP contract compatibility."""
    diags: list[DiagnosticItem] = []

    if model_adapter is None:
        diags.append(
            DiagnosticItem(
                code="STRUCTURAL_MODEL_NOT_FOUND",
                category=DiagnosticCategory.COMPATIBILITY,
                level=DiagnosticLevel.ERROR,
                field="structural_model_id",
                message=f"No registered structural model adapter handles {structure.structure_type!r}",
            )
        )
    elif structure.structure_type not in model_adapter.descriptor.supported_structure_types:
        diags.append(
            DiagnosticItem(
                code="INCOMPATIBLE_STRUCTURAL_MODEL",
                category=DiagnosticCategory.COMPATIBILITY,
                level=DiagnosticLevel.ERROR,
                field="structure.structure_type",
                message=(
                    f"Structural model {model_adapter.descriptor.model_id!r} does not support "
                    f"structure_type {structure.structure_type!r}"
                ),
            )
        )

    if structure.structure_type not in primitive.descriptor.supported_structure_types:
        diags.append(
            DiagnosticItem(
                code="INCOMPATIBLE_PRIMITIVE_STRUCTURE",
                category=DiagnosticCategory.COMPATIBILITY,
                level=DiagnosticLevel.ERROR,
                field="primitive_id",
                message=(
                    f"Primitive {primitive.descriptor.primitive_id!r} supports "
                    f"{list(primitive.descriptor.supported_structure_types)}, "
                    f"got {structure.structure_type!r}"
                ),
            )
        )

    if model_adapter is not None:
        avail_caps = set(model_adapter.descriptor.capabilities)
        missing_caps = [
            cap
            for cap in primitive.descriptor.required_capabilities
            if cap not in avail_caps
        ]
        if missing_caps:
            diags.append(
                DiagnosticItem(
                    code="MISSING_MODEL_CAPABILITIES",
                    category=DiagnosticCategory.COMPATIBILITY,
                    level=DiagnosticLevel.ERROR,
                    field="primitive_id",
                    message=(
                        f"Structural model {model_adapter.descriptor.model_id!r} lacks required "
                        f"capabilities {missing_caps} for primitive {primitive.descriptor.primitive_id!r}"
                    ),
                )
            )

    if not is_contract_compatible(primitive.block_spec.contract_version, CONTRACT_VERSION):
        diags.append(
            DiagnosticItem(
                code="INCOMPATIBLE_ACP_CONTRACT",
                category=DiagnosticCategory.COMPATIBILITY,
                level=DiagnosticLevel.ERROR,
                field="primitive_id",
                message=(
                    f"Primitive ACP contract {primitive.block_spec.contract_version!r} "
                    f"is incompatible with ACP Core {CONTRACT_VERSION!r}"
                ),
            )
        )

    return CompatibilityCheckResult(
        compatible=len(diags) == 0,
        diagnostics=tuple(diags),
    )
