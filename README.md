# SPU Framework (`spu-framework`)

> A domain-independent Structural Processing Unit framework for organizing computational workflows, extensible domain primitives, and collaborative AI-agent research.

[![License: MIT](https://img.shields.io/badge/License-MIT-slate.svg)](LICENSE)
[![SPU Core](https://img.shields.io/badge/SPU_Core-0.2.0_Frozen-blue.svg)](docs/SPU_020_FREEZE_RECORD.md)
[![ACP Core](https://img.shields.io/badge/ACP_Core-2.0.0_Unmodified-emerald.svg)](acp-core/README.md)
[![Agentic SPU](https://img.shields.io/badge/Agentic_SPU-M2_Baseline_Proposed-amber.svg)](docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md)

---

## 1. Introduction & Purpose

**SPU Framework** provides a reusable, domain-neutral structural environment for organizing computational tasks, pluggable domain primitives, and collaborative intellectual workflows executed by software tools, human operators, deterministic computational blocks, and (in the specified Agentic SPU `M2 Baseline` extension) AI agents.

Rather than binding the framework to a single problem class such as manufacturing scheduling or a specific AI vendor, SPU separates **how tasks are structured and coordinated** from **how individual primitives compute results** and **how deterministic contracts verify outputs**.

---

## 2. Architectural Principles

- **Contract–Structure–Domain Isolation:** `ACP Core` enforces deterministic computation contracts (`safe_invoke()`), `SPU Core` structures tasks and validates structural compatibility without domain math, and external `Domain Packages` implement specialized primitives.
- **No Hardcoded Structural Assumptions:** `SPU Core 0.2.0` treats `directed_graph`, `dag`, `entity_relation`, `workflow_graph`, and `generic_structure` uniformly via pluggable `StructuralModelAdapter` interfaces.
- **Deterministic Tooling Boundary:** Computational primitives invoked through `SpuExecutor` pass through `acp_core.safe_invoke()` and emit canonical `ComputationReport` envelopes with SHA-256 `config_fingerprint` values.
- **Honest Implementation Separation:** Features that are `IMPLEMENTED` in `0.2.0` are strictly separated from `SPEC ALIGNED` / `NOT IMPLEMENTED` capabilities in the Agentic SPU `M2 Baseline`.

---

## 3. ACP Core and SPU Relationship

| Component | Version | Role |
| :--- | :--- | :--- |
| **ACP Core** (`acp-core/`) | `2.0.0` (Unmodified) | Defines `BlockSpec`, `ComputationBlock`, `ComputationReport`, `CheckOutcome`, `DiagnosticItem`, `Status`, and `safe_invoke()`. Has zero knowledge of SPU, DAGs, workflows, or agents. |
| **SPU Core** (`spu/spu-core/`) | `0.2.0` (Frozen) | Structures tasks (`StructureModel`, `ParameterSpec`, `ConstraintSpec`), negotiates compatibility between structural adapters and primitives, and invokes ACP blocks through `SpuExecutor`. |
| **Domain Extensions** (`spu/spu-structural-dag/`, `spu/spu-examples/*`) | `0.2.0` | Supply specialized structural adapters and ACP-compliant domain primitives without modifying `acp-core/` or `spu/spu-core/`. |
| **Agentic SPU** (`docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`) | `M2 Baseline` (`PROPOSED` / `NOT APPROVED` / `NOT IMPLEMENTED`) | Specialized multi-agent work-organization layer (8 core entities, 9-state FSM, `EventLog`, `ExecutorType × ExecutionMode`, `Review`/`Revision`, `PlanChangeProposal` contract). Separate from frozen `ACP Core` and `SPU Core`. |

---

## 4. Four-Level Implemented Architecture (`0.2.0`)

```mermaid
flowchart TB
    L4["Layer 4: Application Layer<br/>React + TypeScript Workbench (src/) & Express Bridge (server.ts)<br/>[IMPLEMENTED]"]
    CR["Composition Root<br/>spu/spu_workbench.py<br/>[IMPLEMENTED]"]
    L3A["Layer 3A: Structural Model Adapters<br/>spu-structural-dag: structural.dag, structural.entity_relation<br/>[IMPLEMENTED]"]
    L3B["Layer 3B: Domain Primitive Packages<br/>cpm-scheduling (spu.cpm_schedule)<br/>simple-structure (simple.structure_summary, digital.workflow_check)<br/>custom-primitive (custom.attribute_audit)<br/>[IMPLEMENTED]"]
    L2["Layer 2: SPU Core 0.2.0 (spu/spu-core/)<br/>StructureModel, ParameterRegistry, ConstraintSpec,<br/>Registries, Compatibility Validator, SpuExecutor<br/>[IMPLEMENTED · FROZEN]"]
    L1["Layer 1: ACP Core 2.0.0 (acp-core/)<br/>BlockSpec, ComputationBlock, ComputationReport, Status, safe_invoke()<br/>[IMPLEMENTED · UNMODIFIED]"]

    L4 --> CR
    CR --> L3A
    CR --> L3B
    L3A --> L2
    L3B --> L2
    L2 --> L1
    L3B --> L1
```

---

## 5. Current Implementation Status

| Capability | Status | Location |
| :--- | :--- | :--- |
| ACP Core `2.0.0` baseline | `IMPLEMENTED` | `acp-core/` |
| SPU Core `0.2.0` structural environment | `IMPLEMENTED` | `spu/spu-core/` |
| Structural model adapters (`structural.dag`, `structural.entity_relation`) | `IMPLEMENTED` | `spu/spu-structural-dag/` |
| Industrial CPM scheduling (`spu.cpm_schedule`) + `SPU-001` golden vector | `IMPLEMENTED` | `spu/spu-examples/cpm-scheduling/` |
| Generic structure evaluation (`simple.structure_summary`) | `IMPLEMENTED` | `spu/spu-examples/simple-structure/` |
| Digital workflow validation (`digital.workflow_check`) | `IMPLEMENTED` | `spu/spu-examples/simple-structure/` |
| Custom extension example (`custom.attribute_audit`) | `IMPLEMENTED` | `spu/spu-examples/custom-primitive/` |
| Express API bridge & React SPU Workbench | `IMPLEMENTED` | `server.ts`, `src/` |
| Agentic SPU M2 Implementation Baseline (candidate source of truth) | `PROPOSED / SPEC ALIGNED` *(NOT APPROVED)* | `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` (aligned across `docs/AGENTIC_SPU_*.md`) |
| Agentic SPU core contracts & `PlanValidator` (`M2`) | `NOT IMPLEMENTED` *(NOT APPROVED)* | `spu/spu-agentic/` *(not yet created)* |
| Minimal Agentic engine, `StateStore`, 9-state FSM (`M3`) | `NOT IMPLEMENTED` | *Planned (`InMemoryStore` + `SqliteStateStore`)* |
| `GEOM-RESEARCH-001` demo & Experiment A vs B (`M4`) | `NOT IMPLEMENTED` | *Planned (`SIMULATED` AI + `REAL` ACP tools)* |
| Agentic Research Workspace UI (`M5`) | `NOT IMPLEMENTED` | *Planned `/api/agentic/*` + UI tab* |
| External real LLM adapter (`ServerLlmAdapter`) | `PLANNED` | *Optional server-side adapter outside mandatory M4 scope* |
| Full verification & legacy root docs update (`M6`) | `NOT IMPLEMENTED` | *`ARCHITECTURE.md`, `SPECIFICATION.md`, `index.html` stay at `0.1.0` until M6* |

See [`PROJECT_STATUS.md`](PROJECT_STATUS.md) for the complete reconciled checklist.

---

## 6. Repository Structure

```text
.
├── .github/
│   └── ISSUE_TEMPLATE/         # Bug report and feature request templates
├── acp-core/                   # Level 1: Unmodified ACP Core 2.0.0 + 20 baseline tests
├── acp-spu/                    # Legacy ACP-SPU 0.1.0 CPM package + 15 tests
├── docs/                       # Specifications, freeze record, baseline manifest, Agentic SPU M2 Baseline docs
├── spu/
│   ├── spu_workbench.py        # Composition root CLI invoked by Express
│   ├── spu-core/               # Level 2: Domain-neutral SPU Core 0.2.0
│   ├── spu-structural-dag/     # Level 3A: DirectedGraphAdapter & EntityRelationAdapter
│   ├── spu-examples/
│   │   ├── cpm-scheduling/     # Level 3B: Industrial CPM primitive (spu.cpm_schedule)
│   │   ├── simple-structure/   # Level 3B: simple.structure_summary & digital.workflow_check
│   │   └── custom-primitive/   # Level 3B: custom.attribute_audit extension demo
│   └── tests/                  # SPU Core, structural model, examples, and CPM migration tests (12 tests)
├── src/                        # React + TypeScript SPU Workbench UI
│   ├── components/             # StructureEditor, StructureGraph, RegistryView, ExecutionView, Report, Passport
│   └── types/spu.ts            # TypeScript contracts mirroring SPU 0.2.0 & ACP 2.0.0
├── server.ts                   # Express + Vite bridge spawning Python SPU CLI
├── package.json                # Node scripts & frontend dependencies
├── LICENSE                     # MIT License
├── README.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── CHANGELOG.md
├── ROADMAP.md
└── PROJECT_STATUS.md
```

---

## 7. Main Capabilities & Existing Examples (`0.2.0`)

### Core Capabilities
- **Domain-Neutral Task Constructor:** `StructureModel` (`elements`, `relationships`, `metadata`), typed `ParameterRegistry`, and `ConstraintSpec` rules.
- **Discovery & Compatibility Validation:** `StructuralModelRegistry`, `PrimitiveRegistry`, and `DomainRegistry` verify `structure_type`, adapter capabilities, and ACP contract compatibility before execution.
- **Safe ACP Invocation:** `SpuExecutor` converts structures via primitive-owned input adapters and invokes `acp_core.safe_invoke(..., include_config_fingerprint=True)`.
- **Configurable Workbench UI:** Switch structural models and primitives, edit elements/relationships/parameters/constraints, inspect graphs, run verification suites, and export canonical JSON reports.

### Included Domain Examples (`IMPLEMENTED`)
1. **Industrial CPM Scheduling (`spu.cpm_schedule`):** Validates precedence DAGs, detects cycles (`CYCLIC_DEPENDENCY`), computes ES/EF/LS/LF, Total/Free Float, and deterministic critical paths (`SPU-001` rotor manufacturing: critical path `A → B → D → E`, duration `11.0`, activity `C` float `1.0`).
2. **Generic Structural Processing (`simple.structure_summary`):** Summarizes arbitrary `entity_relation` or `generic_structure` topologies (element/relationship degree distribution and connectivity) without scheduling fields.
3. **Digital Workflow Validation (`digital.workflow_check`):** Validates `workflow_graph` handoff structures for entry nodes, exit nodes, and role counts independently of CPM.
4. **Custom Extension (`custom.attribute_audit`):** Audits whether structural elements define a required attribute (`required_attribute`), demonstrating how to extend SPU without editing `acp-core/` or `spu/spu-core/`.

---

## 8. Agentic SPU Architectural Direction (`M2 Baseline` — `PROPOSED` / `NOT APPROVED` / `NOT IMPLEMENTED`)

The specialized **SPU-Framework-Agentic** branch sits strictly above unmodified `ACP Core 2.0.0` and frozen `SPU Core 0.2.0`. The proposed candidate single source of truth for Agentic SPU architecture is [`docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md) (Level A: **8 core entities** — `Project`, `TaskPlan`, `Task`, `Assignment`, `Executor`, `Artifact`, `Review`, `Revision` — plus append-only **`EventLog`**, **9-state FSM**, orthogonal **`ExecutorType × ExecutionMode`**, three **`VerificationKind`** modes, **`StateStore`** protocol, invariants **`I1–I11`**, and contract-only **`PlanChangeProposal`**).

```mermaid
flowchart LR
    %% NOTE: Proposed M2 Baseline specification — NOT APPROVED, NOT YET IMPLEMENTED in runtime code
    OBJ["Project Objective<br/>(GEOM-RESEARCH-001: Square & Circle)<br/>[PROPOSED · NOT IMPLEMENTED]"]
    T1["T1_GEOM<br/>AI_AGENT / SIMULATED<br/>[SPEC]"]
    T2["T2_MATH<br/>AI_AGENT / SIMULATED<br/>[SPEC]"]
    T3["T3_ACP_CHECK<br/>ACP_PRIMITIVE / TOOL / REAL<br/>(SpuExecutor + formula checker)"]
    T4["T4_REVIEW<br/>LOGICAL_EXPERT (Review / Revision)<br/>[SPEC]"]
    T5["T5_SYNTH<br/>final_research_report.json<br/>[SPEC]"]
    HUM["HumanController<br/>HUMAN / REAL<br/>[SPEC]"]

    OBJ --> T1
    T1 --> T2
    T1 --> T3
    T2 --> T3
    T2 --> T4
    T3 --> T4
    T4 -- "NEEDS_REVISION (Revision)" --> T2
    T4 -- "APPROVE" --> T5
    HUM -. "approve / revise / reassign" .-> T4
    HUM -. "approve" .-> T5
```

Aligned specifications: [`docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md), [`docs/AGENTIC_SPU_ARCHITECTURE.md`](docs/AGENTIC_SPU_ARCHITECTURE.md), [`docs/AGENTIC_SPU_CONTRACT.md`](docs/AGENTIC_SPU_CONTRACT.md), [`docs/AGENTIC_SPU_EXECUTION_MODEL.md`](docs/AGENTIC_SPU_EXECUTION_MODEL.md), and [`docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md`](docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md). Historical M1 research notes and ADRs live in `docs/agentic/`. Legacy root docs (`ARCHITECTURE.md`, `SPECIFICATION.md`, `index.html`) describe `ACP-SPU 0.1.0` and are scheduled for update at **M6**.

---

## 9. Installation & Execution

### Requirements
- **Python:** `>= 3.10` (verified on Python `3.11.2`; standard library only for `acp-core` and `spu-core`)
- **Node.js:** `>= 20` (verified on Node `22.24.0`) + `npm`

### Setup & Run Workbench
```bash
# Install Node dependencies
npm install

# Start the Express–Python bridge and React SPU Workbench (http://localhost:3000)
npm run dev
```

*(Optional environment configuration template: `.env.example`. No external API keys are required to run SPU Framework `0.2.0`.)*

### Direct Python CLI Inspection (`spu/spu_workbench.py`)
```bash
PYTHONPATH=acp-core/src:spu/spu-core/src:spu/spu-structural-dag/src:spu/spu-examples/cpm-scheduling/src:spu/spu-examples/simple-structure/src:spu/spu-examples/custom-primitive/src \
  python3 -B spu/spu_workbench.py passport
```

---

## 10. Running Tests & Build Verification

```bash
# 1. ACP Core 2.0.0 baseline tests (20 tests)
PYTHONPATH=acp-core/src python3 -B -m unittest discover -s acp-core/tests -v

# 2. SPU Framework 0.2.0 tests (12 tests: core, structural models, examples, CPM migration)
PYTHONPATH=acp-core/src:spu/spu-core/src:spu/spu-structural-dag/src:spu/spu-examples/cpm-scheduling/src:spu/spu-examples/simple-structure/src:spu/spu-examples/custom-primitive/src \
  python3 -B -m unittest discover -s spu/tests -v

# 3. Legacy ACP-SPU 0.1.0 compatibility tests (15 tests)
PYTHONPATH=acp-core/src:acp-spu/src python3 -B -m unittest discover -s acp-spu/tests -v

# 4. TypeScript check and Vite frontend production build
npm run lint
npm run build
```

---

## 11. Example: Registering a Custom Primitive (`0.2.0`)

SPU `0.2.0` allows registering new domain primitives without modifying `acp-core/` or `spu/spu-core/` (excerpt from [`spu/spu-examples/custom-primitive/src/spu_custom/block.py`](spu/spu-examples/custom-primitive/src/spu_custom/block.py)):

```python
from spu_core import (
    DomainDescriptor,
    DomainRegistry,
    PrimitiveDescriptor,
    PrimitiveRegistration,
    PrimitiveRegistry,
)

def register_custom_primitive(
    primitive_registry: PrimitiveRegistry,
    domain_registry: DomainRegistry | None = None,
) -> PrimitiveRegistration:
    if domain_registry is not None and domain_registry.get("custom") is None:
        domain_registry.register(
            DomainDescriptor(
                domain_id="custom",
                domain_name="Custom Extension",
                version="0.2.0",
                description="Developer extension example checking element attributes.",
                primary_structure_types=("entity_relation", "generic_structure"),
            )
        )

    block = CustomAttributeAuditBlock()
    reg = PrimitiveRegistration(
        descriptor=PrimitiveDescriptor(
            primitive_id=block.spec.id,
            primitive_version=block.spec.block_version,
            domain_id="custom",
            description="Audits elements for a required attribute.",
            supported_structure_types=("entity_relation", "generic_structure", "workflow_graph", "directed_graph", "dag"),
            required_capabilities=(),
            acp_contract_version=block.spec.contract_version,
            uses_acp_safe_invoke=True,
            visualization_kind="generic_summary",
        ),
        block=block,
        input_adapter=_adapt_custom_input,
    )
    primitive_registry.register(reg)
    return reg
```

See [`docs/SPU_EXTENSION_GUIDE.md`](docs/SPU_EXTENSION_GUIDE.md) for the complete tutorial.

---

## 12. Roadmap (`M0–M6`)

- **Base Platform — SPU Foundation `0.2.0`:** Completed and frozen (`IMPLEMENTED`).
- **M0 — Architecture Discovery:** Accepted (`DONE`).
- **M1 — Research & Critical Review:** Completed; consolidated into proposed M2 Baseline candidate (`DONE`, NOT APPROVED as M2 gate yet).
- **M2 — Core Contracts (`spu/spu-agentic/`):** Specification aligned (`PROPOSED / SPEC ALIGNED`, `NOT APPROVED`); runtime code `NOT IMPLEMENTED`.
- **M3 — Minimal Agentic Engine:** `NOT IMPLEMENTED`.
- **M4 — `GEOM-RESEARCH-001` Demo & Experiment A vs B:** `NOT IMPLEMENTED`.
- **M5 — Agentic Workbench UI:** `NOT IMPLEMENTED`.
- **M6 — Full Verification & Root Docs Sync:** `NOT IMPLEMENTED`.

See [`ROADMAP.md`](ROADMAP.md) and [`PROJECT_STATUS.md`](PROJECT_STATUS.md) for full details.

---

## 13. License & Contributing

- **License:** Distributed under the [MIT License](LICENSE) (`Copyright (c) 2026 Andrey Artsybashev`). Note: `acp-core/` is preserved byte-for-byte unmodified from `a50kv109/acp-core` (which carries no separate upstream `LICENSE` file in its directory); third-party npm packages installed in `node_modules/` remain under their respective permissive open-source licenses (MIT, ISC, BSD-2-Clause, Apache-2.0).
- **Contributing:** See [`CONTRIBUTING.md`](CONTRIBUTING.md), [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md), and [`SECURITY.md`](SECURITY.md).
