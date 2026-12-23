# SPU Framework 0.2.0 — Extension Guide

This guide explains how to implement and register a new computational primitive or structural model adapter **without modifying `acp-core/` or `spu/spu-core/`**.

## 1. Implement an ACP `ComputationBlock`

Create a standalone Python package (for example `spu/spu-examples/custom-primitive/src/spu_custom/block.py`).
Your block must satisfy the ACP Core 2.0 `ComputationBlock` protocol:

1. Expose `.spec` returning an `acp_core.BlockSpec` whose `id` prefix matches `domain` (e.g., `id="custom.attribute_audit"`, `domain="custom"`).
2. Implement `.compute(self, input_data, config) -> ComputationReport`:
   - Enforce deterministic execution (`deterministic=True`, `stateless=True`).
   - Return `Status.INVALID_INPUT` (`payload=None`, non-empty `diagnostics`) when `input_data` fails validation.
   - Return `Status.VALID`, `Status.DEGRADED`, or `Status.VIOLATION` via `acp_core.derive_status(...)` with explicit `CheckOutcome` records and `UPPER_SNAKE_CASE` diagnostic codes.

Reference implementation: `spu/spu-examples/custom-primitive/src/spu_custom/block.py` (`CustomAttributeAuditBlock`).

## 2. Write an Input Adapter Function

Write a pure function mapping SPU Core's domain-neutral structures into your block's input payload:

```python
from collections.abc import Sequence
from spu_core import ConstraintSpec, ParameterSpec, StructureModel

def adapt_custom_input(
    structure: StructureModel,
    parameters: Sequence[ParameterSpec],
    constraints: Sequence[ConstraintSpec],
) -> dict[str, object]:
    param_map = {p.name: p.value for p in parameters}
    return {
        "elements": [el.to_dict() for el in structure.elements],
        "required_attribute": str(param_map.get("required_attribute", "owner")),
    }
```

SPU Core never calls your domain logic directly; `SpuExecutor` runs `input_adapter(...)` only after `validate_generic_structure` and `validate_compatibility` pass, and then calls `acp_core.safe_invoke(...)`.

## 3. Register the Primitive and Domain

Register your `DomainDescriptor` and `PrimitiveRegistration` at your composition root:

```python
from spu_core import (
    DomainDescriptor,
    DomainRegistry,
    PrimitiveDescriptor,
    PrimitiveRegistration,
    PrimitiveRegistry,
)

def register_custom_primitive(
    primitive_registry: PrimitiveRegistry,
    domain_registry: DomainRegistry | None = None,
) -> PrimitiveRegistration:
    if domain_registry is not None and domain_registry.get("custom") is None:
        domain_registry.register(
            DomainDescriptor(
                domain_id="custom",
                domain_name="Custom Extension",
                version="0.2.0",
                description="Developer extension example on SPU Core.",
                primary_structure_types=("entity_relation", "generic_structure"),
            )
        )

    block = CustomAttributeAuditBlock()
    registration = PrimitiveRegistration(
        descriptor=PrimitiveDescriptor(
            primitive_id=block.spec.id,
            primitive_version=block.spec.block_version,
            domain_id="custom",
            description="Checks that every element defines a required attribute.",
            supported_structure_types=("entity_relation", "generic_structure", "workflow_graph", "directed_graph", "dag"),
            required_capabilities=(),
            acp_contract_version=block.spec.contract_version,
            uses_acp_safe_invoke=True,
            visualization_kind="generic_summary",
        ),
        block=block,
        input_adapter=adapt_custom_input,
    )
    primitive_registry.register(registration)
    return registration
```

## 4. Add a New Structural Model Adapter (Optional)

If a domain introduces a new structural representation (e.g., geometric mesh or hierarchical tree), implement `spu_core.StructuralModelAdapter`:
1. Declare a `StructuralModelDescriptor` with `model_id`, `supported_structure_types`, and `capabilities`.
2. Implement `validate_structure(structure, parameters, constraints) -> list[DiagnosticItem]`.
3. Register it in `StructuralModelRegistry`.

Neither `acp-core/` nor `spu/spu-core/` requires any edits.

## 5. Wire into the Workbench Composition Root

In `spu/spu_workbench.py`, import and invoke your registration helper inside `build_workbench_registries()`, and add the package `src` path to `SPU_PYTHONPATH` in `server.ts`. The Workbench UI automatically discovers newly registered models, domains, and primitives from `GET /api/spu/passport`.
