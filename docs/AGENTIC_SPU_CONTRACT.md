# Agentic SPU 0.3.0 — Domain Contracts

**Status:** M1 Contract Specification (Target package: `spu/spu-agentic/src/spu_agentic/contracts/`)

---

## 1. Enumerations

### `ExecutorType`
- `AI_AGENT`
- `HUMAN`
- `PYTHON_TOOL`
- `ACP_PRIMITIVE`
- `EXTERNAL_SERVICE`

### `ExecutionMode`
- `SIMULATED` — Deterministic local simulator used when external AI credentials or providers are not configured.
- `REAL` — Live external AI provider, human operator action, or local deterministic tool execution.

### `RoleType` (Standard Vendor-Independent Functional Roles)
- `GEOMETRIC_MODEL_BUILDER`
- `MATHEMATICIAN`
- `RESEARCHER`
- `PROGRAMMER`
- `VERIFIER`
- `SYNTHESIZER`

*(Custom roles are representable via `Role` descriptors without modifying `spu_core`.)*

### `TaskStatus`
- `CREATED` — Initial record created during decomposition.
- `READY` — All predecessor dependencies satisfied; eligible for assignment/scheduling.
- `ASSIGNED` — Bound to an eligible `executor_id` and `role_id` with verified capabilities.
- `RUNNING` — Currently executing via `ExecutorAdapter.execute_task()`.
- `WAITING` — Paused awaiting external signal or `HUMAN` approval checkpoint.
- `COMPLETED` — Output validated against contract (and verification requirements if applicable).
- `NEEDS_REVISION` — Rejected by `VERIFIER` or `HUMAN` with revision feedback; eligible for bounded re-execution.
- `REJECTED` — Permanently rejected or exceeded revision limit without acceptance.
- `FAILED` — Adapter error, invalid output contract, or timeout after retry policy exhaustion.
- `CANCELLED` — Terminated explicitly by `HumanController` or project cancellation.

### `MessageType`
- `TASK_ASSIGNMENT`
- `STATUS_UPDATE`
- `ARTIFACT_SUBMITTED`
- `VERIFICATION_REQUEST`
- `VERIFICATION_PASSED`
- `REVISION_REQUESTED`
- `TASK_REJECTED`
- `TASK_FAILED`
- `HUMAN_INTERVENTION`
- `SYNTHESIS_READY`

---

## 2. Core Domain Entities

### `ResearchProject`
```python
@dataclass(frozen=True)
class ResearchProject:
    project_id: str
    title: str
    objective: str
    scope: str
    status: str                  # DRAFT | ACTIVE | PAUSED | COMPLETED | FAILED | CANCELLED
    created_at: str              # ISO-8601 UTC timestamp
    metadata: Mapping[str, Any]  # execution_mode, limits, tags
```

### `Executor`
```python
@dataclass(frozen=True)
class Executor:
    executor_id: str
    executor_type: ExecutorType
    capabilities: tuple[str, ...]
    adapter_id: str
    availability: str            # AVAILABLE | BUSY | OFFLINE
    execution_mode: ExecutionMode
    metadata: Mapping[str, Any]  # vendor/model hint (optional, non-binding)
```

### `Role`
```python
@dataclass(frozen=True)
class Role:
    role_id: str                 # e.g., "GEOMETRIC_MODEL_BUILDER"
    name: str
    description: str
    required_capabilities: tuple[str, ...]
    expected_artifact_types: tuple[str, ...]
    metadata: Mapping[str, Any]
```
- **Invariance:** A single `Executor` may hold capabilities matching multiple `Role`s (single-agent multi-role scenario). Multiple `Executor`s may hold capabilities for the same `Role`.

### `Task`
```python
@dataclass(frozen=True)
class Task:
    task_id: str
    project_id: str
    title: str
    description: str
    required_capabilities: tuple[str, ...]
    assigned_executor: str | None
    assigned_role: str
    dependencies: tuple[str, ...]        # predecessor task_ids
    input_artifacts: tuple[str, ...]     # artifact_ids (or latest by name)
    output_artifacts: tuple[str, ...]    # produced artifact_ids
    expected_artifact_name: str          # e.g., "geometric_model.json"
    status: TaskStatus
    revision_count: int
    retry_count: int
    requires_human_approval: bool
    result: Mapping[str, Any] | None
    metadata: Mapping[str, Any]
```

### `Artifact`
```python
@dataclass(frozen=True)
class Artifact:
    artifact_id: str             # unique immutable ID, e.g. "ART-0001-v1"
    name: str                    # logical filename, e.g. "geometric_model.json"
    artifact_type: str           # geometric_model | mathematical_analysis | research_notes | verification_report | synthesis_report | acp_report | python_code
    version: int                 # monotonic 1, 2, 3... per logical name within project
    project_id: str
    task_id: str
    produced_by_executor: str
    produced_by_role: str
    execution_mode: ExecutionMode
    parent_artifact_ids: tuple[str, ...]
    content: Mapping[str, Any]
    created_at: str
    checksum_sha256: str
    provenance: Mapping[str, Any]
```

### `Workflow` & `WorkflowEdge`
```python
@dataclass(frozen=True)
class WorkflowEdge:
    edge_id: str
    source_task_id: str
    target_task_id: str
    edge_kind: str               # DEPENDS_ON | PARALLEL_BRANCH | REVIEW_OF | FEEDBACK_TO | SYNTHESIS_INPUT
    condition: str | None        # e.g., "ON_COMPLETED", "ON_NEEDS_REVISION"

@dataclass(frozen=True)
class Workflow:
    workflow_id: str
    project_id: str
    task_ids: tuple[str, ...]
    edges: tuple[WorkflowEdge, ...]
    max_revisions: int = 2
    max_steps: int = 50
```
- **SPU Core Compatibility:** `Workflow.to_structure_model()` projects tasks and edges into `spu_core.StructureModel(structure_type="workflow_graph")`, enabling `spu_core` structural validation and `digital.workflow_check` or graph rendering without modifying `spu_core`.

### `Message`
```python
@dataclass(frozen=True)
class Message:
    message_id: str
    sender: str                  # executor_id or "spu.coordinator" or "human.operator"
    receiver: str
    project_id: str
    task_id: str | None
    message_type: MessageType
    payload_ref: str | None      # artifact_id or summary reference
    summary: str
    timestamp: str
    correlation_id: str
```

---

## 3. `ExecutorAdapter` Interface

All executor providers (Simulated AI, Gemini, OpenAI, Local LLM, Python Tool, ACP Primitive, Human) implement:

```python
class ExecutorAdapter(Protocol):
    @property
    def adapter_id(self) -> str: ...

    @property
    def execution_mode(self) -> ExecutionMode: ...

    def describe_capabilities(self) -> tuple[str, ...]: ...

    def receive_task(self, task: Task, context: Mapping[str, Any]) -> bool: ...

    def execute_task(self, task: Task, context: Mapping[str, Any]) -> AdapterExecutionResult: ...

    def return_result(self, execution_id: str) -> AdapterExecutionResult | None: ...

    def report_status(self, execution_id: str) -> str: ...
```

`AdapterExecutionResult` carries `ok: bool`, `execution_mode: ExecutionMode`, `artifact_name: str`, `artifact_type: str`, `content: Mapping[str, Any]`, `diagnostics: tuple[str, ...]`, `error_code: str | None`, and optional `acp_report: Mapping[str, Any] | None`.

---

## 4. Implementation Status Classification (M1 Baseline)

| Capability | Classification | Notes |
| :--- | :--- | :--- |
| SPU Core `0.2.0` & ACP Core `2.0.0` | **implemented** | Frozen baseline verified at M0. |
| Agentic SPU `0.3.0` contracts & architecture docs | **implemented** | Defined in M1 (`docs/AGENTIC_SPU_*.md`). |
| Agentic SPU Python engine (`spu/spu-agentic/`) | **planned** | Scheduled for M2 implementation. |
| Geometric Research Team executor adapters | **simulated** (planned for M3) | Uses `ExecutionMode.SIMULATED` explicitly labeled. |
| External AI provider adapters (Gemini / OpenAI / local) | **planned** (adapter interface only in 0.3.0) | `externally integrated` requires live credentials & separate verification. |
| Agentic Research Workbench UI | **planned** | Scheduled for M4 implementation. |
