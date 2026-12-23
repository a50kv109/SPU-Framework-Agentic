"""Pluggable structural model adapters: DirectedGraphAdapter and EntityRelationAdapter."""

from __future__ import annotations

from collections.abc import Sequence

from acp_core import DiagnosticCategory, DiagnosticItem, DiagnosticLevel
from spu_core import (
    ConstraintSpec,
    ParameterSpec,
    StructuralModelDescriptor,
    StructuralModelRegistry,
    StructureModel,
)


class DirectedGraphAdapter:
    """Structural model adapter for directed graphs and DAG structures."""

    _descriptor = StructuralModelDescriptor(
        model_id="structural.dag",
        model_version="0.2.0",
        description=(
            "Directed graph structural adapter supporting dependency relationships "
            "and acyclic graph validation hooks."
        ),
        supported_structure_types=("directed_graph", "dag"),
        capabilities=(
            "directed_edges",
            "topological_layering",
            "external_references_checked_by_primitive",
        ),
        supports_validation=True,
        supports_conversion=False,
    )

    @property
    def descriptor(self) -> StructuralModelDescriptor:
        return self._descriptor

    def validate_structure(
        self,
        structure: StructureModel,
        parameters: Sequence[ParameterSpec],
        constraints: Sequence[ConstraintSpec],
    ) -> list[DiagnosticItem]:
        diags: list[DiagnosticItem] = []
        if structure.structure_type not in self._descriptor.supported_structure_types:
            diags.append(
                DiagnosticItem(
                    code="UNSUPPORTED_STRUCTURE_TYPE",
                    category=DiagnosticCategory.COMPATIBILITY,
                    level=DiagnosticLevel.ERROR,
                    field="structure.structure_type",
                    message=(
                        f"DirectedGraphAdapter does not support {structure.structure_type!r}"
                    ),
                )
            )
        return diags


class EntityRelationAdapter:
    """Structural model adapter for general non-DAG entity-relationship and workflow structures."""

    _descriptor = StructuralModelDescriptor(
        model_id="structural.entity_relation",
        model_version="0.2.0",
        description=(
            "Domain-neutral entity and relationship adapter for flat sets, "
            "geometric/component relations, and non-DAG workflows."
        ),
        supported_structure_types=("entity_relation", "generic_structure", "workflow_graph"),
        capabilities=(
            "non_dag_relations",
            "attribute_containers",
        ),
        supports_validation=True,
        supports_conversion=False,
    )

    @property
    def descriptor(self) -> StructuralModelDescriptor:
        return self._descriptor

    def validate_structure(
        self,
        structure: StructureModel,
        parameters: Sequence[ParameterSpec],
        constraints: Sequence[ConstraintSpec],
    ) -> list[DiagnosticItem]:
        diags: list[DiagnosticItem] = []
        if structure.structure_type not in self._descriptor.supported_structure_types:
            diags.append(
                DiagnosticItem(
                    code="UNSUPPORTED_STRUCTURE_TYPE",
                    category=DiagnosticCategory.COMPATIBILITY,
                    level=DiagnosticLevel.ERROR,
                    field="structure.structure_type",
                    message=(
                        f"EntityRelationAdapter does not support {structure.structure_type!r}"
                    ),
                )
            )
        return diags


def register_standard_structural_models(registry: StructuralModelRegistry) -> None:
    """Register standard pluggable structural adapters without hardcoding them in SPU Core."""
    if registry.get("structural.dag") is None:
        registry.register(DirectedGraphAdapter())
    if registry.get("structural.entity_relation") is None:
        registry.register(EntityRelationAdapter())
