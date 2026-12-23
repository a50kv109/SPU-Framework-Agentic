# AGENTIC SPU — M2 Implementation Baseline

- **Статус:** `PROPOSED / FOR INDEPENDENT REVIEW` (кандидат на единый источник истины M2 Baseline; **не утверждён** владельцем проекта; runtime-реализация M2 — `NOT IMPLEMENTED`)
- **Базовая линия (неизменяемая):** `ACP Core 2.0.0` (`acp-core/`), `SPU Core 0.2.0` (`spu/spu-core/`, frozen)
- **Целевой пакет будущей реализации M2:** `spu/spu-agentic/` (`spu_agentic`, Python `>= 3.10`, stdlib + `acp_core` + `spu_core`, без `pydantic`/`pytest`)
- **Согласованный объём v0.1 (Уровень A):** **8 основных сущностей** + **9 состояний FSM** + отдельный инфраструктурный append-only **`EventLog`** + заложенные контракты **`TaskPlan` versioning / `PlanChangeProposal`** (реализация движка перепланирования вынесена за пределы базового цикла исполнения).

> **Примечание о границах:** данный документ фиксирует **контракты к реализации в M2**. На момент записи пакета `spu/spu-agentic/` и исполняемого runtime Agentic SPU в репозитории **нет**. Устаревшие корневые документы (`ARCHITECTURE.md`, `SPECIFICATION.md`, `index.html`) не изменяются до этапа **M6**.

---

## 1. Принятые архитектурные решения

| ID | Решение | Статус |
| --- | --- | --- |
| **D1** | **Уровень A как основа v0.1:** 8 основных сущностей (`Project`, `TaskPlan`, `Task`, `Assignment`, `Executor`, `Artifact`, `Review`, `Revision`) и 9 состояний FSM. `EventLog` (`EventRecord`) является отдельным инфраструктурным механизмом аудита, а не бизнес-сущностью. Внешние концепции `SOL 5.2`, `CSP-0.1`/`TDI`, 6 контуров памяти, 14-состояний FSM и аукционы исполнителей **отложены** на Уровни B/C. | `PROPOSED` |
| **D2** | **Канонический контрольный сценарий M4:** `GEOM-RESEARCH-001` — квадрат со стороной $s$, вписанная и описанная окружности (по фактическому файлу `docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md`, а не «2D-ферма» из ошибочной ссылки в исследовательском PDF). | `PROPOSED` |
| **D3** | **`TaskPlan` versioning и `PlanChangeProposal`:** контракты версий плана (`plan_version`, `parent_version`) и предложений изменения плана закладываются **уже в M2**. Полноценный движок динамического перепланирования реализуется **после** проверки базового цикла исполнения задач (M3+ / Уровень B). | `PROPOSED` |
| **D4** | **Честные режимы исполнения в M4:** `SIMULATED` AI-исполнители + `REAL` детерминированные инструменты ACP. Протокол `ExecutorAdapter` с первого дня поддерживает подключение реального LLM через серверный интерфейс (напр., будущий `server.ts` `/api/agentic/*` с `GEMINI_API_KEY`), но интеграция внешнего LLM **не входит** в обязательный объём M4. | `PROPOSED` |
| **D5** | **Абстракция `StateStore`:** интерфейс определяется в **M2**. Реализации в M3: `InMemoryStore` (тесты) и `SqliteStateStore` (Python stdlib `sqlite3`, WAL, рабочее состояние между вызовами CLI/Express). | `PROPOSED` |
| **D6** | **Ортогональные оси `ExecutorType` и `ExecutionMode`:** тип исполнителя и режим его исполнения никогда не смешиваются в одном перечислении. | `PROPOSED` |
| **D7** | **Обязательный provenance артефактов:** каждый `Artifact` хранит версию, ссылку на входы, создателя, инструмент, `assignment_id` и `plan_version`. | `PROPOSED` |
| **D8** | **Разделение видов проверки и запрет самоподтверждения:** независимая проверка (`Review`) отделена от повторной генерации; различаются 3 типа проверки: `DETERMINISTIC`, `STRUCTURAL`, `LOGICAL_EXPERT`. Детерминированное численное равенство **не** приравнивается к логическому доказательству общей теоремы. | `PROPOSED` |
| **D9** | **История назначений:** переназначение исполнителя не мутирует `Task` и не перезаписывает предыдущие `Assignment`. | `PROPOSED` |
| **D10** | **Неизменность фундамента:** `acp-core/` (`2.0.0`) и `spu/spu-core/` (`0.2.0`) остаются строго неизменёнными. | `PROPOSED` |
| **D11** | **Экспериментальная проверка гипотезы в M4:** запланированы **Эксперимент A** (один AI-исполнитель с ACP-инструментами) и **Эксперимент B** (несколько специализированных ролей под координацией Agentic SPU) при сопоставимых лимитах вызовов/бюджета; сравниваются корректность, обнаружение ошибок, стоимость и воспроизводимость. | `PROPOSED` (план M4) |

---

## 2. Список сущностей и их ответственности

### 2.1 Восемь основных сущностей (Уровень A)

| # | Сущность | Ответственность | Мутабельность |
| --- | --- | --- | --- |
| 1 | **`Project`** | Верхний контейнер цели (`objective`), политики лимитов (`ProjectLimits`), текущего статуса и ссылки на `active_plan_version`. | Статус и `active_plan_version` обновляются координатором |
| 2 | **`TaskPlan`** | Иммутабельный версионируемый снимок структуры работы (`plan_version`, `parent_version`, задачи, зависимости `dependencies`, критерии приёмки). Устойчив к смене исполнителей. | **Immutable** (новая правка → новая версия `v(k+1)`) |
| 3 | **`Task`** | Единица работы внутри `TaskPlan`: цель, зависимости, требуемые роль и компетенции, ожидаемый артефакт, критерии приёмки, флаг `requires_human_approval` и начальный `status` (`PENDING`). Не владеет историей исполнителей; текущее runtime-состояние FSM хранится отдельно через `StateStore.update_task_status(...)`. | В `TaskPlan` immutable; runtime-статус меняется только через FSM и `StateStore` |
| 4 | **`Assignment`** | Запись о назначении конкретного `Executor` на конкретный `Task` под определённой `role_id` с указанием `assigned_by`, `reason` и временного интервала активности. | Закрывается (`is_active=False`, `unassigned_at`); история **append-only** |
| 5 | **`Executor`** | Подключаемый исполнитель с независимыми характеристиками `executor_type: ExecutorType` и `execution_mode: ExecutionMode`, списком `capabilities` и `adapter_id`. | Конфигурация реестра (не содержит состояние задач) |
| 6 | **`Artifact`** | Иммутабельный версионируемый результат выполнения задачи с SHA-256 контрольной суммой и полным объектом `ArtifactProvenance`. | **Immutable, append-only** |
| 7 | **`Review`** | Самостоятельный вердикт проверки конкретного `Artifact` с указанием `verification_kind` (`DETERMINISTIC` / `STRUCTURAL` / `LOGICAL_EXPERT`), `decision` и структурированных `findings`. | **Immutable, append-only** |
| 8 | **`Revision`** | Самостоятельный запрос на доработку, создаваемый по `Review(NEEDS_REVISION)`; фиксирует номер ревизии, ссылку на замечания и целевой артефакт без удаления старой версии. | Создаётся при `NEEDS_REVISION`; статус закрытия (`OPEN` → `RESOLVED`) |

### 2.2 Заложенный контракт будущего перепланирования (M2 — контракт, позже — движок)
- **`PlanChangeProposal`** (и вложенная **`PlanChangeOperation`**) — описывает атомарную мутацию `TaskPlan` (`ADD_TASK`, `ADD_DEPENDENCY`, `REMOVE_DEPENDENCY`, `UPDATE_ACCEPTANCE_CRITERIA`, `CANCEL_PENDING_TASK`). **В M2 определяется только структура данных и базовая валидация схемы.**

### 2.3 Инфраструктурный механизм (не бизнес-сущность)
- **`EventLog` / `EventRecord`** — append-only журнал переходов FSM, назначений, публикаций артефактов, проверок, ошибок и вмешательств человека.

### 2.4 Диаграмма основных связей

```mermaid
erDiagram
    PROJECT ||--o{ TASK_PLAN : "versions (v1, v2...)"
    PROJECT ||--o{ PLAN_CHANGE_PROPOSAL : "contracts (M2+)"
    TASK_PLAN ||--|{ TASK : "contains"
    TASK ||--o{ TASK : "depends_on"
    TASK ||--o{ ASSIGNMENT : "history"
    EXECUTOR ||--o{ ASSIGNMENT : "bound_to"
    TASK ||--o{ ARTIFACT : "produces (v1, v2...)"
    ASSIGNMENT ||--o{ ARTIFACT : "provenance"
    ARTIFACT ||--o{ ARTIFACT : "parent_artifact_ids"
    ARTIFACT ||--o{ REVIEW : "evaluated_by"
    REVIEW ||--o| REVISION : "triggers"
    TASK ||--o{ REVISION : "tracks"
    PROJECT ||--o{ EVENT_RECORD : "append-only EventLog"
```

---

## 3. Контракты основных объектов (Python `dataclasses`, stdlib)

Все доменные контракты реализуются как неизменяемые `@dataclass(frozen=True, slots=True)` с валидацией типов и JSON-сериализуемости (аналогично стилю `spu_core`, с использованием `acp_core.validate_json_value` / `canonical_json` там, где уместно).

### 3.1 Перечисления

```python
class ExecutorType(str, Enum):
    AI_AGENT = "AI_AGENT"
    HUMAN = "HUMAN"
    TOOL = "TOOL"
    ACP_PRIMITIVE = "ACP_PRIMITIVE"
    EXTERNAL_SERVICE = "EXTERNAL_SERVICE"

class ExecutionMode(str, Enum):
    REAL = "REAL"
    SIMULATED = "SIMULATED"

class TaskStatus(str, Enum):
    PENDING = "PENDING"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    NEEDS_REVISION = "NEEDS_REVISION"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class VerificationKind(str, Enum):
    DETERMINISTIC = "DETERMINISTIC"   # численная / программная / ACP-проверка
    STRUCTURAL = "STRUCTURAL"         # схема, граф, полнота контракта, provenance
    LOGICAL_EXPERT = "LOGICAL_EXPERT" # логический/экспертный разбор AI или человека

class ReviewDecision(str, Enum):
    APPROVE = "APPROVE"
    NEEDS_REVISION = "NEEDS_REVISION"
    REJECT = "REJECT"

class FindingSeverity(str, Enum):
    INFO = "INFO"
    MAJOR = "MAJOR"
    BLOCKER = "BLOCKER"

class PlanChangeOpKind(str, Enum):
    ADD_TASK = "ADD_TASK"
    ADD_DEPENDENCY = "ADD_DEPENDENCY"
    REMOVE_DEPENDENCY = "REMOVE_DEPENDENCY"
    UPDATE_ACCEPTANCE_CRITERIA = "UPDATE_ACCEPTANCE_CRITERIA"
    CANCEL_PENDING_TASK = "CANCEL_PENDING_TASK"
```

### 3.2 Обязательные поля основных контрактов

```python
@dataclass(frozen=True, slots=True)
class ProjectLimits:
    max_steps: int = 50
    max_retries_per_task: int = 2
    max_revisions_per_task: int = 2
    timeout_sec_per_task: float = 30.0
    max_plan_versions: int = 10

@dataclass(frozen=True, slots=True)
class Project:
    project_id: str
    title: str
    objective: str
    status: str                  # DRAFT | ACTIVE | PAUSED | COMPLETED | FAILED | CANCELLED
    active_plan_version: int
    limits: ProjectLimits
    created_at: str              # ISO-8601 UTC
    metadata: Mapping[str, Any]

@dataclass(frozen=True, slots=True)
class TaskDependency:
    predecessor_task_id: str
    successor_task_id: str
    kind: str = "FINISH_TO_START"  # FINISH_TO_START | DATA_FLOW | VERIFICATION_GATE

@dataclass(frozen=True, slots=True)
class Task:
    task_id: str
    title: str
    objective: str
    required_role: str
    required_capabilities: tuple[str, ...]
    expected_artifact_name: str
    expected_artifact_type: str
    acceptance_criteria: tuple[str, ...]
    required_verifications: tuple[VerificationKind, ...]  # какие виды проверок обязательны
    requires_human_approval: bool = False
    status: TaskStatus = TaskStatus.PENDING
    metadata: Mapping[str, Any] = field(default_factory=dict)

@dataclass(frozen=True, slots=True)
class TaskPlan:
    project_id: str
    plan_version: int            # монотонно: 1, 2, 3...
    parent_version: int | None   # None для v1
    proposal_id: str | None      # ссылка на PlanChangeProposal для v >= 2
    tasks: tuple[Task, ...]
    dependencies: tuple[TaskDependency, ...]
    checksum_sha256: str         # SHA-256 от canonical JSON описаний задач (без runtime status) + dependencies
    created_at: str
    created_by: str

@dataclass(frozen=True, slots=True)
class Executor:
    executor_id: str
    display_name: str
    executor_type: ExecutorType
    execution_mode: ExecutionMode
    capabilities: tuple[str, ...]
    adapter_id: str
    available: bool = True
    metadata: Mapping[str, Any] = field(default_factory=dict)
```

| Пример исполнителя | `executor_type` | `execution_mode` |
| --- | --- | --- |
| Gemini (будущий провайдер) | `AI_AGENT` | `REAL` |
| Имитация математика (`M4`) | `AI_AGENT` | `SIMULATED` |
| ACP-блок (`spu.cpm_schedule`, `digital.workflow_check`, геометрический чекер) | `ACP_PRIMITIVE` | `REAL` |
| Python-скрипт проверки | `TOOL` | `REAL` |
| Человек-контролёр | `HUMAN` | `REAL` |

```python
@dataclass(frozen=True, slots=True)
class Assignment:
    assignment_id: str
    project_id: str
    task_id: str
    plan_version: int            # версия плана на момент назначения
    executor_id: str
    role_id: str
    attempt_number: int          # 1, 2, 3...
    assigned_by: str             # "coordinator" | "human.operator"
    reason: str
    assigned_at: str
    unassigned_at: str | None = None
    is_active: bool = True

@dataclass(frozen=True, slots=True)
class ArtifactProvenance:
    project_id: str
    plan_version: int
    task_id: str
    assignment_id: str
    executor_id: str
    executor_type: ExecutorType
    execution_mode: ExecutionMode
    role_id: str
    tool_ref: str | None         # напр., "spu.cpm_schedule@0.1.0" или None
    config_fingerprint: str | None  # из acp_core.ComputationReport, если был вызов ACP
    parent_artifact_ids: tuple[str, ...]
    created_at: str

@dataclass(frozen=True, slots=True)
class Artifact:
    artifact_id: str             # уникальный immutable ID
    name: str                    # логическое имя, напр. "geometric_model.json"
    artifact_type: str
    version: int                 # монотонно 1, 2, 3... в рамках (project_id, name)
    content: Mapping[str, Any]
    checksum_sha256: str
    provenance: ArtifactProvenance

@dataclass(frozen=True, slots=True)
class ReviewFinding:
    code: str
    severity: FindingSeverity
    message: str
    field_ref: str | None = None
    evidence_ref: str | None = None

@dataclass(frozen=True, slots=True)
class Review:
    review_id: str
    project_id: str
    task_id: str
    plan_version: int
    artifact_id: str
    reviewer_executor_id: str
    reviewer_type: ExecutorType
    reviewer_mode: ExecutionMode
    reviewer_role: str
    verification_kind: VerificationKind
    decision: ReviewDecision
    findings: tuple[ReviewFinding, ...]
    is_independent_executor: bool  # True, если reviewer_executor_id != author executor_id
    proof_scope_note: str          # напр. "numerical check only; not a general formal proof"
    created_at: str

@dataclass(frozen=True, slots=True)
class Revision:
    revision_id: str
    project_id: str
    task_id: str
    plan_version: int
    source_review_id: str
    target_artifact_id: str
    revision_number: int         # 1, 2...
    feedback: str
    status: str                  # OPEN | RESOLVED | SUPERSEDED
    resolved_by_artifact_id: str | None
    created_at: str

@dataclass(frozen=True, slots=True)
class PlanChangeOperation:
    op_kind: PlanChangeOpKind
    target_task_id: str
    payload: Mapping[str, Any]

@dataclass(frozen=True, slots=True)
class PlanChangeProposal:
    proposal_id: str
    project_id: str
    base_plan_version: int
    proposed_by: str
    reason: str
    operations: tuple[PlanChangeOperation, ...]
    status: str                  # runtime-статус предложения: PROPOSED | VALIDATED | APPROVED | APPLIED | REJECTED
    resulting_plan_version: int | None
    created_at: str

@dataclass(frozen=True, slots=True)
class EventRecord:               # Инфраструктурный EventLog
    event_id: str
    project_id: str
    task_id: str | None
    plan_version: int | None
    event_type: str              # TASK_STATE_CHANGED | ASSIGNMENT_CREATED | ARTIFACT_STORED | REVIEW_RECORDED | ...
    actor_id: str
    from_state: str | None
    to_state: str | None
    payload: Mapping[str, Any]
    created_at: str
```

---

## 4. Девять состояний FSM и допустимые переходы

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> ASSIGNED : зависимости COMPLETED + создан Assignment
    ASSIGNED --> IN_PROGRESS : adapter.execute() принят
    ASSIGNED --> PENDING : снятие / переназначение до старта
    IN_PROGRESS --> SUBMITTED : контракт артефакта OK (сохранён Artifact vN)
    IN_PROGRESS --> FAILED : ошибка / таймаут > max_retries_per_task
    SUBMITTED --> UNDER_REVIEW : запущена проверка (DETERMINISTIC / STRUCTURAL / LOGICAL_EXPERT)
    UNDER_REVIEW --> COMPLETED : все обязательные Review == APPROVE (+ HITL при флаге)
    UNDER_REVIEW --> NEEDS_REVISION : хотя бы один Review == NEEDS_REVISION (создан Revision)
    UNDER_REVIEW --> FAILED : Review == REJECT или revision_number > max_revisions_per_task
    NEEDS_REVISION --> ASSIGNED : новое Assignment (следующая попытка / версия артефакта)
    FAILED --> PENDING : явный сброс HumanController
    PENDING --> CANCELLED
    ASSIGNED --> CANCELLED
    IN_PROGRESS --> CANCELLED
    SUBMITTED --> CANCELLED
    UNDER_REVIEW --> CANCELLED
    NEEDS_REVISION --> CANCELLED
    COMPLETED --> [*]
    CANCELLED --> [*]
```

| Текущее состояние | Допустимые переходы | Условие / кто авторизует |
| --- | --- | --- |
| `PENDING` | `ASSIGNED`, `CANCELLED` | Все предшественники из `TaskPlan.dependencies` в `COMPLETED`; создан активный `Assignment`. |
| `ASSIGNED` | `IN_PROGRESS`, `PENDING`, `CANCELLED` | Адаптер подтвердил приём (`IN_PROGRESS`) либо человек/координатор снял назначение (`PENDING`). |
| `IN_PROGRESS` | `SUBMITTED`, `FAILED`, `CANCELLED` | При успехе артефакт прошёл базовую структурную валидацию и записан с `provenance`. Выход исполнителя **никогда** не переводит напрямую в `COMPLETED`. |
| `SUBMITTED` | `UNDER_REVIEW`, `CANCELLED` | Координатор инициирует все обязательные `required_verifications`. |
| `UNDER_REVIEW` | `COMPLETED`, `NEEDS_REVISION`, `FAILED`, `CANCELLED` | Переход в `COMPLETED` возможен **только** если: (1) для каждого обязательного вида из `required_verifications` есть `Review(APPROVE)` на актуальный `Artifact`; (2) соблюдено правило независимости; (3) при `requires_human_approval=True` есть подтверждение `HUMAN`. |
| `NEEDS_REVISION` | `ASSIGNED`, `CANCELLED` | Создана запись `Revision`; если `revision_number > max_revisions_per_task`, переход идёт в `FAILED` из `UNDER_REVIEW`. |
| `COMPLETED` | *(терминально для данной версии задачи)* | Разблокирует зависимые задачи. Повторное открытие этой же версии запрещено (при поздней ошибке создаётся новая задача/план). |
| `FAILED` | `PENDING`, `CANCELLED` | Может быть перезапущена **только** явным решением `HumanController`. |
| `CANCELLED` | *(терминально)* | Отмена человеком или политикой проекта. |

---

## 5. Интерфейс `StateStore`

Интерфейс определяется в `spu_agentic/store/protocol.py` в **M2** (реализации `InMemoryStore` и `SqliteStateStore` — в **M3**). Все операции записи логируют соответствующий `EventRecord` в `EventLog`.

```python
class StateStore(Protocol):
    # Projects
    def save_project(self, project: Project) -> None: ...
    def get_project(self, project_id: str) -> Project | None: ...

    # TaskPlans (immutable versions)
    def save_plan(self, plan: TaskPlan) -> None: ...
    def get_plan(self, project_id: str, plan_version: int) -> TaskPlan | None: ...
    def get_active_plan(self, project_id: str) -> TaskPlan | None: ...
    def list_plans(self, project_id: str) -> tuple[TaskPlan, ...]: ...

    # Task runtime status (scoped to project_id + task_id)
    def update_task_status(
        self, project_id: str, task_id: str, status: TaskStatus, event: EventRecord
    ) -> None: ...
    def get_task_status(self, project_id: str, task_id: str) -> TaskStatus | None: ...

    # Assignments (append-only history, max 1 active per task)
    def add_assignment(self, assignment: Assignment) -> None: ...
    def close_assignment(self, assignment_id: str, unassigned_at: str) -> None: ...
    def list_assignments(self, project_id: str, task_id: str | None = None) -> tuple[Assignment, ...]: ...

    # Artifacts (immutable, append-only)
    def save_artifact(self, artifact: Artifact) -> None: ...
    def get_artifact(self, artifact_id: str) -> Artifact | None: ...
    def list_artifacts(self, project_id: str, name: str | None = None) -> tuple[Artifact, ...]: ...

    # Reviews & Revisions (append-only / status update on Revision only)
    def save_review(self, review: Review) -> None: ...
    def list_reviews(self, project_id: str, artifact_id: str | None = None) -> tuple[Review, ...]: ...
    def save_revision(self, revision: Revision) -> None: ...
    def resolve_revision(self, revision_id: str, resolved_by_artifact_id: str) -> None: ...
    def list_revisions(self, project_id: str, task_id: str | None = None) -> tuple[Revision, ...]: ...

    # PlanChangeProposals (contract stored from M2+)
    def save_proposal(self, proposal: PlanChangeProposal) -> None: ...
    def list_proposals(self, project_id: str) -> tuple[PlanChangeProposal, ...]: ...

    # Infrastructure EventLog (append-only)
    def append_event(self, event: EventRecord) -> None: ...
    def list_events(self, project_id: str) -> tuple[EventRecord, ...]: ...

    # Export for reproducible inspection
    def export_project_snapshot(self, project_id: str) -> dict[str, Any]: ...
```

---

## 6. Архитектура `ExecutorAdapter`

Один унифицированный протокол скрывает способ вызова исполнителя, сохраняя честную маркировку `executor_type` и `execution_mode`:

```python
@dataclass(frozen=True, slots=True)
class ExecutionContext:
    project: Project
    plan_version: int
    task: Task
    assignment: Assignment
    input_artifacts: tuple[Artifact, ...]
    open_revisions: tuple[Revision, ...]   # замечания при повторной попытке
    timeout_sec: float

@dataclass(frozen=True, slots=True)
class ExecutionResult:
    ok: bool
    artifact_name: str
    artifact_type: str
    content: Mapping[str, Any]
    tool_ref: str | None = None
    config_fingerprint: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    # Без прямой записи статуса Task — только данные для валидации и ArtifactRegistry

class ExecutorAdapter(Protocol):
    @property
    def adapter_id(self) -> str: ...
    @property
    def executor_type(self) -> ExecutorType: ...
    @property
    def execution_mode(self) -> ExecutionMode: ...

    def execute(self, ctx: ExecutionContext) -> ExecutionResult: ...
```

**Планируемые реализации адаптеров:**
1. **`SimulatedAgentAdapter`** (`AI_AGENT`, `SIMULATED`) — M3/M4: детерминированные сценарные роли для `GEOM-RESEARCH-001` (включая режим намеренной ошибки для проверки `Review → Revision`).
2. **`AcpPrimitiveAdapter`** (`ACP_PRIMITIVE`, `REAL`) — M3/M4: вызывает зарегистрированный примитив через `spu_core.SpuExecutor.execute()` → `acp_core.safe_invoke()`, пробрасывает `config_fingerprint` и `ComputationReport`.
3. **`PythonToolAdapter`** (`TOOL`, `REAL`) — M3/M4: ограниченный allowlist детерминированных функций (например, проверка численных формул геометрии с фиксированным допуском).
4. **`HumanCheckpointAdapter`** (`HUMAN`, `REAL`) — M3/M5: возвращает сигнал ожидания решения оператора без имитации ответа человека.
5. **`ServerLlmAdapter`** (`AI_AGENT`, `REAL`) — *вне обязательного объёма M4*: подключается позже через серверный HTTP-маршрут (секрет `GEMINI_API_KEY` остаётся строго на стороне сервера; ядро `spu_agentic` не импортирует LLM-SDK напрямую).

---

## 7. Правила создания, проверки и версионирования `Artifact`

1. **Иммутабельность:** `Artifact` после сохранения в `StateStore` не редактируется и не удаляется.
2. **Монотонная версионность:** в пределах `(project_id, name)` поле `version` растёт строго `1 → 2 → 3…`; новая попытка после `Revision` создаёт новую версию и **обязана** указать предыдущую в `provenance.parent_artifact_ids`.
3. **Контрольная сумма:** `checksum_sha256` вычисляется от `acp_core.canonical_json(content)`.
4. **Обязательный provenance:** нельзя сохранить `Artifact` без `project_id`, `plan_version`, `task_id`, `assignment_id`, `executor_id`, `executor_type`, `execution_mode`, `role_id`, `created_at` (и `config_fingerprint`, если использовался ACP-блок).
5. **Разделение видов проверки (`VerificationKind`):**
   - `STRUCTURAL` — схема JSON, наличие полей, ссылки на существующие `parent_artifact_ids`, корректный provenance.
   - `DETERMINISTIC` — воспроизводимые численные или графовые проверки (`ACP_PRIMITIVE` / `TOOL`, например $|r_{out}^2 - s^2/2| < 10^{-9}$ или `digital.workflow_check`). **Важно:** успешная `DETERMINISTIC`-проверка доказывает корректность в проверенных точках/модели, но **не** доказывает логическую истинность общего математического утверждения (`proof_scope_note` обязателен!).
   - `LOGICAL_EXPERT` — смысловой, логический или доказательный разбор независимым `AI_AGENT` или `HUMAN`.
6. **Независимость проверки:** при `is_independent_executor == False` (`reviewer_executor_id == artifact.provenance.executor_id`) такой `Review` **не** считается независимой приёмкой для реального AI-режима. Для одноагентных симуляций с переключением ролей допустим только явный флаг политики проекта с обязательной записью `is_independent_executor=False` (прозрачно видно в отчёте).
7. **Прозрачность доработки:** новая версия `Artifact` закрывает `Revision` только после успешного нового `Review(APPROVE)`; старая версия остаётся доступной для аудита и сравнения `v1 vs v2`.

---

## 8. Модель `Assignment` и переназначения исполнителей

- В любой момент времени у одной задачи может быть **не более одного** активного `Assignment` (`is_active=True`).
- Подбор исполнителя выполняется по жёсткому фильтру:
  1. `executor.available == True`;
  2. все `task.required_capabilities` присутствуют в `executor.capabilities`;
  3. для задач проверки — `executor.executor_id != author_assignment.executor_id` (если не включён явный одноагентный тестовый режим).
- **Процедура переназначения** (при недоступности, ошибке, лимите или решении человека):
  1. текущий `Assignment` закрывается (`is_active=False`, проставляется `unassigned_at`);
  2. пишется `EventRecord(ASSIGNMENT_CLOSED)`;
  3. создаётся новый `Assignment` с `attempt_number + 1`, `plan_version`, новым `executor_id` и `reason`;
  4. `TaskPlan` и предыдущие `Artifact`/`Review`/`Revision` **не изменяются**.

---

## 9. Границы интеграции с `ACP Core 2.0` и `SPU Core 0.2.0`

| Существующий модуль | Реальное API (проверено в коде) | Как использует `spu_agentic` |
| --- | --- | --- |
| `acp-core` (`2.0.0`) | `safe_invoke()`, `ComputationReport`, `Status`, `canonical_json()`, `validate_json_value()` | Проверка JSON-значений, канонические SHA-256 хеши и запуск детерминированных блоков через `SpuExecutor`. **Без изменений.** |
| `spu/spu-core` (`0.2.0`) | `StructureModel`, `StructureElement`, `StructureRelationship`, `ParameterSpec`, `ConstraintSpec`, `SpuExecutor`, `SpuExecutionResult`, `validate_generic_structure()` | Тонкий адаптер `spu_agentic/bridge/spu_bridge.py`: проецирует `TaskPlan` → `StructureModel(structure_type="workflow_graph")`, запускает `SpuExecutor.execute()` для `ACP_PRIMITIVE`. **Без изменений.** |
| `spu/spu-structural-dag` (`0.2.0`) | `DirectedGraphAdapter`, `EntityRelationAdapter` | **Важная оговорка:** `DirectedGraphAdapter` объявляет capability `external_references_checked_by_primitive`, что отключает проверку висячих ссылок в `SpuExecutor.validate_task()`. Поэтому `spu_agentic` **всегда** проверяет висячие зависимости и циклы **сам** (Kahn/DFS) в `PlanValidator`. **Без изменений.** |
| `spu/spu-examples/*` | `digital.workflow_check`, `spu.cpm_schedule`, `simple.structure_summary`, `custom.attribute_audit` | Подключаются как готовые `ACP_PRIMITIVE` через `AcpPrimitiveAdapter`. **Без изменений.** |
| `acp-spu/` (`0.1.0`) | Legacy CPM для `/api/spu/evaluate` | **Не импортируется** из `spu_agentic`. **Без изменений.** |

---

## 10. Тестируемые инварианты (для M2 и M3)

| ID | Инвариант | Этап проверки | Как проверяется тестом |
| --- | --- | --- | --- |
| **I1** | **Изоляция ядра:** `spu/spu-core/` и `acp-core/` не содержат импортов `spu_agentic` и не изменены по SHA-256 | M2 + M3 | Сверка контрольных сумм с `docs/SPU_020_BASELINE_MANIFEST.md` + grep-тест |
| **I2** | **Целостность `TaskPlan`:** пустые/дублирующиеся ID, висячие ссылки и направленные циклы отклоняются при создании/валидации плана | M2 | Негативные юнит-тесты `PlanValidator` |
| **I3** | **Ортогональность `ExecutorType` × `ExecutionMode`:** недопустимые комбинации типов невозможны, а `SIMULATED` никогда не маркируется как `REAL` | M2 | Тесты создания `Executor` и проброса полей в `ArtifactProvenance` |
| **I4** | **Неизменность `TaskPlan` при переназначении:** смена исполнителя закрывает старый `Assignment`, создаёт новый и не меняет `checksum_sha256` плана | M3 | Тест переназначения + сравнение `plan.checksum_sha256` |
| **I5** | **Выполнение ≠ приёмка:** прямой переход `IN_PROGRESS → COMPLETED` запрещён; переход `UNDER_REVIEW → COMPLETED` требует `APPROVE` по всем `required_verifications` | M3 | Негативные тесты FSM |
| **I6** | **Запрет самоподтверждения:** при строгой политике `Review` с `reviewer_executor_id == author_executor_id` не переводит задачу в `COMPLETED` | M3 | Негативный тест `VerificationManager` |
| **I7** | **Append-only история артефактов и проверок:** `v1` сохраняется при создании `v2`; `v2.provenance.parent_artifact_ids` содержит `v1.artifact_id` | M3 | Тест цикла `Review(NEEDS_REVISION) → Revision → Artifact v2` |
| **I8** | **Граница доказательности:** `Review` с `verification_kind=DETERMINISTIC` обязан иметь непустой `proof_scope_note` и не может снимать требование `LOGICAL_EXPERT`, если оно задано в `Task.required_verifications` | M2 (контракт) + M3 (приёмка) | Тест контракта `Review` и тест `VerificationManager` |
| **I9** | **Необратимость `COMPLETED`:** попытка перевести `COMPLETED` в любое другое состояние отклоняется ошибкой FSM | M3 | Негативный тест FSM |
| **I10** | **Аудит `EventLog` и лимиты:** каждый переход FSM пишет `EventRecord`; превышение `max_revisions_per_task` / `max_retries_per_task` переводит задачу в `FAILED` | M3 | Тесты координатора и `StateStore` |
| **I11** | **Экспорт `PlanChangeProposal`:** схема атомарных операций сериализуется в канонический JSON без потерь; `base_plan_version` и `parent_version` проверяются на корректность | M2 | Юнит-тесты контракта M2 |

---

## 11. Состав работ M2 и критерии завершения

### Объём M2 — Core Contracts (`spu/spu-agentic/`)
*(Выполняется **только после независимой проверки и явного утверждения** владельцем проекта. На текущий момент M2 **не утверждён** и **не начат**.)*

1. Создать каркас пакета `spu/spu-agentic/pyproject.toml` и `src/spu_agentic/`.
2. **`contracts/`:** перечисления (`ExecutorType`, `ExecutionMode`, `TaskStatus`, `VerificationKind`, `ReviewDecision`, `FindingSeverity`, `PlanChangeOpKind`) и неизменяемые `dataclasses` для 8 основных сущностей + `ArtifactProvenance`, `PlanChangeProposal`/`PlanChangeOperation`, `EventRecord`, `ProjectLimits`.
3. **`validation/`:** чистый `PlanValidator` (уникальность ID, висячие ссылки, детерминированный детектор циклов Kahn/DFS, валидация `TaskPlan.checksum_sha256` и базовой схемы `PlanChangeProposal`).
4. **`store/protocol.py`:** формальный интерфейс `StateStore` (без реализации SQLite — она идёт в M3).
5. **`adapters/protocol.py`:** формальные контракты `ExecutionContext`, `ExecutionResult`, `ExecutorAdapter`.
6. **`bridge/spu_bridge.py`:** функция проекции `task_plan_to_structure_model(plan) -> spu_core.StructureModel` (без изменения `spu_core`).
7. **`tests/`:** модульные тесты `unittest` для всех контрактов, сериализации JSON, `PlanValidator` (включая циклы и висячие ссылки), ортогональности `ExecutorType`/`ExecutionMode`, `ArtifactProvenance` и проекции на `SPU Core`.

*(Движок FSM, `InMemoryStore`, `SqliteStateStore`, `Coordinator`, `VerificationManager`, `HumanController` и адаптеры исполнителей относятся к **M3**; `GEOM-RESEARCH-001` и сравнительные эксперименты **A vs B** — к **M4**; UI — к **M5**; обновление корневых документов — к **M6**.)*

### Критерии завершения M2
1. Пакет `spu/spu-agentic/` создан с чистыми stdlib-контрактами (без `pydantic`/`pytest` и без внешних LLM-SDK).
2. Все контракты 8 сущностей, `PlanChangeProposal`, `EventRecord`, `StateStore` и `ExecutorAdapter` покрыты тестами `unittest` (включая негативные проверки I2, I3, I8, I11).
3. Проекция `TaskPlan → StructureModel` успешно проходит `spu_core.validate_generic_structure()` и `digital.workflow_check`.
4. Существующие наборы тестов остаются зелёными: `acp-core` (`20/20`), `spu/tests` (`12/12`), `acp-spu` (`15/15`), и SHA-256 checksums `acp-core/` и `spu/spu-core/` совпадают с `docs/SPU_020_BASELINE_MANIFEST.md`.
5. Исходный код `acp-core/`, `spu/spu-core/`, `server.ts`, `src/` и устаревшие корневые документы не изменены.
