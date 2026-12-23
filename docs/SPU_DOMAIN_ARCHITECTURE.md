# SPU Domain Frameworks — Architectural Separation

## 1. Four-Layer Architectural Separation

SPU Framework 0.2.0 enforces a strict separation across four layers:

1. **ACP Core (`acp-core/`, v2.0.0) — Universal Computation Contract:** Defines `BlockSpec`, `ComputationBlock`, `ComputationReport`, `Status`, `DiagnosticItem`, `CheckOutcome`, and `safe_invoke()`. It has zero knowledge of SPU structures, graphs, or application domains and remains unchanged.
2. **SPU Core (`spu/spu-core/`, v0.2.0) — Domain-Neutral Structural Environment:** Provides `StructureModel`, `ParameterSpec`, `ConstraintSpec`, `StructuralModelRegistry`, `PrimitiveRegistry`, `DomainRegistry`, generic validation, compatibility negotiation, and `SpuExecutor`. It knows **how** to assemble structures, verify compatibility, and safely invoke ACP 2.0 blocks, without knowing **what** engineering, digital, educational, or scientific domain is being evaluated.
3. **Domain Packages (`spu/spu-structural-dag/`, `spu/spu-examples/*`) — Specialized Structural Models & Primitives:** Independent packages layered above `spu_core` and `acp_core`. Each package contributes:
   - A `DomainDescriptor` (`domain_id`, `domain_name`, `version`, `primary_structure_types`).
   - One or more domain-specific `ComputationBlock` implementations verified via `acp_core.safe_invoke()`.
   - Input adapters mapping `StructureModel` + parameters + constraints into the block's native contract.
   - Optional `StructuralModelAdapter` extensions when specialized structural representations or capabilities are needed beyond `structural.dag` or `structural.entity_relation`.
4. **Application UI & Bridge (`server.ts`, `src/`) — Configurable User Environment:** Express delegates every structural check and execution to the Python SPU composition root (`spu/spu_workbench.py`), while the React Workbench dynamically renders registered models, domains, primitives, editors, and ACP computation reports without hardcoding CPM as the application's identity.

## 2. Domain Taxonomy

1. **Industrial SPU (`industrial`, Implemented in 0.2.0)**
   - Focus: Manufacturing operations, work-breakdown networks, deterministic CPM scheduling, critical paths, float margins, and cycle prevention.
   - Package: `spu/spu-examples/cpm-scheduling/` (`spu.cpm_schedule`).
2. **Digital SPU (`digital`, Implemented Minimal Demo in 0.2.0)**
   - Focus: Software pipelines, multi-agent coordination workflows, tool handoffs, entry/exit completeness, and pipeline integrity.
   - Package: `spu/spu-examples/simple-structure/` (`digital.workflow_check`).
3. **Generic / Custom Extensions (`generic` & `custom`, Implemented in 0.2.0)**
   - Focus: Domain-neutral structural topology summaries (`simple.structure_summary`) and developer-defined attribute audits (`custom.attribute_audit`).
4. **Educational SPU (`educational`, Planned)**
   - Focus: Curriculum prerequisite graphs, competency dependency structures, mastery gates, and learning-path consistency checks.
5. **Research SPU (`research`, Planned)**
   - Focus: Experimental workflow DAGs, hypothesis/evidence graphs, parameter sensitivity sweeps, and reproducibility audits (integrating mathematical kernels such as MMG Next via ACP blocks).

## 3. Why Structural Constructor Comes First

Prioritizing the generic structural constructor (`StructureModel` + pluggable `StructuralModelAdapter` + `PrimitiveRegistry`) ensures every new domain inherits:
- Standardized JSON representation and import/export.
- Automatic structural pre-validation and compatibility checking.
- Uniform ACP Core 2.0 `ComputationReport` envelopes and Workbench inspection without rewriting core infrastructure.
