# Agentic SPU — M2 Correction Proposal (`AUDIT-001`…`AUDIT-014`)

- **Статус документа:** `PROPOSED / FOR OWNER APPROVAL` (**поправки ещё НЕ внесены** в исходные спецификации; реализация M2 **НЕ начата**)
- **Основание:** `docs/05_VERIFICATION/AGENTIC_SPU_M2_INDEPENDENT_AUDIT.md` + замечания независимого ревьюера
- **Принцип минимальности:** базовая архитектура (**8 основных сущностей**, **9 состояний FSM**, отдельный **`EventLog`**, **`ExecutorType × ExecutionMode`**, **`VerificationKind`**, Python stdlib + SQLite) **не перепроектируется**. Предлагаются только точечные контрактные и документационные поправки.
- **Границы:** исходные файлы проекта, `acp-core/` (`2.0.0`), `spu/spu-core/` (`0.2.0`) и runtime **не изменяются** до отдельного решения владельца проекта.

---

## 1. Сводная матрица приоритетов и решений

| ID | Приоритет для M2 | Затрагиваемые файлы | Решение (кратко) |
| :--- | :---: | :--- | :--- |
| **AUDIT-001** | **P0 — до M2** | `M2 Baseline`, `EXECUTION_MODEL`, `GEOM-RESEARCH-001`, `README` | Вариант **A**: все проверки (`STRUCTURAL`, `DETERMINISTIC`/ACP, `LOGICAL_EXPERT`) выполняются внутри `UNDER_REVIEW` **самой задачи** до `COMPLETED`. |
| **AUDIT-002** | **P0 — до M2** | `M2 Baseline` §4, `EXECUTION_MODEL` §1, §3 | Чётко развести **retry при сбое выполнения**, **переназначение** (без расхода retry-лимита) и **ручной перезапуск `FAILED → PENDING`** (`HumanController`). |
| **AUDIT-003** | **P0 — до M2** | `M2 Baseline` §2.1, §3.2, §5; `CONTRACT` §2 | Убрать `status` из `Task` внутри неизменяемого `TaskPlan`; ввести `TaskRuntimeState` / `(project_id, plan_version, task_id)` + `expected_from_state` в `StateStore`. |
| **AUDIT-004** | **P0 — до M2** | `M2 Baseline` §5; `CONTRACT` §2 | Дополнить `StateStore` (`Executor`, `get_active_assignment`, `update_project_state`, `supersede_revision`, `update_proposal_status`), транзакционность `(mutation + EventRecord)` и `UNIQUE`-ключи. |
| **AUDIT-005** | **P0 — до M2** | `M2 Baseline` §3.2, §4, §7; `EXECUTION_MODEL` §2 | Требовать `review.artifact_id == current_artifact_id` и совпадение `plan_version`; вычислять/проверять `is_independent_executor` в контракте; фиксировать `reviewer_adapter_id`. |
| **AUDIT-006** | **P0 — до M2** | `M2 Baseline` §9; `CONTRACT` §3; `ARCHITECTURE` §4 | **`PlanValidator` — единственный авторитет ацикличности DAG**; исправить описание `EntityRelationAdapter` (`workflow_graph`) vs `DirectedGraphAdapter` (`dag`) и ограничения `digital.workflow_check`. |
| **AUDIT-007** | **P1 — в M2** | `M2 Baseline` §6 | Валидация совпадения `Executor` ↔ `ExecutorAdapter` (`adapter_id`, `executor_type`, `execution_mode`), проверка `artifact_name/type`, таблица маппинга `acp_core.Status`. |
| **AUDIT-008** | **P1 — в M2** | `M2 Baseline` §3.2; `CONTRACT` §2 | `_freeze_mapping` (`validate_json_value` + `MappingProxyType`) для всех `Mapping`-полей; точный состав и сортировка полей `TaskPlan.checksum_sha256`. |
| **AUDIT-009** | **P1 — в M2** | `M2 Baseline` §2.2, §3.1, §3.2; `CONTRACT` §1–§2 | `Enum` для `ProjectStatus`, `DependencyKind`, `RevisionStatus`, `PlanChangeProposalStatus`; схема `PlanChangeProposal` явно помечена как schema-only для M2. |
| **AUDIT-010** | **P1 — правило M3** | `M2 Baseline` §4, §8; `EXECUTION_MODEL` §1, §3 | Закрывать активный `Assignment` на `COMPLETED`/`FAILED`/`CANCELLED`; игнорировать+логировать late completion после `CANCELLED`; макс. 1 `OPEN` `Revision` на `(task_id, target_artifact_id)`. |
| **AUDIT-011** | **P1 — в M2** | `M2 Baseline` §3.2, §7; `CONTRACT` §2 | Разделить `input_artifact_ids` и `previous_artifact_id: str | None` в `ArtifactProvenance`; явно указать, что `config_fingerprint=None` допустим при `config=None`. |
| **AUDIT-012** | **P2 — в M2** | `M2 Baseline` §3, §5 | `to_dict()` явно сериализует `enum.value`; добавить `schema_version` в `export_project_snapshot()`. |
| **AUDIT-013** | **P2 — заметка M3** | `M2 Baseline` §6 | Оговорить кооперативную/subprocess/HTTP-природу `timeout_sec` в stdlib Python (без обещаний принудительной остановки произвольного потока). |
| **AUDIT-014** | **P2 — gate M2** | `PROJECT_STATUS`, `M2 Baseline` §11 | Обязательный прогон SHA-256 сверки с `SPU_020_BASELINE_MANIFEST.md` и существующих тестов при приёмке M2. |

---

## 2. Точные предлагаемые изменения (`P0` — до старта M2)

### AUDIT-001 — Разрешение конфликта `I9` и `GEOM-RESEARCH-001` (Вариант A для MVP)

- **Архитектурное решение:** для MVP принимается **Вариант A**. Обязательные проверки задачи (`STRUCTURAL`, `DETERMINISTIC`/ACP и `LOGICAL_EXPERT`) выполняются внутри фазы **`UNDER_REVIEW` самой задачи**, **до** её перехода в необратимый `COMPLETED`. Внешняя задача DAG не должна зависеть от непроверенного результата и откатывать `COMPLETED` назад. Если ошибка всё же обнаружена *после* `COMPLETED` (в downstream-задаче), исправление оформляется только **новой задачей** в `TaskPlan v(k+1)` (Уровень B), а не мутацией `COMPLETED`-задачи (**I9** сохраняется без исключений).
- **Правило `Review.task_id`:** `Review.task_id` **всегда** равен `task_id` проверяемой задачи (той же задачи, которая создала `artifact_id`).
- **Предлагаемая правка в `docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md` (§2–§3) и диаграмме `README.md` (§8):**
  - *Было:* `T2_MATH` (`STRUCTURAL, DETERMINISTIC`) → `T3_ACP_CHECK` (отдельная задача) → `T4_REVIEW` (отдельная задача) → откат `T2_MATH` в `NEEDS_REVISION`.
  - *Станет (4 задачи вместо 5, без нарушения `I9`):*

| Task ID | Задача | Зависимости | `required_verifications` (внутри `UNDER_REVIEW` самой задачи!) | Выходной артефакт |
| :--- | :--- | :--- | :--- | :--- |
| `T1_GEOM` | Задать вершины квадрата, центр $(0,0)$, $r_{in}$, $r_{out}$ и допущения | — | `STRUCTURAL` | `geometric_model.json` |
| `T2_MATH` | Вывести формулы $r_{in}=s/2$, $r_{out}=s\sqrt{2}/2$, площади и гипотезу для $n$-угольника | `T1_GEOM` | `STRUCTURAL`, `DETERMINISTIC` *(ACP/TOOL чекер формул)*, `LOGICAL_EXPERT` *(независимый `exec.reviewer != exec.mathematician`)* | `math_hypotheses.json` *(+ `Review`-отчёты проверки на каждую версию `v1`, `v2`)* |
| `T3_AUDIT` | Итоговый эпистемический аудит пакета (сводка фактов, выводов, гипотез, `proof_scope_note`) | `T1_GEOM`, `T2_MATH` | `STRUCTURAL`, `LOGICAL_EXPERT` | `verification_report.json` |
| `T4_SYNTH` | Финальный отчёт (`verified_facts`, `mathematical_derivations`, `hypotheses`, `unresolved_questions`, `detected_contradictions`) | `T3_AUDIT` | `STRUCTURAL` *(+ независимый гейт `HUMAN` при `requires_human_approval=True`)* | `final_research_report.json` |

  - *Цикл ошибки (сценарий 2):* `T2_MATH` создаёт `math_hypotheses.json v1` ($S_{out}=\pi s^2$) → `IN_PROGRESS → SUBMITTED → UNDER_REVIEW` → `DETERMINISTIC`-проверка (чекер формул, `TOOL`/`ACP_PRIMITIVE`, `REAL`) фиксирует невязку → создаётся `Review(NEEDS_REVISION, task_id="T2_MATH", artifact_id=v1)` и `Revision #1` → `T2_MATH` переходит `UNDER_REVIEW → NEEDS_REVISION → ASSIGNED → IN_PROGRESS` → выпускает `v2` → свежие `STRUCTURAL` + `DETERMINISTIC` + `LOGICAL_EXPERT` `Review(APPROVE)` на `v2` → **`T2_MATH` впервые переходит в `COMPLETED`**. **Инвариант `I9` не нарушен.**
  - *Опционально:* `digital.workflow_check` (`ACP_PRIMITIVE`, `REAL`) вызывается как детерминированная проверка **графа `TaskPlan`** перед стартом проекта (не внутри цикла `T2_MATH`).

---

### AUDIT-002 — Явный контракт retry, переназначения и ручного перезапуска

Разводим **три независимых сценария** (не смешивая их в одном переходе):

| Сценарий | Состояние (от → к) | Расходует счётчик? | Что происходит с `Assignment` | Кто авторизует |
| :--- | :--- | :--- | :--- | :--- |
| **1. Технический сбой выполнения (retry)** | `IN_PROGRESS → ASSIGNED` *(если тот же исполнитель)* или `IN_PROGRESS → PENDING` *(если нужен новый подбор)* | **Да:** `retry_count += 1` (допустимо пока `retry_count < max_retries_per_task`; если `retry_count >= max_retries_per_task` → **`IN_PROGRESS → FAILED`**) | Текущий `Assignment` закрывается (`close_reason="RETRY_AFTER_FAILURE"`); для новой попытки создаётся новый `Assignment` с `attempt_number + 1` | `Coordinator` |
| **2. Переназначение (reassignment)** | `ASSIGNED → PENDING → ASSIGNED` *(до старта выполнения)* | **Нет:** `retry_count` и `revision_count` **не** увеличиваются | Текущий `Assignment` закрывается (`close_reason="REASSIGNED"`); создаётся новый `Assignment` с `attempt_number + 1` и новым `executor_id` | `Coordinator` или `HumanController` |
| **3. Ручной перезапуск после исчерпания лимита** | `FAILED → PENDING` | **Не стирает историю:** счётчик попыток (`attempt_number`) продолжает расти монотонно; `HumanController` выдаёт новый бюджет раунда (`restart_epoch += 1` или `+N` к `retry_budget`, т. е. `retries_in_current_epoch = 0`, сохраняя `total_retries` в `EventLog`) | Старый `Assignment` уже закрыт при переходе в `FAILED`; новый `Assignment` создаётся после перехода в `ASSIGNED` | **Только** `HumanController` |

- **Отдельно о ревизиях качества:** переход `UNDER_REVIEW → NEEDS_REVISION` увеличивает `revision_count` (НЕ `retry_count`). При `revision_count > max_revisions_per_task` переход идёт в `UNDER_REVIEW → FAILED`.
- **Поля в `TaskRuntimeState` (см. `AUDIT-003`):** `status`, `retry_count`, `revision_count`, `restart_epoch`, `last_artifact_id`, `state_version` (оптимистичная блокировка).
- **Примечание:** новых состояний FSM не добавляется — остаются те же **9 состояний**.

---

### AUDIT-003 — Устранение двойного источника истины (`Task.status` vs `StateStore`)

- **Предлагаемая правка в `M2 Baseline` §2.1, §3.2, §5 и `CONTRACT` §2:**
  1. **Удалить поле `status: TaskStatus`** из dataclass `Task` (внутри иммутабельного `TaskPlan`). `Task` описывает только *определение* работы (immutable spec).
  2. Ввести лёгкую запись состояния исполнения в контракте хранилища (не новая бизнес-сущность, а runtime-проекция `StateStore` — как `EventRecord`):
     ```python
     @dataclass(frozen=True, slots=True)
     class TaskRuntimeState:
         project_id: str
         plan_version: int
         task_id: str
         status: TaskStatus
         retry_count: int = 0
         revision_count: int = 0
         restart_epoch: int = 0
         last_artifact_id: str | None = None
         state_version: int = 0       # монотонный счётчик для optimistic concurrency
         updated_at: str = ""
     ```
  3. Обновить сигнатуры `StateStore`:
     ```python
     def update_task_state(
         self,
         project_id: str,
         plan_version: int,
         task_id: str,
         *,
         expected_from_state: TaskStatus,
         expected_state_version: int,
         new_state: TaskRuntimeState,
         event: EventRecord,
         close_active_assignment_at: str | None = None,
     ) -> None: ...

     def get_task_state(
         self, project_id: str, plan_version: int, task_id: str
     ) -> TaskRuntimeState | None: ...
     ```
  4. **Результат:** `TaskPlan.checksum_sha256` полностью независим от runtime-состояния; прочитать «устаревший `task.status == PENDING`» невозможно; статусы `v1` и `v2` строго разделены по `plan_version`; гонки отсекаются по `expected_from_state` + `expected_state_version`.

---

### AUDIT-004 — Минимальное дополнение `StateStore` Protocol и контракт атомарности с `EventLog`

- **Добавить в `StateStore` (`M2 Baseline` §5):**
  - `update_project_state(project_id, status, active_plan_version, event) -> None`
  - `save_executor(executor: Executor, event: EventRecord) -> None`
  - `get_executor(executor_id: str) -> Executor | None`
  - `list_executors(available_only: bool = False) -> tuple[Executor, ...]`
  - `get_active_assignment(project_id: str, task_id: str) -> Assignment | None`
  - `supersede_revision(revision_id: str, reason: str, event: EventRecord) -> None`
  - `update_proposal_status(proposal_id: str, status: PlanChangeProposalStatus, event: EventRecord, *, resulting_plan_version: int | None = None, decided_by: str | None = None, decided_at: str | None = None) -> None`
- **Единое правило `EventLog`:** каждая мутирующая операция `StateStore` принимает явный `event: EventRecord` (создаётся вызывающим слоем с известным `actor_id` и уникальным `event_id`).
- **Атомарность и ограничения (требования к реализациям M3 `InMemoryStore` и `SqliteStateStore`):**
  1. В SQLite каждая мутирующая операция выполняется в **одной** транзакции `BEGIN IMMEDIATE`: изменение таблицы сущности + `INSERT INTO event_log`. При любой ошибке — полный `ROLLBACK`.
  2. **Обязательные `UNIQUE`-ограничения:**
     - `event_log(event_id)` (при повторной вставке того же `event_id` — ошибка `DuplicateEventError` для явной идемпотентности);
     - `task_plans(project_id, plan_version)`;
     - `task_states(project_id, plan_version, task_id)`;
     - `artifacts(project_id, name, version)`;
     - `revisions(project_id, task_id, revision_number)`;
     - частичный уникальный индекс `assignments(project_id, task_id) WHERE is_active = 1`;
     - частичный уникальный индекс `revisions(project_id, task_id, target_artifact_id) WHERE status = 'OPEN'` (закрывает дублирование из `AUDIT-010`).

---

### AUDIT-005 — Актуальность `Review` и вычисляемая независимость

- **Предлагаемая правка в `M2 Baseline` §3.2 (`Review`), §4, §7 и `EXECUTION_MODEL` §2:**
  1. **Правило актуальности для `UNDER_REVIEW → COMPLETED`:** засчитываются **только** `Review`, у которых одновременно:
     - `review.task_id == task_id`
     - `review.plan_version == active_plan_version`
     - `review.artifact_id == task_state.last_artifact_id`
     При выпуске `Artifact v2` **все** виды проверок из `task.required_verifications` выполняются заново для `v2` (старые `APPROVE` от `v1` не переносятся).
  2. **Вычисляемая независимость:** `is_independent_executor` не доверяется как произвольный `bool` от вызывающего кода. Добавить фабричную проверку (в M3 `VerificationManager`) и/или явную валидацию:
     - `is_independent_executor == (review.reviewer_executor_id != author_artifact.provenance.executor_id)`.
     - При нарушении равенства — `ValueError` / отклонение контракта.
  3. **Прозрачность уровня независимости:** добавить опциональные поля в `Review`:
     - `reviewer_adapter_id: str | None = None`
     - `independence_level: IndependenceLevel` (`SELF | DIFFERENT_EXECUTOR_ID | DIFFERENT_ADAPTER | HUMAN`) — простая честная маркировка без сложной криптографической аттестации.

---

### AUDIT-006 — Коррекция §9 `M2 Baseline` под реальный код `SPU Core` и `PlanValidator`

- **Архитектурное решение:** **`PlanValidator` в `spu-agentic` является единственным авторитетом целостности `TaskPlan`** (непустой план, уникальность ID задач и рёбер, отсутствие самопетель, висячих ссылок и направленных циклов через алгоритм Кана/DFS, проверка `checksum_sha256`). **`digital.workflow_check` НЕ используется как валидатор DAG** — это только дополнительный структурный smoke-check наличия входных и выходных узлов.
- **Точная замена таблицы §9 `M2 Baseline` (строка `spu/spu-structural-dag`) и `CONTRACT` §3:**
  - *`structure_type="workflow_graph"`* → `SpuExecutor` выбирает **`EntityRelationAdapter`** (`supported_structure_types=("entity_relation", "generic_structure", "workflow_graph")`), у которого **нет** `external_references_checked_by_primitive` и **нет** проверки ацикличности (проверяет только базовую валидность в `validate_generic_structure()`).
  - *`structure_type="dag"` или `"directed_graph"`* → `SpuExecutor` выбирает **`DirectedGraphAdapter`**, у которого **включена** capability `external_references_checked_by_primitive`, что **отключает** проверку висячих ссылок в `SpuExecutor.validate_task()`.
  - *`digital.workflow_check`* (`spu_simple/block.py`) проверяет **только** `in_deg == 0` и `out_deg == 0` — **не** обнаруживает циклы!
  - *Пустой план:* `validate_generic_structure()` возвращает `EMPTY_STRUCTURE` при `len(elements) == 0`; `PlanValidator` также отклоняет пустой `TaskPlan`.
  - **Выбор для `spu_bridge.py`:** проецировать `TaskPlan` в `structure_type="dag"` для совместимости с `DirectedGraphAdapter` **только после** прохождения `PlanValidator` (или в `"workflow_graph"` → `EntityRelationAdapter`, явно документируя оба варианта в одном месте).

---

## 3. Точные предлагаемые изменения (`P1` и `P2` — укрепление контрактов)

### AUDIT-007 — `Executor` ↔ `ExecutorAdapter` и маппинг `acp_core.Status`
- **Правка в `M2 Baseline` §6:**
  1. Перед вызовом `adapter.execute(ctx)` `Coordinator` обязан проверить:
     - `executor.adapter_id == adapter.adapter_id`
     - `executor.executor_type == adapter.executor_type`
     - `executor.execution_mode == adapter.execution_mode`
  2. После вызова проверить `result.artifact_name == task.expected_artifact_name` и `result.artifact_type == task.expected_artifact_type` (иначе `ExecutionResult` отклоняется как контрактная ошибка).
  3. **Маппинг `acp_core.Status` в `AcpPrimitiveAdapter`:**
     - `Status.OK` → `ExecutionResult(ok=True)` → `Review(APPROVE)` (для `DETERMINISTIC`-проверки);
     - `Status.DEGRADED` → `ExecutionResult(ok=True)` с диагностикой → по политике задачи `APPROVE` с `FindingSeverity.INFO/MAJOR` или `NEEDS_REVISION`;
     - `Status.VIOLATION` / `Status.INVALID_INPUT` (даже при `execution_outcome=COMPLETED`!) → `Review(NEEDS_REVISION)` с диагностиками из `ComputationReport.diagnostics`;
     - `Status.ERROR` → ошибка исполнения (`ExecutionResult(ok=False)` → retry/FAILED).

### AUDIT-008 — Deep immutability (`_freeze_mapping`) и точный `TaskPlan.checksum_sha256`
- **Правка в `M2 Baseline` §3 и §7:**
  1. Принять общий helper `_freeze_mapping(raw)` по образцу `spu/spu-core/src/spu_core/models/structure.py`: нормализация через `acp_core.validate_json_value()` (отвергает `NaN`/`±inf`, нестроковые ключи, `-0.0 → 0.0`) + обёртка `MappingProxyType` (рекурсивно замораживать вложенные `dict`/`list` в `Artifact.content`, `Task.metadata`, `Project.metadata`, `PlanChangeOperation.payload`).
  2. **Каноническая формула `TaskPlan.checksum_sha256`:**
     ```python
     # tasks отсортированы по task_id, dependencies отсортированы по (predecessor_task_id, successor_task_id, kind)
     # Поле status отсутствует в Task (см. AUDIT-003). В хеш входят ВСЕ поля определения Task
     # (включая metadata) + dependencies; НЕ входят created_at и created_by.
     canonical_payload = {
         "dependencies": [d.to_dict() for d in sorted(dependencies, key=...)],
         "tasks": [t.to_dict() for t in sorted(tasks, key=lambda t: t.task_id)],
     }
     checksum_sha256 = hashlib.sha256(canonical_json(canonical_payload).encode("utf-8")).hexdigest()
     ```

### AUDIT-009 — Типизированные `Enum` и границы `PlanChangeProposal`
- **Добавить 4 небольших `Enum(str, Enum)` в `M2 Baseline` §3.1:**
  - `ProjectStatus`: `DRAFT | ACTIVE | PAUSED | COMPLETED | FAILED | CANCELLED`
  - `DependencyKind`: `FINISH_TO_START | DATA_FLOW | VERIFICATION_GATE`
  - `RevisionStatus`: `OPEN | RESOLVED | SUPERSEDED`
  - `PlanChangeProposalStatus`: `PROPOSED | VALIDATED | APPROVED | APPLIED | REJECTED`
- **Опциональные поля решения для `PlanChangeProposal`:** `decided_by: str | None = None`, `decided_at: str | None = None`, `rejection_reason: str | None = None`.
- **Явная граница M2:** схема `payload` по каждому `PlanChangeOpKind` и политика изменения `IN_PROGRESS`/`UNDER_REVIEW`/`COMPLETED` задач **вынесены на Уровень B**; в M2 проверяется только сериализация и базовая валидация (`base_plan_version >= 1`, непустые `operations`, `target_task_id` не пустой).

### AUDIT-010 — Терминальное закрытие `Assignment`, late completion и уникальность `Revision`
- **Правила для M3-движка (зафиксировать в `M2 Baseline` §4, §8 и `EXECUTION_MODEL`):**
  1. При любом переходе в `COMPLETED`, `FAILED` или `CANCELLED` активный `Assignment` атомарно закрывается (`is_active=False`, `unassigned_at`).
  2. `ExecutionResult`, пришедший после перехода задачи в `CANCELLED` (или при несовпадении `assignment_id` с активным), **игнорируется для FSM** и записывается в `EventLog` как `LATE_RESULT_IGNORED`.
  3. Для одной пары `(task_id, target_artifact_id)` допускается не более одной записи `Revision(status=OPEN)` (индекс в `AUDIT-004`).

### AUDIT-011 — Разделение lineage версий и upstream-входов в `ArtifactProvenance`
- **Правка в `ArtifactProvenance` (`M2 Baseline` §3.2):**
  - Заменить одно поле `parent_artifact_ids: tuple[str, ...]` на два явных:
    - `input_artifact_ids: tuple[str, ...]` *(артефакты от других/upstream задач)*
    - `previous_artifact_id: str | None = None` *(предыдущая версия того же `(project_id, name)` при `version >= 2`; `None` при `version == 1`)*
  - Явно отметить: при вызове ACP-блока с `config=None` значение `config_fingerprint=None` является корректным (подтверждено `acp_core.compute_config_fingerprint`).
- **Выигрыш:** проверка **I7** сводится к тривиальному условию: `version == 1 ⇔ previous_artifact_id is None`, `version > 1 ⇒ previous_artifact_id == v(N-1).artifact_id`.

### AUDIT-012 — `enum.value` в `to_dict()` и `schema_version` в snapshot
- Во всех `to_dict()` явно возвращать `enum_field.value` (стиль `acp_core` и `spu_core`).
- В `StateStore.export_project_snapshot()` гарантировать корневое поле `"schema_version": "0.1.0"`.

### AUDIT-013 — Ограничение `timeout_sec` в Python stdlib
- Добавить одно предложение в `M2 Baseline` §6: *«В однопроцессном Python stdlib `timeout_sec` обеспечивается кооперативно (либо через subprocess/HTTP timeout во внешних адаптерах); принудительное прерывание произвольной блокирующей Python-функции не гарантируется.»*

### AUDIT-014 — Gate приёмки M2
- В критериях завершения M2 (§11) сохранить обязательный запуск: `sha256sum` сверки с `docs/SPU_020_BASELINE_MANIFEST.md` и базовых прогонов (`acp-core`, `spu/tests`, `acp-spu`, `npm run lint`).

---

## 4. Предлагаемая последовательность согласования

1. **Владелец проекта и ревьюер** проверяют и утверждают (или корректируют) поправки **`P0` (`AUDIT-001`…`AUDIT-006`)** и **`P1`/`P2` (`AUDIT-007`…`AUDIT-014`)**.
2. **Только после одобрения** этого документа вносятся точечные правки в 5 спецификаций (`M2 Baseline`, `CONTRACT`, `EXECUTION_MODEL`, `ARCHITECTURE`, `GEOM-RESEARCH-001`) + `README.md` / `PROJECT_STATUS.md` / `ROADMAP.md`.
3. **Только отдельным последующим решением** владельца открывается старт реализации **M2** (`spu/spu-agentic/`).
