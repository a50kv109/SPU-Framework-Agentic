# Agentic SPU 0.3.0 — Domain Architecture

**Status:** M1 Specification (Design & Contracts frozen prior to M2 implementation)  
**Target Package:** `spu/spu-agentic/` (`spu_agentic` v0.3.0)  
**Baseline Dependencies:** `spu_core == 0.2.0` (frozen), `acp_core == 2.0.0` (unmodified)

---

## 1. Architectural Purpose & Principle

**Agentic SPU** is a domain extension layered above **SPU Core 0.2.0** that organizes collaborative intellectual work among heterogeneous participants (**executors**) pursuing a shared research objective:

> SPU organizes the collaborative activity of executors with distinct capabilities, roles, and processing methods toward a shared goal. Executors may include AI agents, humans, Python programs, external services, and deterministic ACP computational primitives.

SPU does **not** implement model intelligence inside SPU Core or ACP Core; it structures objectives, decomposes subtasks, coordinates dependencies and feedback loops, manages artifact provenance, enforces independent verification, and provides human control checkpoints.

---

## 2. Strict Five-Layer Separation

| Layer | Package / Boundary | Responsibility | Forbidden Coupling |
| :--- | :--- | :--- | :--- |
| **1. ACP Core (`2.0.0`)** | `acp-core/` | Deterministic `ComputationBlock` contract, `BlockSpec`, `ComputationReport`, `Status`, `safe_invoke()`. | Zero agent state, zero LLM/API logic, zero workflow coordination. Unmodified. |
| **2. SPU Core (`0.2.0`)** | `spu/spu-core/` | Domain-neutral `StructureModel`, `ParameterRegistry`, `ConstraintSpec`, `StructuralModelRegistry`, `PrimitiveRegistry`, `DomainRegistry`, `SpuExecutor`. | Zero AI vendor SDKs, zero agent state machines, zero CPM logic. Frozen at `0.2.0`. |
| **3. Agentic SPU Domain (`0.3.0`)** | `spu/spu-agentic/` | `ResearchProject`, `Executor`, `Role`, `Task`, `Artifact`, `Workflow`, `Message`, `TaskStateMachine`, `VerificationManager`, `HumanControl`, `ResearchSynthesizer`. | Cannot modify `acp-core/` or `spu/spu-core/`; cannot import vendor LLM SDKs directly in domain entities. |
| **4. Agent & Tool Adapters** | `spu/spu-agentic/src/spu_agentic/adapters/` | Implement `ExecutorAdapter` protocol for `SIMULATED` AI agents, Python tools, ACP primitive invocations (`acp_core.safe_invoke`), human-in-the-loop checkpoints, and future `REAL` external providers (Gemini, OpenAI, local models). | Must clearly separate `ExecutionMode.SIMULATED` from `ExecutionMode.REAL`. Cannot execute arbitrary unpermitted shell commands. |
| **5. Application Layer** | `server.ts`, `src/` | Express bridge + Agentic Research Workspace UI for project overview, registries, workflow graph, task assignments, message log, artifact browser, verification results, synthesis report, and human approvals. | Never mocks backend state transitions in client UI; preserves Industrial CPM (`spu.cpm_schedule`) as an independent domain. |

---

## 3. Why AI Agents Are Not ACP `ComputationBlock`s

| Dimension | ACP `ComputationBlock` | Agentic SPU `Executor` (`AI_AGENT` / `HUMAN`) |
| :--- | :--- | :--- |
| **Execution Nature** | Strictly deterministic, stateless, bounded (`safe_invoke()`). | Stateful, probabilistic, iterative, potentially externally hosted. |
| **Lifecycle** | Single atomic input -> `ComputationReport`. | Multi-step task assignment, waiting, revision (`NEEDS_REVISION`), rejection, human intervention. |
| **Relationship** | **Tool / Evaluator** invoked deterministically *inside* a research workflow or by an agent task. | **Participant** coordinated by Agentic SPU toward a shared `ResearchProject`. |

An agent (e.g., `MATHEMATICIAN` or `VERIFIER`) may delegate exact numerical checks or formula evaluations to an `ACP_PRIMITIVE` executor via `SpuExecutor` / `acp_core.safe_invoke()`, recording the returned `ComputationReport` as a provenance-linked `Artifact`.

---

## 4. Eight Core Agentic SPU Subsystems

1. **Executor Registry (`ExecutorRegistry`):** Stores registered `Executor` identities, types (`AI_AGENT`, `HUMAN`, `PYTHON_TOOL`, `ACP_PRIMITIVE`, `EXTERNAL_SERVICE`), declared capabilities, adapter IDs, execution mode (`SIMULATED` / `REAL`), and availability.
2. **Role Registry (`RoleRegistry`):** Defines vendor-independent functional roles (`RESEARCHER`, `MATHEMATICIAN`, `GEOMETRIC_MODEL_BUILDER`, `PROGRAMMER`, `VERIFIER`, `SYNTHESIZER`) and required capability profiles. Supports many-to-many executor/role assignment.
3. **Task Manager (`TaskManager`):** Creates, decomposes, assigns, and tracks `Task` lifecycles, dependencies, input/output artifact references, and explicit `TaskStatus` transitions.
4. **Workflow Coordinator (`WorkflowCoordinator`):** Models task graphs supporting sequential chains, parallel fan-out/fan-in, dependent/independent branches, review/feedback cycles (`NEEDS_REVISION`), rejection (`REJECTED`), reassignment, and bounded repeated execution (`max_revisions`, `max_steps`). Maps structurally onto `spu_core.StructureModel` (`workflow_graph` / `entity_relation`) for inspection without breaking `spu_core`.
5. **Artifact Registry (`ArtifactRegistry`):** Versioned, immutable store of research artifacts (geometric models, formulas, proofs, hypotheses, Python code, numerical results, verification reports, synthesis reports) with full provenance (`produced_by_task`, `produced_by_executor`, `role`, `execution_mode`, `parent_artifact_ids`, `timestamp`).
6. **Communication Interface (`MessageBus` / `CommunicationLog`):** Structured `Message` envelopes connecting participants (`TASK_ASSIGNMENT`, `ARTIFACT_SUBMITTED`, `VERIFICATION_REQUEST`, `REVISION_REQUESTED`, `REJECTION_NOTICE`, `HUMAN_INTERVENTION`, `SYNTHESIS_READY`) with `correlation_id`, avoiding unstructured chat-only state.
7. **Verification Manager (`VerificationManager`):** Enforces independent verification (verifier cannot approve its own artifact), validates output structure before a task can transition to `COMPLETED`, triggers `NEEDS_REVISION` or `REJECTED`, and records contradiction/assumption checks.
8. **Human Control (`HumanController`):** Explicit checkpoints allowing a human operator to approve outputs, reject/request revision, reassign tasks/roles, pause/resume, or cancel execution.

---

## 5. Safety & Governance Boundaries

- **Core Immutability:** No runtime agent adapter has write access to `acp-core/` or `spu/spu-core/`.
- **Controlled Tool Boundary:** `PYTHON_TOOL` and `ACP_PRIMITIVE` adapters execute only registered, allowlisted handlers—never arbitrary shell commands.
- **Zero-Trust Verification:** Returning an executor payload never automatically marks a task `COMPLETED`; output schema validation and (when configured) independent `VERIFIER` checks are required.
- **Execution Limits:** Bounded retries (`max_retries`), bounded revision cycles (`max_revisions`), step budgets (`max_steps`), and explicit per-task timeouts (`timeout_sec`) prevent runaway loops.
- **Transparency (`SIMULATED` vs `REAL`):** Every `Executor` and `Artifact` records whether output came from a `SIMULATED` adapter or a `REAL` external integration; simulated outputs are never labeled as real AI responses.
