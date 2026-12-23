"""Adapter and registration connecting spu.cpm_schedule to domain-neutral SPU Core 0.2.0."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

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

from .block import SpuCpmScheduleBlock

INDUSTRIAL_DOMAIN_DESCRIPTOR = DomainDescriptor(
    domain_id="industrial",
    domain_name="Industrial SPU",
    version="0.2.0",
    description=(
        "Industrial operations, manufacturing sequences, and scheduling primitives "
        "built on SPU Core 0.2.0."
    ),
    primary_structure_types=("directed_graph", "dag"),
)


def structure_to_cpm_input(
    structure: StructureModel,
    parameters: Sequence[ParameterSpec],
    constraints: Sequence[ConstraintSpec],
) -> dict[str, Any]:
    """Convert domain-neutral StructureModel + parameters into spu.cpm_schedule JSON input."""
    del constraints
    param_map = {p.name: p.value for p in parameters}
    unit = str(param_map.get("unit", structure.metadata.get("unit", "day")))

    # Build predecessor lists from directed relationships (source -> target means target depends on source)
    preds_by_target: dict[str, list[str]] = {el.id: [] for el in structure.elements}
    for rel in structure.relationships:
        if rel.target_id in preds_by_target:
            preds_by_target[rel.target_id].append(rel.source_id)

    activities: list[dict[str, Any]] = []
    for el in structure.elements:
        attrs = dict(el.attributes)
        # Allow element-level external/missing predecessor annotations or edge-based predecessors
        explicit_preds = attrs.get("predecessors")
        if isinstance(explicit_preds, list):
            preds = list(explicit_preds)
            for p in preds_by_target.get(el.id, []):
                if p not in preds:
                    preds.append(p)
        else:
            preds = preds_by_target.get(el.id, [])

        raw_dur = attrs.get("duration", 0)
        activities.append(
            {
                "id": el.id,
                "name": el.label or str(attrs.get("name", el.id)),
                "duration": raw_dur,
                "predecessors": preds,
            }
        )

    return {
        "project_id": structure.structure_id,
        "unit": unit,
        "activities": activities,
    }


def register_cpm_primitive(
    primitive_registry: PrimitiveRegistry,
    domain_registry: DomainRegistry | None = None,
) -> PrimitiveRegistration:
    """Register spu.cpm_schedule with SPU Core without modifying SPU Core or ACP Core."""
    if domain_registry is not None and domain_registry.get("industrial") is None:
        domain_registry.register(INDUSTRIAL_DOMAIN_DESCRIPTOR)

    block = SpuCpmScheduleBlock()
    reg = PrimitiveRegistration(
        descriptor=PrimitiveDescriptor(
            primitive_id=block.spec.id,
            primitive_version=block.spec.block_version,
            domain_id="industrial",
            description=(
                "Critical Path Method (CPM) evaluator computing ES/EF/LS/LF, Total/Free Float, "
                "cycle checks, and deterministic critical paths over Finish-to-Start DAGs."
            ),
            supported_structure_types=("directed_graph", "dag"),
            required_capabilities=("directed_edges",),
            acp_contract_version=block.spec.contract_version,
            uses_acp_safe_invoke=True,
            visualization_kind="cpm_schedule",
        ),
        block=block,
        input_adapter=structure_to_cpm_input,
    )
    if primitive_registry.get(reg.descriptor.primitive_id) is None:
        primitive_registry.register(reg)
    return reg
