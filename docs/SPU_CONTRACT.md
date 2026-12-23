# SPU Core 0.2.0 — Formal Contracts & Data Schemas

## 1. Domain-Neutral Structure Contracts (`spu_core.models.structure`)

### `StructureElement`
Represents any discrete unit inside a task structure without assuming scheduling or graph semantics.
- `id: str` — Non-empty unique identifier within the structure.
- `kind: str = "element"` — Arbitrary semantic tag (e.g., `"activity"`, `"sensor"`, `"agent"`, `"module"`).
- `label: str = ""` — Human-readable title.
- `attributes: Mapping[str, Any]` — Frozen JSON-validated attribute dictionary (`acp_core.validate_json_value`).

### `StructureRelationship`
Represents a typed directed or associative relation between two element identifiers.
- `id: str` — Non-empty unique relationship identifier.
- `kind: str` — Relationship type (e.g., `"precedes"`, `"measures"`, `"handoff"`, `"depends_on"`).
- `source_id: str` — Identifier of origin element.
- `target_id: str` — Identifier of destination element.
- `attributes: Mapping[str, Any]` — Frozen JSON-validated attribute dictionary.

### `StructureModel`
Canonical task container passed across SPU Core boundaries:
- `structure_id: str` — Task/project/model identifier.
- `structure_type: str` — Structural classification string (e.g., `"directed_graph"`, `"dag"`, `"entity_relation"`, `"generic_structure"`, `"workflow_graph"`).
- `schema_version: str = "0.2.0"`
- `elements: tuple[StructureElement, ...]`
- `relationships: tuple[StructureRelationship, ...]`
- `metadata: Mapping[str, Any]`

## 2. Parameter & Constraint Contracts

### `ParameterSpec` (`spu_core.models.parameters`)
- `name: str` — Unique parameter key.
- `value: Any` — JSON-validated scalar, object, or array.
- `data_type: str = "string"` — Declared type tag (`"string"`, `"number"`, `"integer"`, `"boolean"`, `"object"`, `"array"`).
- `unit: str | None = None`
- `metadata: Mapping[str, Any]`

### `ConstraintSpec` (`spu_core.models.constraints`)
- `constraint_id: str` — Unique constraint identifier.
- `kind: str` — Constraint rule type (e.g., `"precedence_fs"`, `"connectivity"`).
- `target_ids: tuple[str, ...]` — Element IDs governed by the constraint.
- `expression: Mapping[str, Any]` — JSON-validated rule parameters.
- `severity: str = "ERROR"` — One of `"INFO"`, `"WARNING"`, `"ERROR"`.

`validate_constraint_spec(constraint, known_element_ids)` verifies valid severity and emits `UNKNOWN_CONSTRAINT_TARGET` (`INPUT` / `ERROR`) if any `target_id` is absent from the structure.

## 3. Structural Model & Primitive Contracts (`spu_core.contracts.descriptors`)

### `StructuralModelDescriptor` & `StructuralModelAdapter`
- `model_id: str` (e.g., `"structural.dag"`, `"structural.entity_relation"`)
- `model_version: str`
- `description: str`
- `supported_structure_types: tuple[str, ...]`
- `capabilities: tuple[str, ...]` — E.g. `"directed_edges"`, `"topological_layering"`, `"external_references_checked_by_primitive"`, `"non_dag_relations"`.
- `supports_validation: bool`
- `supports_conversion: bool`
- `validate_structure(structure, parameters, constraints) -> list[DiagnosticItem]`

### `PrimitiveDescriptor` & `PrimitiveRegistration`
- `primitive_id: str` — Matches `block.spec.id` in ACP Core.
- `primitive_version: str` — Matches `block.spec.block_version`.
- `domain_id: str` — Owning domain framework identifier (e.g., `"industrial"`, `"digital"`, `"generic"`, `"custom"`).
- `supported_structure_types: tuple[str, ...]`
- `required_capabilities: tuple[str, ...]`
- `acp_contract_version: str` — Must pass `acp_core.is_contract_compatible(..., CONTRACT_VERSION)`.
- `uses_acp_safe_invoke: bool = True`
- `visualization_kind: str` — UI renderer hint (e.g., `"cpm_schedule"`, `"digital_workflow"`, `"generic_summary"`).
- `block: acp_core.ComputationBlock`
- `input_adapter: Callable[[StructureModel, Sequence[ParameterSpec], Sequence[ConstraintSpec]], Any]`

## 4. Execution Result Envelope (`spu_core.reporting.report_adapter`)

`SpuExecutionResult.to_dict()` serializes as:
```json
{
  "spu": {
    "domain_id": "industrial",
    "primitive_id": "spu.cpm_schedule",
    "primitive_version": "0.1.0",
    "spu_diagnostics": [],
    "spu_validation_passed": true,
    "structural_model_id": "structural.dag",
    "structure_id": "SPU-001",
    "structure_type": "directed_graph",
    "visualization_kind": "cpm_schedule"
  },
  "report": {
    "block_id": "spu.cpm_schedule",
    "block_version": "0.1.0",
    "contract_version": "2.0.0",
    "core_version": "2.0.0",
    "execution_outcome": "COMPLETED",
    "input_validity": "VALID",
    "domain_evaluation": "VALID",
    "status": "VALID",
    "confidence": null,
    "config_fingerprint": "...",
    "checks": [],
    "diagnostics": [],
    "payload": {}
  }
}
```
SPU Core never strips, overrides, or re-derives `report.status`, `report.checks`, `report.diagnostics`, or `report.payload` produced by ACP `safe_invoke()`.
