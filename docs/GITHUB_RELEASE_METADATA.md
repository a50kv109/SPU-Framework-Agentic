# GitHub Repository & Release Metadata

Prepared metadata for publishing **SPU Framework** as a public GitHub repository.

---

## 1. Repository Settings

| Setting | Recommended Value |
| :--- | :--- |
| **Repository Name** | `spu-framework` |
| **Official Project Title** | `SPU Framework` |
| **Short Description** | `A domain-independent Structural Processing Unit framework for organizing computational workflows, extensible domain primitives, and collaborative AI-agent research.` |
| **Visibility** | `Public` |
| **Default Branch** | `main` |
| **License** | `MIT` (`Copyright (c) 2026 Andrey Artsybashev`, subject to confirming author copyright ownership over `acp-core/` upstream) |
| **Website** | *(Leave blank until a hosted documentation/demo URL is designated)* |
| **Issues** | `Enabled` (templates included under `.github/ISSUE_TEMPLATE/`) |
| **Pull Requests** | `Enabled` |
| **Discussions** | `Enabled (Optional)` — recommended for architectural proposals and new domain domains (`Digital`, `Industrial`, `Educational`, `Research`, `Agentic`) |

---

## 2. Suggested GitHub Topics

`spu`, `agentic-ai`, `multi-agent-systems`, `ai-agents`, `workflow-orchestration`, `computational-framework`, `python`, `structural-modeling`

---

## 3. Recommended README Tagline

> A domain-independent Structural Processing Unit framework for organizing computational workflows, extensible domain primitives, and collaborative AI-agent research.

---

## 4. Suggested Initial Release (`v0.2.0`)

- **Release Tag:** `v0.2.0`
- **Release Title:** `SPU Framework v0.2.0 — Frozen Structural Baseline & Agentic SPU 0.3.0 Spec`
- **Target:** `main` (mark as regular release, not pre-release, for the frozen `0.2.0` foundation while clearly stating `0.3.0` is specification-only)

### Suggested Release Notes

```markdown
## SPU Framework v0.2.0

Initial public baseline release of **SPU Framework** (`spu-framework`), providing a domain-independent Structural Processing Unit environment layered over unmodified **ACP Core 2.0.0**, together with the complete architectural specification for **Agentic SPU 0.3.0**.

### Implemented & Frozen in v0.2.0
- **ACP Core 2.0.0 (`acp-core/`):** Preserved byte-for-byte unmodified (`20/20` baseline tests passing).
- **SPU Core 0.2.0 (`spu/spu-core/`):** Domain-neutral `StructureModel`, `ParameterRegistry`, `ConstraintSpec`, pluggable `StructuralModelRegistry`, `PrimitiveRegistry`, `DomainRegistry`, compatibility validator, `SpuExecutor` invoking `acp_core.safe_invoke()`, and `SpuExecutionResult`.
- **Pluggable Structural Models (`spu/spu-structural-dag/`):** `structural.dag` (`DirectedGraphAdapter`) and `structural.entity_relation` (`EntityRelationAdapter`).
- **Four Working Domain Primitives:**
  - `spu.cpm_schedule` (Industrial SPU — preserved CPM scheduling & `SPU-001` golden vector)
  - `simple.structure_summary` (Generic Structural — non-CPM topology inspection)
  - `digital.workflow_check` (Digital SPU — entry/exit and role handoff validation)
  - `custom.attribute_audit` (Custom Extension — attribute audit extension demo)
- **Express Bridge & React SPU Workbench (`server.ts`, `src/`):** Configurable web workbench for selecting structural models and primitives, editing structures/parameters/constraints, running validation/execution, and inspecting ACP `ComputationReport` envelopes.

### Architecturally Specified (Not Yet Implemented)
- **Agentic SPU 0.3.0 Specifications (`docs/AGENTIC_SPU_*.md`):** Design and contracts for multi-role collaborative research coordination (`ResearchProject`, `Executor`, `Role`, `Task`, `Artifact`, `Workflow`, `Message`, `ExecutorAdapter`) and the Geometric Research Team demo. Runtime engine (`M2`), simulated demo (`M3`), and Agentic Workbench UI (`M4`) are scheduled for subsequent milestones.

### Verification Summary
- ACP Core baseline: `20/20` tests passing
- SPU Framework 0.2.0 (`spu/tests`): `12/12` tests passing
- Legacy ACP-SPU 0.1.0 (`acp-spu/tests`): `15/15` tests passing
- TypeScript (`tsc --noEmit`) & Vite production build (`vite build`): passing
```
