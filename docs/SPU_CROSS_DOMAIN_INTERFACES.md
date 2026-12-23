# SPU Cross-Domain Interfaces

## 1. Canonical Exchange Medium

Because every SPU Domain Framework consumes `StructureModel` (`StructureElement`, `StructureRelationship`), `ParameterSpec`, and `ConstraintSpec`, and produces an `SpuExecutionResult` containing an ACP `ComputationReport`, cross-domain integration does **not** require direct imports between domain packages.

Two decoupled cross-domain patterns are supported by SPU Core 0.2.0:

### Pattern A: Multi-Primitive Evaluation of a Shared `StructureModel`
A single `StructureModel` can be evaluated sequentially by primitives from independent domains whenever structural type & capabilities match:
- Example: A manufacturing or research pipeline modeled as `directed_graph` can first be audited for ownership metadata by `custom.attribute_audit` (`custom` domain), then checked for structural connectivity by `simple.structure_summary` (`generic` domain), and finally scheduled by `spu.cpm_schedule` (`industrial` domain).
- Each step produces an independent, deterministic `ComputationReport` with its own `config_fingerprint` and `Status`.

### Pattern B: Structural Adapter Conversion (`supports_conversion`)
When Domain B operates on a different `structure_type` than Domain A (for example, projecting an `entity_relation` model into a `dag` dependency model):
1. A structural converter adapter declares `supports_conversion=True` in `StructuralModelDescriptor`.
2. It maps source `StructureElement` / `StructureRelationship` records into a target `StructureModel` (with explicit provenance in `metadata`).
3. Downstream primitives execute on the converted `StructureModel` without ever importing the upstream domain package.

*Status in 0.2.0:* Pattern A works end-to-end today in both `SpuExecutor` and the SPU Workbench UI. Pattern B defines the adapter capability flag (`supports_conversion`), while concrete converter implementations and automated multi-step `WorkflowChain` orchestration are planned for future releases (see `docs/SPU_020_MIGRATION_REPORT.md`).
