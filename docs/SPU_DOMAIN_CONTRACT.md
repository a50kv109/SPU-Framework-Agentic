# SPU Domain Onboarding Contract

Any vertical Domain Framework integrating with SPU Core 0.2.0 must satisfy the following contract:

## 1. Domain Identity (`DomainDescriptor`)
Each domain registers an immutable `DomainDescriptor` in `DomainRegistry`:
- `domain_id`: lowercase ASCII identifier (`"industrial"`, `"digital"`, `"generic"`, `"custom"`, `"educational"`, `"research"`).
- `domain_name`: Human-readable name.
- `version`: Semantic version string.
- `description`: Scope of computational problems addressed.
- `primary_structure_types`: Tuple of canonical `structure_type` values used by the domain.

## 2. Primitive Compliance
Every computational primitive exposed by a Domain Framework must:
1. Implement `acp_core.ComputationBlock` with a valid `BlockSpec` (`validate_spec` compliant; `BlockSpec.id` prefixed by `BlockSpec.domain`, `deterministic=True`, `stateless=True`).
2. Never be called directly by bypassing `SpuExecutor` / `acp_core.safe_invoke()`.
3. Declare accurate `PrimitiveDescriptor` metadata:
   - `supported_structure_types`
   - `required_capabilities` (must match capabilities offered by compatible `StructuralModelAdapter` implementations)
   - `acp_contract_version` compatible with `acp_core.CONTRACT_VERSION`
   - `visualization_kind` (`"cpm_schedule"`, `"digital_workflow"`, `"generic_summary"`, or custom UI renderer key)

## 3. Input Adapter Contract
- Must be a pure, side-effect-free callable `(StructureModel, Sequence[ParameterSpec], Sequence[ConstraintSpec]) -> Any`.
- Must not mutate the input `StructureModel`, `ParameterSpec`, or `ConstraintSpec` objects.
- Should map domain-specific attributes (such as `duration` or `required_attribute`) gracefully and let the ACP block emit deterministic `INVALID_INPUT` / `VIOLATION` diagnostics when domain fields are malformed or missing.

## 4. Isolation Requirement
- Domain packages may depend on `acp_core` and `spu_core`.
- Domain packages must never depend on sibling domain packages (e.g., `digital` must not import `spu_cpm`) unless explicitly mediated through a cross-domain adapter (see `SPU_CROSS_DOMAIN_INTERFACES.md`).
