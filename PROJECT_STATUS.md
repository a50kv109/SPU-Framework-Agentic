# SPU-Framework-Agentic — Project Status

- **Repository Identity:** `SPU-Framework-Agentic` (built on frozen `SPU Framework 0.2.0` + unmodified `ACP Core 2.0.0`)
- **Frozen Software Baseline:** `0.2.0` (`IMPLEMENTED`)
- **Candidate Single Source of Truth (Agentic SPU):** [`docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md) (`PROPOSED / FOR INDEPENDENT REVIEW` — **not approved**; runtime `NOT IMPLEMENTED`)
- **Unified Roadmap:** `M0–M6`

---

## 1. Document Authority Hierarchy

| Document / Folder | Role | Status |
| :--- | :--- | :--- |
| `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` | **Proposed single source of truth** for Agentic SPU architecture, `I1–I11` & M2 contracts | `PROPOSED / FOR INDEPENDENT REVIEW` *(NOT APPROVED)* |
| `docs/AGENTIC_SPU_{ARCHITECTURE,CONTRACT,EXECUTION_MODEL,GEOMETRIC_RESEARCH_DEMO}.md` | Concise domain specs aligned with M2 Baseline candidate | `PROPOSED / SPEC ALIGNED` *(NOT APPROVED)* |
| `docs/05_VERIFICATION/AGENTIC_SPU_DOCUMENTATION_RECONCILIATION_REPORT.md` | Audit & reconciliation report for independent review | `FOR INDEPENDENT REVIEW` |
| `docs/agentic/M1_RESEARCH_AND_ARCHITECTURE.md`, `docs/agentic/ADR_INDEX.md` | M1 research background and ADR log (`ADR-001…ADR-008`, proposed for M2 Baseline) | `HISTORICAL / PROPOSED` |
| `docs/SPU_020_*.md` | Frozen baseline manifest, freeze record, and verification report for SPU `0.2.0` | `FROZEN BASELINE` |
| `ARCHITECTURE.md`, `SPECIFICATION.md`, `index.html` | Legacy `ACP-SPU 0.1.0` docs/title *(intentionally untouched until M6)* | `LEGACY 0.1.0` |

---

## 2. Component & Milestone Status Matrix

| Component / Milestone | Status | Details & Evidence |
| :--- | :--- | :--- |
| **ACP Core `2.0.0` baseline** | `IMPLEMENTED` | Unmodified in `acp-core/`; `20/20` tests verified at M0. |
| **SPU Core `0.2.0`** | `IMPLEMENTED` | Domain-neutral structural environment in `spu/spu-core/`; zero domain/agent imports; `4/4` core tests verified. |
| **Structural model adapters** | `IMPLEMENTED` | `structural.dag` (`DirectedGraphAdapter`) and `structural.entity_relation` (`EntityRelationAdapter`) in `spu/spu-structural-dag/`. |
| **SPU `0.2.0` domain examples** | `IMPLEMENTED` | `spu.cpm_schedule`, `simple.structure_summary`, `digital.workflow_check`, `custom.attribute_audit`; `12/12` `spu/tests` + `15/15` legacy `acp-spu/tests` verified. |
| **Express bridge & SPU `0.2.0` Workbench UI** | `IMPLEMENTED` | `server.ts` + `src/` supporting SPU `0.2.0` primitives and legacy `/api/spu/evaluate`. |
| **M0 — Architecture Discovery** | `DONE` | Repo inventory, baseline tests executed (not re-run during doc-only edits), boundaries documented. |
| **M1 — Research & Critical Review** | `DONE` *(research phase)* | External framework comparison + critical review of 62-page PDF + draft M2 Baseline prepared (NOT yet approved for coding). |
| **M2 — Core Contracts (`spu/spu-agentic/`)** | `PROPOSED / SPEC ALIGNED` *(NOT APPROVED, NOT IMPLEMENTED)* | Contracts (`8 entities`, `PlanChangeProposal`, `EventRecord`), `StateStore`/`ExecutorAdapter` protocols, `PlanValidator`, `spu_bridge`, unit tests for `I1`, `I2`, `I3`, `I8` (contract), `I11`. No Python package created yet. |
| **M3 — Minimal Agentic Engine** | `NOT IMPLEMENTED` | `InMemoryStore`, `SqliteStateStore` (WAL), 9-state FSM, `Coordinator`, `VerificationManager`, `HumanController`, adapters, tests for `I1` (regression), `I4–I7`, `I8` (enforcement), `I9–I10`. |
| **M4 — `GEOM-RESEARCH-001` Demo & Experiment A vs B** | `NOT IMPLEMENTED` | Square & circle scenario (`SIMULATED` AI + `REAL` ACP checks) and single-agent vs multi-role comparison. |
| **M5 — Agentic Research Workspace UI** | `NOT IMPLEMENTED` | Planned `/api/agentic/*` endpoints and dedicated UI tab beside SPU `0.2.0`. |
| **M6 — Verification & Legacy Root Docs Sync** | `NOT IMPLEMENTED` | Full suite verification, SHA-256 baseline audit, update of `ARCHITECTURE.md` / `SPECIFICATION.md` / `index.html`. |
| **External real LLM adapter (`ServerLlmAdapter`)** | `PLANNED` | Interface defined (`ExecutorAdapter`, `AI_AGENT`, `REAL`); outside mandatory M4 scope. |
| **Level B/C extensions (dynamic replanning engine, `STALE`, `SOL`, `CSP/TDI`)** | `DEFERRED` | `PlanChangeProposal` contract reserved in M2; runtime engines deferred beyond Level A. |
