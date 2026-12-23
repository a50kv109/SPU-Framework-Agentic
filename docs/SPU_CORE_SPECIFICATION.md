# SPU Core 0.2.0 — Technical Specification

## 1. Identity and Scope

**SPU Core (`spu_core` v0.2.0)** is a domain-neutral structural task constructor and primitive execution coordinator built on **ACP Core 2.0.0**.

Its sole mandate is to:
1. Represent an engineering or operational problem as a domain-neutral `StructureModel` enriched with `ParameterSpec` values and `ConstraintSpec` rules.
2. Validate generic structural integrity (IDs, references, parameter uniqueness, constraint targets).
3. Negotiate compatibility between a `StructuralModelAdapter` and a registered `PrimitiveRegistration`.
4. Adapt the task into a primitive's input schema and execute it through `acp_core.safe_invoke()`.
5. Return an `SpuExecutionResult` pairing SPU execution context with the untouched ACP `ComputationReport`.

## 2. Explicit Non-Goals (Architectural Guardrails)

SPU Core **must never**:
- Import any domain package (`spu_cpm`, `spu_simple`, `spu_custom`, or future Industrial/Digital/Educational/Research packages).
- Contain domain math (no CPM forward/backward passes, no float calculations, no geometry solvers, no pedagogical rubrics).
- Hardcode `"directed_graph"` or `"dag"` as the only valid structural model.
- Duplicate or reimplement ACP Core validation (`validate_spec`, `validate_report`, `safe_invoke`, `Status` derivation).

## 3. Core Subsystems

### 3.1 Structural Constructor (`spu_core.models`)
- `StructureModel`, `StructureElement`, `StructureRelationship`: Immutable (`frozen=True, slots=True`) containers with `acp_core.validate_json_value` enforcement on every attribute map.
- `ParameterRegistry`: Lookup and validation store for `ParameterSpec` entries.
- `ConstraintSpec` & `validate_constraint_spec`: Generic rule attachment supporting `INFO`, `WARNING`, and `ERROR` severities.

### 3.2 Registries (`spu_core.registry`)
- `StructuralModelRegistry`: Registers `StructuralModelAdapter` instances by `model_id` and resolves adapters matching a `structure_type`.
- `PrimitiveRegistry`: Registers `PrimitiveRegistration` instances by `primitive_id` and supports filtering by `domain_id` or `structure_type`.
- `DomainRegistry`: Registers `DomainDescriptor` metadata for inspection and discovery.

### 3.3 Validation & Compatibility (`spu_core.validation`)
- `validate_generic_structure(...)`: Enforces non-empty element set, unique element/relationship/parameter/constraint IDs, optional dangling relationship detection (`allow_dangling_relationships` controlled by adapter capability `external_references_checked_by_primitive`), and constraint target existence.
- `validate_compatibility(...)`: Enforces adapter availability, adapter support for `structure.structure_type`, primitive support for `structure.structure_type`, capability satisfaction (`required_capabilities <= adapter.capabilities`), and ACP contract compatibility (`acp_core.is_contract_compatible`).

### 3.4 Execution Coordinator (`spu_core.execution`)
- `SpuExecutor.validate_task(...)`: Non-destructive pre-flight structural + compatibility validation.
- `SpuExecutor.execute(...)`: Runs `validate_task`, maps failures cleanly into ACP `Status.ERROR` (`COMPATIBILITY`) or `Status.INVALID_INPUT` (`INPUT`), or runs `primitive.input_adapter(...)` followed by `acp_core.safe_invoke(..., include_config_fingerprint=True)`.
