# Roadmap (`SPU-Framework-Agentic` — Unified `M0–M6`)

## Frozen Base Platform — SPU Foundation `0.2.0`
**Status:** `IMPLEMENTED` · Completed and frozen (`acp-core/`, `spu/spu-core/`, `spu/spu-structural-dag/`, `spu/spu-examples/`, `server.ts`, `src/`).

---

## M0 — Architecture Discovery
**Status:** `DONE` (accepted)

- Inventory of inherited `SPU Framework 0.2.0` and `ACP Core 2.0.0` components.
- Baseline test verification (`20/20` `acp-core`, `12/12` `spu/tests`, `15/15` `acp-spu`, `tsc --noEmit`).
- Confirmed zero existing Agentic SPU runtime code.

---

## M1 — Research, Critical Review & Architectural Synthesis
**Status:** `DONE` *(research phase; M2 Baseline candidate awaits independent review & owner approval)*

- Framework review (LangGraph, Microsoft Agent Framework / AutoGen / Magentic-One, CrewAI, Semantic Kernel, Google ADK, OpenAI Agents SDK, Temporal, Blackboard).
- Critical audit of the 62-page research PDF (verified facts vs secondary claims, repo identifier drift, `GEOM-RESEARCH-001` correction, complexity pruning).
- Fixed proposed Level A scope and aligned all `docs/AGENTIC_SPU_*.md` documents with [`docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md) (NOT approved for coding yet).

---

## M2 — Core Contracts (`spu/spu-agentic/`)
**Status:** `PROPOSED / SPEC ALIGNED` · **NOT APPROVED** · Runtime code `NOT IMPLEMENTED`

- Create `spu/spu-agentic/` (Python stdlib `dataclasses`, zero `pydantic`/`pytest`, zero LLM-SDK imports) **only after explicit owner approval**.
- Implement contracts for 8 core entities (`Project`, `TaskPlan`, `Task`, `Assignment`, `Executor`, `Artifact`, `Review`, `Revision`), `PlanChangeProposal`, `EventRecord`, `StateStore` protocol, `ExecutorAdapter` protocol.
- Implement `PlanValidator` (explicit Kahn/DFS cycle + dangling check) and `bridge/spu_bridge.py` (`TaskPlan → spu_core.StructureModel`).
- Unit tests covering invariants **I1** (core isolation), **I2** (`TaskPlan` integrity), **I3** (`ExecutorType × ExecutionMode`), **I8** (`Review.proof_scope_note` contract), **I11** (`PlanChangeProposal` canonical JSON), and `SPU Core` compatibility.

---

## M3 — Minimal Agentic Engine
**Status:** `NOT IMPLEMENTED`

- `InMemoryStore` (tests) and `SqliteStateStore` (stdlib `sqlite3`, WAL).
- 9-state Task FSM with irreversible `COMPLETED`, `Coordinator`, `AssignmentRegistry`, `VerificationManager` (3 `VerificationKind` modes, no self-approval), `HumanController`.
- `SimulatedAgentAdapter`, `AcpPrimitiveAdapter`, `PythonToolAdapter`, `HumanCheckpointAdapter`.
- Unit/negative tests covering **I1** (regression), **I4** (reassignment immutability), **I5** (execution ≠ acceptance), **I6** (no self-approval), **I7** (append-only artifacts & `parent_artifact_ids`), **I8** (verification enforcement), **I9** (irreversible `COMPLETED`), and **I10** (`EventLog` & limits).

---

## M4 — Demonstration (`GEOM-RESEARCH-001`) & Experiment A vs B
**Status:** `NOT IMPLEMENTED`

- Runnable square-and-circle scenario with `SIMULATED` AI roles + `REAL` ACP checks.
- Seeded error (`S_out = π·s²`) caught by deterministic verification and resolved via `Review → Revision` (`v1 → v2`).
- Reassignment demo preserving `TaskPlan.checksum_sha256`.
- Controlled comparison: **Experiment A** (single AI executor + ACP tools) vs **Experiment B** (specialized roles under Agentic SPU).

---

## M5 — Agentic Workbench UI
**Status:** `NOT IMPLEMENTED`

- Add `/api/agentic/*` bridge routes in `server.ts`.
- Add dedicated Agentic Workspace tab in `src/` alongside unchanged SPU `0.2.0` views.

---

## M6 — Verification & Baseline Sync
**Status:** `NOT IMPLEMENTED`

- Full test run (`acp-core`, `spu`, `acp-spu`, `spu-agentic`, `tsc`, `vite build`, browser check).
- SHA-256 audit confirming `acp-core/` and `spu/spu-core/` remain untouched.
- Update legacy `0.1.0` root docs/titles (`ARCHITECTURE.md`, `SPECIFICATION.md`, `index.html`).

---

## Deferred Beyond Level A (`DEFERRED`)

- Dynamic `PlanChangeProposal` execution engine & cascading `STALE` invalidation (Level B).
- Optional server-side `ServerLlmAdapter` (`AI_AGENT`, `REAL` via `/api/*`) (Level B).
- Multi-tier memory, `SOL` epistemic kernel extensions, `CSP-0.1`/`TDI` skill drift passports, `RCPSP` scheduling, auctions / `CNP`, distributed execution (Level C).
