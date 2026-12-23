# Agentic SPU 0.3.0 — Execution Model & State Machine

**Status:** M1 Specification (Target module: `spu/spu-agentic/src/spu_agentic/engine/`)

---

## 1. Task State Transition Matrix

A task **cannot** become `COMPLETED` merely because an executor returned a response. Every response passes through contract validation and (when required) verification or human checkpoints.

| Current State | Allowed Next States | Trigger / Guard Condition |
| :--- | :--- | :--- |
| `CREATED` | `READY`, `CANCELLED` | `READY` when all `dependencies` are `COMPLETED` (and not blocked by human pause). |
| `READY` | `ASSIGNED`, `CANCELLED` | `ASSIGNED` when an `Executor` is `AVAILABLE` and satisfies `task.required_capabilities`. Missing capability emits diagnostic `MISSING_EXECUTOR_CAPABILITY` and keeps task unrunnable or `FAILED` if strict. |
| `ASSIGNED` | `RUNNING`, `READY`, `CANCELLED` | `RUNNING` upon `adapter.receive_task()` acceptance; `READY` if reassigned by `HumanController`. |
| `RUNNING` | `WAITING`, `COMPLETED`, `NEEDS_REVISION`, `FAILED`, `CANCELLED` | Output validator checks structural completeness + provenance: <br>• Timeout/exception -> retry up to `max_retries`, else `FAILED`. <br>• `requires_human_approval=True` -> `WAITING`. <br>• Valid output & no pending approval -> `COMPLETED`. |
| `WAITING` | `COMPLETED`, `NEEDS_REVISION`, `REJECTED`, `ASSIGNED`, `CANCELLED` | Resolved by `HumanController` (`approve`, `request_revision`, `reject`, `reassign`, `cancel`). |
| `NEEDS_REVISION` | `READY`, `ASSIGNED`, `REJECTED`, `CANCELLED` | Triggered by `VERIFIER` findings or `HUMAN` revision request. Increments `revision_count`; if `revision_count > workflow.max_revisions`, transitions to `REJECTED`. |
| `REJECTED` | *(terminal, or `READY` via explicit human override)* | Permanent rejection unless human intervenes to reopen/reassign. |
| `FAILED` | `READY`, `CANCELLED` | Retriable only via explicit human reset/reassignment. |
| `COMPLETED` | `NEEDS_REVISION` | Only when a downstream `VERIFIER` or `HUMAN` rejects the produced artifact and opens a feedback loop on the upstream producer task. |
| `CANCELLED` | *(terminal)* | Project or task aborted by `HumanController`. |

---

## 2. Independent Verification & Feedback Loops

1. **No Self-Approval:** `VerificationManager` checks `verifier_executor_id` and `producer_task.assigned_executor` / `producer_artifact.produced_by_role`. A `VERIFIER` task cannot verify an artifact it produced under the same `role_id` (`VERIFIER` cannot approve `verification_report.json` via another `VERIFIER` self-loop); in single-agent mode where one AI executor swaps roles sequentially, the system records distinct `produced_by_role` entries (`GEOMETRIC_MODEL_BUILDER` vs `VERIFIER`) and forbids a `VERIFIER` task from reviewing its own verification output.
2. **Feedback Cycle (`NEEDS_REVISION`):**
   - When `VERIFIER` emits `decision = "NEEDS_REVISION"` targeting upstream task `T_k` (e.g., `GEOMETRIC_MODEL_BUILDER` or `MATHEMATICIAN`):
     1. `T_k` transitions `COMPLETED -> NEEDS_REVISION -> READY` (with `revision_count += 1` and revision instructions attached in `Message(REVISION_REQUESTED)`).
     2. Dependent downstream tasks (including `VERIFIER` and `SYNTHESIZER`) are marked `CREATED` / re-queued behind `T_k` so they re-run against the newly produced artifact `v(n+1)`.
     3. Previous artifact versions (`v1`) remain preserved in `ArtifactRegistry`; `v2` links `parent_artifact_ids = ("ART-...-v1",)`.
   - When `revision_count > max_revisions`, `T_k` transitions to `REJECTED` and the workflow halts cleanly with a transparent failure/rejection record.

---

## 3. Parallel & Sequential Coordination

- **Step Scheduling (`WorkflowCoordinator.step()`):**
  1. Scan `CREATED` tasks whose `dependencies` are all `COMPLETED` -> transition to `READY`.
  2. Match all `READY` tasks to available `Executor`s matching `required_capabilities` (preserving deterministic lexicographic ordering by `task_id` and `executor_id` for reproducible simulated runs).
  3. Multiple `READY` tasks whose capabilities are satisfied by distinct `AVAILABLE` executors execute concurrently within the same coordination wave (`parallel_wave`), while a single-executor configuration executes them sequentially across steps as the executor becomes `AVAILABLE` between steps.
- **Deterministic Coordination Guarantee:** Under `ExecutionMode.SIMULATED` with deterministic task ordering and fixed timestamps/sequence counters in test mode, identical project definitions produce identical task transition logs, message sequences, and artifact version chains.

---

## 4. Timeout, Retry, Failure & ACP Tool Bridge

- **Timeout Enforcement:** Each `execute_task()` call runs with a `timeout_sec` budget. Simulated timeout adapters or exceeded deadlines emit `TASK_TIMEOUT`, increment `retry_count`, and transition to `FAILED` once `retry_count > max_retries`.
- **ACP Tool Integration inside Agent Workflows:**
  - When a `MATHEMATICIAN` or `VERIFIER` subtask needs deterministic numerical verification (e.g., checking Pythagorean residuals $R^2 - (s/2)^2$, area ratios, or DAG workflow structure via `digital.workflow_check`), the agent or `ACP_PRIMITIVE` executor invokes `spu_core.SpuExecutor.execute(...)` -> `acp_core.safe_invoke(...)`.
  - The resulting ACP `ComputationReport` is stored in `ArtifactRegistry` (`artifact_type="acp_report"`) with its SHA-256 `config_fingerprint` and exact ACP `Status`.

---

## 5. Human Control Checkpoints

`HumanController` supports five explicit interventions on any active `ResearchProject`:
1. `approve_task(task_id, comment)` — transitions `WAITING -> COMPLETED`.
2. `request_revision(task_id, feedback)` — transitions `COMPLETED` or `WAITING -> NEEDS_REVISION` and triggers downstream re-evaluation.
3. `reject_task(task_id, reason)` — transitions `WAITING` / `RUNNING` / `READY` -> `REJECTED`.
4. `reassign_task(task_id, executor_id, role_id=None)` — verifies capability match and rebinds ownership cleanly with a `HUMAN_INTERVENTION` message.
5. `pause_project()` / `resume_project()` / `cancel_project()` — halts or resumes workflow progression cleanly.
