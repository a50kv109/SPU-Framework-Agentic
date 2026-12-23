# Roadmap

## Phase 1 — SPU Foundation 0.2.0
**Status:** `IMPLEMENTED` · Completed and frozen.

- Unmodified `ACP Core 2.0.0` baseline preserved (`acp-core/`).
- Domain-neutral `SPU Core 0.2.0` (`spu/spu-core/`) with structural models, parameter/constraint specs, registries, compatibility validator, and `SpuExecutor` invoking `acp_core.safe_invoke()`.
- Pluggable structural model adapters (`structural.dag`, `structural.entity_relation`).
- Four registered domain examples: Industrial CPM (`spu.cpm_schedule`), Generic (`simple.structure_summary`), Digital workflow (`digital.workflow_check`), and Custom extension (`custom.attribute_audit`).
- Express–Python bridge (`server.ts`) and React + TypeScript SPU Workbench (`src/`).

---

## Phase 2 — Agentic SPU 0.3.0 Architecture
**Status:** `ARCHITECTURE SPECIFIED` · Completed and documented.

- Layered architecture separating ACP Core, SPU Core, Agentic SPU Domain, Agent Adapters, and Application UI (`docs/AGENTIC_SPU_ARCHITECTURE.md`).
- Formal entity & adapter contracts (`docs/AGENTIC_SPU_CONTRACT.md`).
- 10-state task lifecycle, independent verification, bounded revision loops, and human approval model (`docs/AGENTIC_SPU_EXECUTION_MODEL.md`).
- Geometric Research Team specification (`docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md`).

---

## Phase 3 — Minimal Agentic Engine
**Status:** `NOT IMPLEMENTED`

- Python `spu-agentic` domain package (`ExecutorRegistry`, `RoleRegistry`, `TaskManager`, `WorkflowCoordinator`, `ArtifactRegistry`, `MessageBus`, `VerificationManager`, `HumanController`).
- Deterministic task-state transitions, artifact versioning/provenance, and controlled tool boundaries.

---

## Phase 4 — Geometric Research Team Demonstration
**Status:** `NOT IMPLEMENTED`

- Simulated multi-role and single-agent-multi-role execution of `GEOM-RESEARCH-001` (`GEOMETRIC_MODEL_BUILDER`, `MATHEMATICIAN`, `RESEARCHER`, `VERIFIER`, `SYNTHESIZER`).
- Deterministic verification of revision loops, capability mismatches, timeouts, and synthesis reports.

---

## Phase 5 — Agentic Research Workbench
**Status:** `NOT IMPLEMENTED`

- Agentic Research Workspace integrated into the React SPU Workbench alongside Industrial CPM and existing SPU 0.2.0 domains.
- Interactive workflow monitor, artifact provenance browser, communication log, and human approval controls.

---

## Future Directions (`PLANNED`)

- **Digital SPU:** Expanded workflow graph analysis and tool-orchestration verification primitives.
- **Industrial SPU:** Additional deterministic operational and scheduling primitives alongside `spu.cpm_schedule`.
- **Educational SPU:** Prerequisite dependency modeling, curriculum verification, and competency structure checks.
- **Research SPU:** Reproducible experimental workflow graphs and deterministic mathematical kernel integration.
- **Cross-Domain Coordination:** Automated structural model conversion (`supports_conversion`) and multi-step `WorkflowChain` composition.
