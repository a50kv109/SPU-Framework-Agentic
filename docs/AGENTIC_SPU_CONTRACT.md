# Agentic SPU — Domain Contracts (Aligned with M2 Baseline)

- **Статус документа:** `PROPOSED / SPEC ALIGNED` с [`AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md) (**не утверждён** владельцем проекта; для независимой проверки)
- **Статус реализации runtime:** `NOT IMPLEMENTED` (целевой пакет M2: `spu/spu-agentic/src/spu_agentic/contracts/`)
- **Стиль реализации:** Python `>= 3.10`, stdlib `@dataclass(frozen=True, slots=True)` (без `pydantic`/`pytest`)

> **Примечание о согласовании:** прежние черновые имена `ResearchProject`, `Workflow`/`WorkflowEdge`, 10-состояний `TaskStatus` (`CREATED`/`READY`/`RUNNING`/`WAITING`/`REJECTED`) и поле `assigned_executor` внутри `Task` **выведены из употребления** и заменены контрактами M2 Baseline (`Project`, `TaskPlan`, `TaskDependency`, `Assignment`, 9-состояний `TaskStatus`, `ExecutorType × ExecutionMode`, `Review`, `Revision`, `PlanChangeProposal`, `EventRecord`).

---

## 1. Перечисления

- **`ExecutorType`:** `AI_AGENT | HUMAN | TOOL | ACP_PRIMITIVE | EXTERNAL_SERVICE`
- **`ExecutionMode`:** `REAL | SIMULATED` *(независимая от `ExecutorType` ось)*
- **`TaskStatus` (9 состояний):** `PENDING | ASSIGNED | IN_PROGRESS | SUBMITTED | UNDER_REVIEW | NEEDS_REVISION | COMPLETED | FAILED | CANCELLED`
- **`VerificationKind`:** `DETERMINISTIC | STRUCTURAL | LOGICAL_EXPERT`
- **`ReviewDecision`:** `APPROVE | NEEDS_REVISION | REJECT`
- **`FindingSeverity`:** `INFO | MAJOR | BLOCKER`
- **`PlanChangeOpKind`:** `ADD_TASK | ADD_DEPENDENCY | REMOVE_DEPENDENCY | UPDATE_ACCEPTANCE_CRITERIA | CANCEL_PENDING_TASK`

---

## 2. Восемь основных сущностей (Уровень A)

1. **`Project`** (`project_id`, `title`, `objective`, `status`, `active_plan_version`, `limits: ProjectLimits`, `created_at`, `metadata`) — верхний контейнер цели, политики лимитов и активной версии плана.
2. **`TaskPlan`** (`project_id`, `plan_version`, `parent_version`, `proposal_id`, `tasks`, `dependencies: tuple[TaskDependency, ...]`, `checksum_sha256`, `created_at`, `created_by`) — иммутабельный версионируемый DAG задач, устойчивый к смене исполнителей. `checksum_sha256` вычисляется от canonical JSON описаний задач (без runtime `status`) и `dependencies`.
3. **`Task`** (`task_id`, `title`, `objective`, `required_role`, `required_capabilities`, `expected_artifact_name`, `expected_artifact_type`, `acceptance_criteria`, `required_verifications`, `requires_human_approval`, `status`, `metadata`) — единица работы; **не** хранит историю назначений. Поле `status` по умолчанию равно `TaskStatus.PENDING`, а текущее runtime-состояние FSM хранится отдельно через `StateStore.update_task_status(...)`.
4. **`Assignment`** (`assignment_id`, `project_id`, `task_id`, `plan_version`, `executor_id`, `role_id`, `attempt_number`, `assigned_by`, `reason`, `assigned_at`, `unassigned_at`, `is_active`) — отдельная append-only история привязок исполнителей к задаче (не более одного активного назначения на задачу).
5. **`Executor`** (`executor_id`, `display_name`, `executor_type`, `execution_mode`, `capabilities`, `adapter_id`, `available`, `metadata`) — описание подключаемого исполнителя с независимыми `ExecutorType` и `ExecutionMode`.
6. **`Artifact`** (`artifact_id`, `name`, `artifact_type`, `version`, `content`, `checksum_sha256`, `provenance: ArtifactProvenance`) — иммутабельный версионируемый результат (`version`: монотонно `1, 2, 3…` в рамках `(project_id, name)`; `checksum_sha256` от `acp_core.canonical_json(content)`). `ArtifactProvenance` обязан содержать `project_id`, `plan_version`, `task_id`, `assignment_id`, `executor_id`, `executor_type`, `execution_mode`, `role_id`, `tool_ref`, `config_fingerprint`, `parent_artifact_ids`, `created_at`.
7. **`Review`** (`review_id`, `project_id`, `task_id`, `plan_version`, `artifact_id`, `reviewer_executor_id`, `reviewer_type`, `reviewer_mode`, `reviewer_role`, `verification_kind`, `decision`, `findings`, `is_independent_executor`, `proof_scope_note`, `created_at`) — неизменяемый вердикт проверки конкретного артефакта. Для `VerificationKind.DETERMINISTIC` непустое `proof_scope_note` обязательно.
8. **`Revision`** (`revision_id`, `project_id`, `task_id`, `plan_version`, `source_review_id`, `target_artifact_id`, `revision_number`, `feedback`, `status: OPEN | RESOLVED | SUPERSEDED`, `resolved_by_artifact_id`, `created_at`) — запрос на доработку, сохраняющий предыдущие версии артефактов.

### Сопутствующие контракты и инфраструктура
- **`ProjectLimits`:** `max_steps`, `max_retries_per_task`, `max_revisions_per_task`, `timeout_sec_per_task`, `max_plan_versions`.
- **`TaskDependency`:** `predecessor_task_id`, `successor_task_id`, `kind` (`FINISH_TO_START | DATA_FLOW | VERIFICATION_GATE`).
- **`PlanChangeProposal` & `PlanChangeOperation`:** контракт атомарных мутаций `TaskPlan` (runtime-статусы предложения: `PROPOSED | VALIDATED | APPROVED | APPLIED | REJECTED` — это значения будущего перечисления, а не статус документа; схема в **M2**, движок перепланирования — после базового цикла исполнения).
- **`EventRecord` (`EventLog`):** инфраструктурная append-only запись событий аудита (не бизнес-сущность).
- **`StateStore` (интерфейс в M2, реализации в M3):** единый контракт хранения проектов, версий `TaskPlan`, runtime-статуса задач, истории `Assignment`, иммутабельных `Artifact`, `Review`, `Revision`, `PlanChangeProposal` и `EventLog` (`InMemoryStore` для тестов, `SqliteStateStore` на stdlib `sqlite3` WAL для рабочего режима).

*(Полные определения dataclass-сигнатур, протоколы `StateStore` и `ExecutorAdapter` зафиксированы в [`AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md), разделы 3, 5 и 6.)*

---

## 3. Совместимость с `ACP Core 2.0.0` и `SPU Core 0.2.0`

- `acp_core` (`2.0.0`) используется без изменений: `validate_json_value()`, `canonical_json()`, `ComputationReport`, `Status`, `safe_invoke()`.
- Проекция `task_plan_to_structure_model(plan) -> spu_core.StructureModel(structure_type="workflow_graph")` живёт в `spu_agentic/bridge/spu_bridge.py` без изменения `spu/spu-core/` (`0.2.0`).
- `PlanValidator` в `spu-agentic` всегда выполняет собственную проверку уникальности ID, висячих ссылок и циклов (Kahn/DFS), не полагаясь на `DirectedGraphAdapter`.

---

## 4. Соответствие инвариантам `I1–I11` и разделение M2 / M3

- **M2 (контракты, валидатор, протоколы):** проверяются **I1** (изоляция ядра), **I2** (целостность `TaskPlan`), **I3** (ортогональность `ExecutorType × ExecutionMode`), **I8** (контракт `proof_scope_note`), **I11** (сериализация `PlanChangeProposal`).
- **M3 (FSM-движок, `StateStore`, координатор, адаптеры):** проверяются **I1** (регрессия), **I4** (неизменность `TaskPlan` при переназначении), **I5** (выполнение ≠ приёмка), **I6** (запрет самоподтверждения), **I7** (append-only история артефактов и `parent_artifact_ids`), **I8** (приёмка), **I9** (необратимость `COMPLETED`), **I10** (аудит `EventLog` и лимиты).

---

## 5. Статус реализации контрактов

| Элемент | Статус |
| :--- | :--- |
| `ACP Core 2.0.0` и `SPU Core 0.2.0` | `IMPLEMENTED` (frozen) |
| Спецификация контрактов M2 Baseline | `PROPOSED / SPEC ALIGNED` (не утверждено владельцем проекта) |
| Python-код контрактов (`spu/spu-agentic/`), протоколы `StateStore`/`ExecutorAdapter`, `PlanValidator`, `spu_bridge` | `NOT IMPLEMENTED` (этап **M2**) |
| `StateStore` реализации (`InMemoryStore`, `SqliteStateStore`), 9-состояний FSM, адаптеры | `NOT IMPLEMENTED` (этап **M3**) |
| `GEOM-RESEARCH-001` (`SIMULATED` + `REAL` ACP) и Эксперимент A vs B | `NOT IMPLEMENTED` (этап **M4**) |
| Внешний LLM-адаптер (`ServerLlmAdapter`, `AI_AGENT`, `REAL`) | `PLANNED` (вне обязательного объёма M4) |
