# SPU Framework 0.2.0 — System Architecture

## 1. Three-Level Architectural Separation

SPU Framework 0.2.0 separates universal computation execution, domain-neutral structural task modeling, and domain-specific computational primitives into three isolated layers:

| Layer | Package / Location | Responsibility | Forbidden Dependencies |
| :--- | :--- | :--- | :--- |
| **Level 1: ACP Core 2.0.0** | `acp-core/` | Deterministic `ComputationBlock` protocol, `BlockSpec`, `ComputationReport`, `Status`, `DiagnosticItem`, `CheckOutcome`, and `safe_invoke()`. | No knowledge of SPU, graphs, workflows, schedules, or any domain. Preserved byte-for-byte unmodified. |
| **Level 2: SPU Core 0.2.0** | `spu/spu-core/` (`spu_core`) | Domain-neutral structural task representation (`StructureModel`), `ParameterRegistry`, `ConstraintSpec`, pluggable `StructuralModelRegistry`, `PrimitiveRegistry`, `DomainRegistry`, generic structural & compatibility validation, and `SpuExecutor` invoking `acp_core.safe_invoke()`. | Zero imports from `spu_cpm`, `spu_simple`, `spu_custom`, or `spu_dag`. Zero CPM/DAG scheduling math or hardcoded graph assumptions. |
| **Level 3A: Pluggable Structural Models** | `spu/spu-structural-dag/` (`spu_dag`) | Structural adapters implementing `StructuralModelAdapter`: `DirectedGraphAdapter` (`structural.dag`) and `EntityRelationAdapter` (`structural.entity_relation`). | No scheduling math or CPM logic; only structural representation validation and capability declaration. |
| **Level 3B: Domain Primitives** | `spu/spu-examples/*` | Domain-specific ACP `ComputationBlock` implementations + input adapters converting `StructureModel` into block inputs:<br>• `cpm-scheduling` (`spu.cpm_schedule`, Industrial SPU)<br>• `simple-structure` (`simple.structure_summary`, Generic; `digital.workflow_check`, Digital SPU)<br>• `custom-primitive` (`custom.attribute_audit`, Custom Extension) | Never modify `acp-core/` or `spu/spu-core/`; depend only on their public contracts. |

## 2. Dependency Direction

```
+-------------------------------------------------------------------+
|  Web Workbench (src/ App.tsx) + Express Bridge (server.ts)        |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|  Composition Root (spu/spu_workbench.py)                          |
|  Wires StructuralModelRegistry, PrimitiveRegistry, DomainRegistry |
+------------------+----------------------+-------------------------+
                   |                      |
                   v                      v
+-----------------------------+  +----------------------------------+
|  Level 3A: Structural Models|  |  Level 3B: Domain Primitives     |
|  spu_dag                    |  |  spu_cpm, spu_simple, spu_custom |
+------------------+----------+  +----------------+-----------------+
                   |                              |
                   +--------------+---------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|  Level 2: SPU Core 0.2.0 (spu/spu-core/src/spu_core)              |
|  StructureModel · Parameters · Constraints · Registries · Executor|
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|  Level 1: ACP Core 2.0.0 (acp-core/src/acp_core) — UNMODIFIED     |
|  BlockSpec · ComputationBlock · ComputationReport · safe_invoke() |
+-------------------------------------------------------------------+
```

## 3. Execution Lifecycle

1. **Task Assembly:** Caller constructs a `StructureModel`, optional `ParameterSpec` list, and optional `ConstraintSpec` list, selecting a `primitive_id` (and optionally a `structural_model_id`).
2. **Pre-Flight Validation (`SpuExecutor.validate_task`):**
   - Resolves the requested `StructuralModelAdapter` (or matches one by `structure_type`) and `PrimitiveRegistration`.
   - Runs `validate_generic_structure(...)` (non-empty elements, unique element/relationship/parameter/constraint IDs, relationship reference integrity unless adapter declares `external_references_checked_by_primitive`, constraint target checks).
   - Runs `validate_compatibility(...)` (model supports `structure_type`, primitive supports `structure_type`, model supplies primitive's `required_capabilities`, and `is_contract_compatible(primitive.block_spec.contract_version, acp_core.CONTRACT_VERSION)`).
   - Runs `adapter.validate_structure(...)`.
3. **Adaptation & Safe Execution (`SpuExecutor.execute`):**
   - If pre-flight validation fails, `SpuExecutor` emits an ACP-compliant `ComputationReport` (`Status.ERROR` for compatibility failures or `Status.INVALID_INPUT` for structural input failures) wrapped in `SpuExecutionResult` (`spu_validation_passed=False`) without invoking the primitive.
   - Otherwise, `primitive.input_adapter(structure, parameters, constraints)` translates the domain-neutral structure into the primitive's expected input mapping and executes `acp_core.safe_invoke(primitive.block, prepared_input, config, include_config_fingerprint=True)`.
   - Returns `SpuExecutionResult` pairing SPU execution metadata with the unmodified ACP `ComputationReport`.

## 4. Express–Python Bridge & React Workbench

- `server.ts` exposes `/api/spu/passport`, `/api/spu/structural-models`, `/api/spu/primitives`, `/api/spu/validate`, `/api/spu/execute`, `/api/spu/examples`, `/api/spu/run-tests`, plus legacy `POST /api/spu/evaluate`.
- Every endpoint executes real Python code (`spu/spu_workbench.py` or `acp_spu.cli`) via `child_process.spawn('python3', ...)` with explicit `PYTHONPATH`. No computation logic is duplicated in TypeScript.
- The React frontend (`src/`) acts as a general structural workbench: users can switch structural models (`structural.dag`, `structural.entity_relation`), switch primitives (`spu.cpm_schedule`, `simple.structure_summary`, `digital.workflow_check`, `custom.attribute_audit`), edit generic elements/relationships/parameters/constraints, validate compatibility, and inspect domain-specific or generic ACP execution outputs.
