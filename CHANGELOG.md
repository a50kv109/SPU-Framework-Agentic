# Changelog

All notable changes to **SPU Framework** (`spu-framework`) are documented in this file.

## [Unreleased] — `SPU-Framework-Agentic` (M2 Baseline Aligned; Runtime Not Implemented)

### Added & Aligned (Documentation Only — No Runtime Changes)
- `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`: Active single source of truth for Level A (8 core entities, 9-state FSM, append-only `EventLog`, `ExecutorType × ExecutionMode`, 3 `VerificationKind` modes, `StateStore` & `ExecutorAdapter` protocols, contract-only `PlanChangeProposal`, `GEOM-RESEARCH-001` & Experiment A vs B).
- Reconciled `docs/AGENTIC_SPU_ARCHITECTURE.md`, `docs/AGENTIC_SPU_CONTRACT.md`, `docs/AGENTIC_SPU_EXECUTION_MODEL.md`, `docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md`, `README.md`, `PROJECT_STATUS.md`, and `ROADMAP.md` to eliminate legacy `ResearchProject`/`Workflow`/10-state/`0.3.0`/`M1–M4` drift.
- Preserved `docs/agentic/M1_RESEARCH_AND_ARCHITECTURE.md` and `docs/agentic/ADR_INDEX.md` as aligned M1 records.

*(Note: Runtime package `spu/spu-agentic/` (`M2`), engine (`M3`), `GEOM-RESEARCH-001` demo (`M4`), UI (`M5`), and legacy root doc updates (`M6`) are not yet implemented.)*

---

## [0.2.0] — SPU Framework Baseline (Frozen)

### Added
- Domain-neutral `spu-core` (`0.2.0`): `StructureModel`, `StructureElement`, `StructureRelationship`, `ParameterRegistry`, `ConstraintSpec`, `StructuralModelRegistry`, `PrimitiveRegistry`, `DomainRegistry`, generic & compatibility validators, `SpuExecutor` calling `acp_core.safe_invoke()`, and `SpuExecutionResult`.
- `spu-structural-dag` (`0.2.0`): Pluggable `DirectedGraphAdapter` (`structural.dag`) and `EntityRelationAdapter` (`structural.entity_relation`).
- Migrated `spu-examples/cpm-scheduling` (`spu.cpm_schedule`, Industrial SPU) with `structure_to_cpm_input` adapter and `SPU-001` regression suite.
- Non-CPM example primitives: `simple.structure_summary` (Generic), `digital.workflow_check` (Digital SPU), and `custom.attribute_audit` (Custom Extension).
- Composition root `spu/spu_workbench.py` and Express API endpoints (`/api/spu/passport`, `/api/spu/structural-models`, `/api/spu/primitives`, `/api/spu/validate`, `/api/spu/execute`, `/api/spu/examples`, `/api/spu/run-tests`).
- Configurable React + TypeScript SPU Workbench UI (`StructureEditor`, `StructureGraph`, `RegistryView`, `ExecutionView`, `EngineeringReportView`, `PassportView`).
- Freeze record (`docs/SPU_020_FREEZE_RECORD.md`), baseline manifest (`docs/SPU_020_BASELINE_MANIFEST.md`), verification report (`docs/SPU_020_VERIFICATION_REPORT.md`), and domain architecture specifications.

### Preserved
- `acp-core/` (`2.0.0`) remained byte-for-byte unmodified.
- Legacy `acp-spu/` (`0.1.0`) and `POST /api/spu/evaluate` preserved for backward compatibility.

---

## [0.1.0] — Initial ACP-SPU Prototype

### Added
- Initial `acp-spu` Python package implementing `spu.cpm_schedule` (Input Adapter, Network Validator, Cycle Detector, Kahn Topology Engine, CPM Forward/Backward Engine, ACP Report Generator) and `SPU-001` golden vector.
- Initial Express–Python bridge and React CPM Workbench.
