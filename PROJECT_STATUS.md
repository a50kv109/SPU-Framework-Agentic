# SPU Framework — Project Status

- **Repository Identity:** `spu-framework` (`SPU Framework`)
- **Frozen Software Baseline:** `0.2.0` (`SPU Core 0.2.0` on unmodified `ACP Core 2.0.0`)
- **Next Designed Extension:** `0.3.0` (`Agentic SPU` — Architecture Specified; Engine Not Implemented)

---

## Component Status Matrix

| Component / Milestone | Status | Details & Evidence |
| :--- | :--- | :--- |
| **ACP Core `2.0.0` baseline preservation** | `IMPLEMENTED` | Preserved byte-for-byte unmodified in `acp-core/`; `20/20` tests pass. |
| **SPU Core `0.2.0`** | `IMPLEMENTED` | Domain-neutral structural environment in `spu/spu-core/`; zero CPM imports; `4/4` core tests pass. |
| **Structural model adapters** | `IMPLEMENTED` | `structural.dag` (`DirectedGraphAdapter`) and `structural.entity_relation` (`EntityRelationAdapter`) in `spu/spu-structural-dag/`; `3/3` structural tests pass. |
| **Domain primitive & domain registries** | `IMPLEMENTED` | `StructuralModelRegistry`, `PrimitiveRegistry`, `DomainRegistry` with capability & contract checks. |
| **Industrial CPM example (`spu.cpm_schedule`)** | `IMPLEMENTED` | Migrated in `spu/spu-examples/cpm-scheduling/`; `SPU-001` (`A -> B -> D -> E`, duration `11.0`, `C` TF `1.0`) + `15/15` legacy tests pass. |
| **Generic structure example (`simple.structure_summary`)** | `IMPLEMENTED` | Evaluates arbitrary `entity_relation` / `generic_structure` tasks without CPM fields (`spu/spu-examples/simple-structure/`). |
| **Digital workflow validation example (`digital.workflow_check`)** | `IMPLEMENTED` | Validates `workflow_graph` entry/exit nodes and role counts independently of CPM. |
| **Custom primitive example (`custom.attribute_audit`)** | `IMPLEMENTED` | Demonstrates registering a new primitive without editing `acp-core/` or `spu/spu-core/`. |
| **Express API bridge** | `IMPLEMENTED` | `server.ts` routes (`/api/spu/{passport,structural-models,primitives,validate,execute,examples,run-tests}` + `/api/spu/evaluate`) backed by Python. |
| **React + TypeScript SPU Workbench** | `IMPLEMENTED` | Configurable Workbench UI (`src/`) with structural model selector, editor, parameter/constraint tabs, primitive registry, execution inspector, and ACP report viewer. |
| **SPU `0.2.0` tests & baseline documentation** | `IMPLEMENTED` | `docs/SPU_020_FREEZE_RECORD.md`, `docs/SPU_020_BASELINE_MANIFEST.md`, `docs/SPU_020_VERIFICATION_REPORT.md`, `tsc --noEmit`, `vite build`. |
| **Agentic SPU `0.3.0` architecture & contracts** | `ARCHITECTURE SPECIFIED` | `docs/AGENTIC_SPU_ARCHITECTURE.md`, `docs/AGENTIC_SPU_CONTRACT.md`, `docs/AGENTIC_SPU_EXECUTION_MODEL.md`, `docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md`. |
| **Agentic SPU execution engine (`M2`)** | `NOT IMPLEMENTED` | `spu/spu-agentic/` runtime coordinator, task state machine, and artifact/message registries are not yet built. |
| **Simulated Geometric Research Team execution (`M3`)** | `NOT IMPLEMENTED` | Designed in `docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md` (`SIMULATED` mode planned for M3); no runnable demo yet. |
| **Agentic Research Workspace (`M4`)** | `NOT IMPLEMENTED` | Planned UI workspace for multi-agent project monitoring and human approval controls. |
| **External Gemini / OpenAI / local AI agent adapters** | `PLANNED` | Adapter protocol (`ExecutorAdapter`) defined; no live external AI provider integration exists yet. |
| **Real multi-agent orchestration** | `NOT IMPLEMENTED` | Future phase beyond simulated `0.3.0` demonstration. |
