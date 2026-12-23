# SPU Framework 0.2.0 — Migration & Refactoring Report

## 1. Executive Summary

The repository has been refactored from **ACP-SPU 0.1.0** (a single CPM scheduling block coupled to scheduling-specific UI/API structures) into **SPU Framework 0.2.0** based on **ACP Core 2.0.0**.

Key architectural invariants preserved and established:
1. **`acp-core/` (2.0.0) remained completely unmodified** (zero file edits; 20/20 baseline tests pass).
2. **`spu/spu-core/` (0.2.0) is domain-neutral**: zero imports from `spu_cpm`, zero scheduling math, and no hardcoded DAG assumption.
3. **Working CPM capability (`spu.cpm_schedule`) is preserved** as an Industrial SPU domain package (`spu/spu-examples/cpm-scheduling/`) using a dedicated `structure_to_cpm_input` adapter, maintaining SPU-001 golden-vector equivalence (11 days, `A -> B -> D -> E`, activity `C` TF = 1).
4. **Multiple non-CPM primitives prove universality**: Generic `simple.structure_summary` (Example A), Digital SPU `digital.workflow_check`, and developer extension `custom.attribute_audit` (Example B) execute through the same `SpuExecutor` pipeline.

## 2. Refactored Workspace Structure

```text
acp-core/                              # Level 1: Unmodified ACP Core 2.0.0
acp-spu/                               # Legacy 0.1.0 package retained for backward compatibility
spu/
  spu_workbench.py                     # Composition root CLI for Express bridge
  spu-core/                            # Level 2: Domain-neutral SPU Core 0.2.0
  spu-structural-dag/                  # Level 3A: DirectedGraphAdapter + EntityRelationAdapter
  spu-examples/
    cpm-scheduling/                    # Level 3B: Industrial SPU (spu.cpm_schedule + SPU-001)
    simple-structure/                  # Level 3B: Generic (simple.structure_summary) + Digital SPU
    custom-primitive/                  # Level 3B: Custom extension example (custom.attribute_audit)
  tests/                               # SPU 0.2.0 core, examples, and CPM migration test suites
server.ts                              # Express bridge exposing 0.2.0 + legacy /api/spu/evaluate
src/                                   # Configurable SPU Workbench UI (React + TypeScript)
docs/                                  # 0.2.0 Architecture, Contracts, Extension, Domain & Migration docs
```

## 3. Feature Implementation Status Matrix

| Capability / Component | Status | Evidence / Notes |
| :--- | :--- | :--- |
| Unmodified ACP Core 2.0.0 (`acp-core/`) | **implemented** | Identical to upstream 2.0.0; 20/20 unit tests pass. |
| Domain-neutral `StructureModel`, `ParameterRegistry`, `ConstraintSpec` | **implemented** | `spu/spu-core/src/spu_core/models/{structure,parameters,constraints}.py`. |
| `StructuralModelRegistry`, `PrimitiveRegistry`, `DomainRegistry` | **implemented** | `spu/spu-core/src/spu_core/registry/registries.py`. |
| Generic structural & compatibility validator (`validate_generic_structure`, `validate_compatibility`) | **implemented** | `spu/spu-core/src/spu_core/validation/validator.py`. |
| `SpuExecutor` calling `acp_core.safe_invoke()` + `SpuExecutionResult` | **implemented** | `spu/spu-core/src/spu_core/execution/executor.py` and `reporting/report_adapter.py`. |
| Pluggable `DirectedGraphAdapter` (`structural.dag`) & `EntityRelationAdapter` (`structural.entity_relation`) | **implemented** | `spu/spu-structural-dag/src/spu_dag/adapters.py`. |
| Preserved CPM domain primitive (`spu.cpm_schedule`) + SPU-001 golden vector | **implemented** | `spu/spu-examples/cpm-scheduling/` + `test_cpm_migration.py`. |
| Non-CPM Generic (`simple.structure_summary`), Digital SPU (`digital.workflow_check`), & Custom (`custom.attribute_audit`) primitives | **implemented** | `spu/spu-examples/simple-structure/` and `custom-primitive/`. |
| Express API `/api/spu/{passport,structural-models,primitives,validate,execute,examples,run-tests}` + `/api/spu/evaluate` | **implemented** | `server.ts` bridging to `spu/spu_workbench.py` and `acp_spu.cli`. |
| Configurable SPU Workbench UI (Workspace, Registry, Execution, Report, Passport) | **implemented** | `src/App.tsx` and `src/components/{StructureEditor,StructureGraph,RegistryView,ExecutionView,EngineeringReportView,PassportView}.tsx`. |
| Automated structural type conversion (`supports_conversion`) between distinct adapters | **partially implemented** | `supports_conversion` descriptor flag and adapter interface exist; concrete cross-model converters (e.g. `entity_relation -> dag`) are not yet registered. |
| Visual domain-specific renderers for non-CPM domains | **partially implemented** | `ExecutionView` renders rich timeline + matrix for `cpm_schedule` and structured scalar cards + JSON payload for other domains; dedicated visual widgets for `digital_workflow` are minimal. |
| Educational SPU & Research SPU runtime packages | **planned** | Domain architecture, contracts, and capability matrix specified in `docs/SPU_DOMAIN_*.md`; runtime Python packages not yet built. |
| Cross-domain multi-primitive pipeline orchestrator (`WorkflowChain`) | **not implemented** | Cross-domain interface contract is documented in `docs/SPU_CROSS_DOMAIN_INTERFACES.md`; automated multi-step chaining engine is deferred to 0.3.x. |
| Persistent workspace database / user accounts | **not implemented** | SPU Framework 0.2.0 is stateless per-request computation with local JSON import/export. |
