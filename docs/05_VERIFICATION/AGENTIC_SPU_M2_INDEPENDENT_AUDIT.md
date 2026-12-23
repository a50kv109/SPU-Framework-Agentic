# SPU-Framework-Agentic — Independent M2 Baseline Audit

- **Тип документа:** Независимый критический технический аудит (не разрешение на реализацию M2)
- **Дата аудита:** 2026-12-23
- **Аудируемый пакет:** спецификация кандидата **M2 Baseline** для `SPU-Framework-Agentic`
- **Замороженные границы:** `acp-core/` (`2.0.0`), `spu/spu-core/` (`0.2.0`) — не изменялись
- **Финальный вердикт:** **`BLOCKED — MAJOR CORRECTIONS REQUIRED`** *(фундаментальная 8-сущностная модель и 9-состояний FSM в целом состоятельны — пересмотр базы не требуется, но обнаружены 1 `CRITICAL` и 5 `HIGH` контрактных дефектов, которые необходимо закрыть в спецификации до старта M2)*

---

## 1. Executive Summary

Спецификация **M2 Implementation Baseline** правильно удерживает ключевые архитектурные границы: `ACP Core 2.0.0` остаётся детерминированным вычислительным контрактом, `SPU Core 0.2.0` остаётся доменно-нейтральной структурной средой, а агентский слой изолируется в будущем пакете `spu/spu-agentic/`. Минимальная модель из **8 сущностей**, **9 состояний FSM**, отдельного append-only **`EventLog`**, ортогональных осей **`ExecutorType × ExecutionMode`** и трёхуровневой проверки **`DETERMINISTIC | STRUCTURAL | LOGICAL_EXPERT`** **не страдает чрезмерным усложнением** и технически реализуема на Python `>= 3.10` stdlib без `pydantic`/`pytest` и без распределённой инфраструктуры.

Однако при независимой сверке текстов спецификации с **реальным кодом** `acp-core/`, `spu/spu-core/`, `spu/spu-structural-dag/` и `spu/spu-examples/simple-structure/` выявлено **14 замечаний** (`1 CRITICAL`, `5 HIGH`, `5 MEDIUM`, `3 LOW`). Главный блокер — прямое противоречие между инвариантом **I9** (необратимость `COMPLETED`) и сценарием ревизии `T2_MATH → T3_ACP_CHECK → T4_REVIEW → NEEDS_REVISION` в `GEOM-RESEARCH-001` (`AUDIT-001`). Кроме того, в спецификации отсутствуют переход для повторных попыток при сбое (`IN_PROGRESS` при `attempt <= max_retries_per_task`), методы `StateStore` для сущности `Executor` и закрытия/сброса состояний, защита от устаревшего `Review` на `Artifact v2`, строгая привязка `TaskPlan` vs `Task.status`/`plan_version`, а также имеется неточность в описании того, какой именно адаптер (`EntityRelationAdapter`, а не `DirectedGraphAdapter`) фактически разрешает `structure_type="workflow_graph"` в `SPU Core 0.2.0`.

**В ходе аудита исходные файлы проекта не изменялись, тесты не запускались, код `spu/spu-agentic/` не создавался.**

---

## 2. Scope and Evidence

### 2.1 Прочитанные и проверенные документы спецификации
Все пять обязательных документов присутствуют в репозитории:
1. `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`
2. `docs/AGENTIC_SPU_CONTRACT.md`
3. `docs/AGENTIC_SPU_EXECUTION_MODEL.md`
4. `docs/AGENTIC_SPU_ARCHITECTURE.md`
5. `docs/05_VERIFICATION/AGENTIC_SPU_DOCUMENTATION_RECONCILIATION_REPORT.md`

Дополнительно для проверки сквозных сценариев и манифеста были изучены:
- `docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md`
- `docs/SPU_020_BASELINE_MANIFEST.md`

### 2.2 Реальный исходный код, проверенный в рамках аудита
- `acp-core/src/acp_core/__init__.py`
- `acp-core/src/acp_core/models.py` (строки 1–180: `BlockKind`, `CheckSeverity`, `DiagnosticCategory`, `DiagnosticLevel`, `ToleranceSpec`, `BlockSpec`)
- `acp-core/src/acp_core/invocation.py` (`ComputationBlock`, `safe_invoke`)
- `acp-core/src/acp_core/validation.py` (`validate_json_value`, `canonical_json`, `compute_config_fingerprint`, `approx_equal`, `scan_non_finite_numbers`)
- `spu/spu-core/src/spu_core/__init__.py`
- `spu/spu-core/src/spu_core/models/structure.py` (`StructureElement`, `StructureRelationship`, `StructureModel`, `_freeze_mapping`)
- `spu/spu-core/src/spu_core/execution/executor.py` (`SpuExecutor`)
- `spu/spu-core/src/spu_core/validation/validator.py` (`validate_generic_structure`, `validate_compatibility`)
- `spu/spu-core/src/spu_core/reporting/report_adapter.py` (`SpuExecutionResult`)
- `spu/spu-structural-dag/src/spu_dag/adapters.py` (`DirectedGraphAdapter`, `EntityRelationAdapter`)
- `spu/spu-examples/simple-structure/src/spu_simple/block.py` (`SimpleStructureSummaryBlock`, `DigitalWorkflowCheckBlock`)

### 2.3 Ограничения проверки
- Тесты (`unittest`, `npm run lint`, `npm run build`) в рамках этого read-only аудита **не запускались**; их результаты не подтверждаются заново.
- `acp-core/src/acp_core/models.py` строки 181–451, `spu/spu-examples/cpm-scheduling/`, `acp-spu/`, `server.ts` и `src/` в этом проходе построчно не перечитывались.
- Git-история в среде отсутствует (не `.git`-репозиторий), поэтому неизменность файлов контролируется по `docs/SPU_020_BASELINE_MANIFEST.md` (повторный расчёт SHA-256 в этом проходе не выполнялся).

---

## 3. Architecture Audit

### Что сделано корректно (подтверждено кодом)
1. **Изоляция слоёв:** `acp-core` (`2.0.0`) и `spu/spu-core` (`0.2.0`) не содержат упоминаний агентской логики, и предложенный пакет `spu/spu-agentic/` полностью реализуем поверх них без правок замороженного ядра.
2. **Точность ссылок на `acp-core` API:** проверено по `acp-core/src/acp_core/__init__.py` и `validation.py` — функции `safe_invoke()`, `canonical_json()`, `validate_json_value()`, `compute_config_fingerprint()`, классы `ComputationReport` и `Status` действительно существуют и соответствуют описанию в `M2 Baseline` §9.
3. **Точность ссылок на `spu-core` API:** `StructureModel`, `StructureElement`, `StructureRelationship`, `ParameterSpec`, `ConstraintSpec`, `SpuExecutor`, `SpuExecutionResult`, `validate_generic_structure()` действительно присутствуют в `spu_core`.
4. **Отсутствие лишних зависимостей и абстракций:** Уровень A сознательно откладывает `SOL 5.2`, `CSP-0.1`/`TDI`, 14-состояний FSM, 6 контуров памяти, аукционы и распределённые очереди. Для MVP это верное инженерное решение.

### Найденные архитектурные проблемы
1. **Расхождение спецификации моста `spu_bridge.py` с реальным поведением `spu-structural-dag` (`AUDIT-006`).**
   В `M2 Baseline` §9 указано проецировать `TaskPlan` в `StructureModel(structure_type="workflow_graph")`, и тут же дано предупреждение о `DirectedGraphAdapter.capabilities` (`external_references_checked_by_primitive`). В реальном коде:
   - `DirectedGraphAdapter.supported_structure_types = ("directed_graph", "dag")` — **`"workflow_graph"` им НЕ поддерживается!**
   - При вызове `SpuExecutor._resolve_model_adapter()` для `structure_type="workflow_graph"` фактически выбирается **`EntityRelationAdapter`**, у которого **нет** `external_references_checked_by_primitive` и **нет** проверки ацикличности (напротив, его описание прямо говорит: *"non-DAG workflows"*).
   - Более того, `DigitalWorkflowCheckBlock` (`digital.workflow_check`) **не проверяет циклы**: он проверяет только наличие хотя бы одного узла с `in_deg == 0` и хотя бы одного с `out_deg == 0`. Граф с циклом `T1 -> T2 -> T3 -> T2` и отдельным стоком `T4` получит `workflow_valid = True`!
   - Наконец, `validate_generic_structure()` возвращает `EMPTY_STRUCTURE`, если `structure.elements` пуст — это ограничение для `spu_bridge.py` нигде не оговорено.
2. **Конфликт между `I9` и кросс-задачным циклом проверки в `GEOM-RESEARCH-001` (`AUDIT-001`)** — см. раздел 5.
3. **Неявная граница между `Review` как метаданными проверки задачи и `T4_REVIEW` как отдельной задачей DAG (`AUDIT-001`).**

---

## 4. Entity Model Audit

| # | Сущность | Оценка | Ключевые замечания |
| --- | --- | :---: | :--- |
| 1 | **`Project`** | В основном ОК | `status` задан строкой вместо `Enum` (`AUDIT-009`). В `StateStore` отсутствуют явные методы смены `status` / `active_plan_version` (`AUDIT-004`). |
| 2 | **`TaskPlan`** | Нужна правка | Нет точной спецификации состава полей `Task`, участвующих в `checksum_sha256`, и порядка сортировки (`AUDIT-008`). Не задано поведение при переходе `plan_version = 1 → 2` для уже запущенных задач. |
| 3 | **`Task`** | **Проблема (`HIGH`)** | Поле `status: TaskStatus = TaskStatus.PENDING` внутри неизменяемого `TaskPlan` создаёт **два источника истины** (всегда `PENDING` в `TaskPlan` vs живое состояние в `StateStore`) (`AUDIT-003`). |
| 4 | **`Assignment`** | Нужна правка | Хорошо отделена от `Task` и `TaskPlan`. Но нет правила обязательного закрытия (`is_active=False`, `unassigned_at`) при терминальном переходе задачи (`COMPLETED`, `FAILED`, `CANCELLED`) и нет SQLite-индекса уникальности активного назначения (`AUDIT-010`, `AUDIT-004`). |
| 5 | **`Executor`** | **Проблема (`HIGH`)** | Одна из 8 основных сущностей, но в `StateStore` **полностью отсутствуют** методы `save_executor` / `get_executor` / `list_executors` (`AUDIT-004`). Не описана проверка соответствия `Executor` ↔ `ExecutorAdapter` (`AUDIT-007`). |
| 6 | **`Artifact`** | Нужна правка | `@dataclass(frozen=True, slots=True)` не замораживает вложенный `dict` в `content`/`metadata` (нужен `MappingProxyType` по образцу `spu_core._freeze_mapping`, иначе `I7` нарушаем) (`AUDIT-008`). `parent_artifact_ids` смешивает входы от upstream-задач и предыдущие версии того же логического артефакта (`AUDIT-011`). |
| 7 | **`Review`** | **Проблема (`HIGH`)** | `is_independent_executor` — доверяемый `bool` от вызывающего кода вместо вычисляемого/проверяемого инварианта; проверка только по `executor_id` не ловит общий `adapter_id`/модель (`AUDIT-005`). Нет обязательного правила привязки к актуальному `artifact_id` (`AUDIT-005`). |
| 8 | **`Revision`** | Нужна правка | `status` — строка вместо `Enum`; в `StateStore` есть `resolve_revision`, но нет `supersede_revision` для статуса `SUPERSEDED` (`AUDIT-004`, `AUDIT-009`). Нет ограничения на дублирование открытых `Revision` для одного `(task_id, target_artifact_id)` (`AUDIT-010`). |

**Вывод по составу модели:** новые бизнес-сущности **не нужны**. Все обнаруженные проблемы решаются уточнением полей, ограничений и границ владения внутри уже предложенных 8 сущностей + `EventLog`.

---

## 5. FSM Audit

Проверена матрица 9 состояний (`M2 Baseline` §4 и `EXECUTION_MODEL` §1):

| Переход / сценарий | Статус | Замечание |
| :--- | :---: | :--- |
| `PENDING → ASSIGNED` | Частично ОК | Не указано, должен ли `TaskPlan` быть активной версией и как обрабатываются зависимости при `plan_version > 1`. Не указана обработка повторного вызова (`idempotency`). |
| `ASSIGNED → IN_PROGRESS` | ОК | Нужен `expected_from_state` для защиты от гонки двойного старта. |
| `ASSIGNED → PENDING` | ОК | Должно атомарно закрывать текущий `Assignment` (`is_active=False`). |
| `IN_PROGRESS → SUBMITTED` | Частично ОК | Не указано, закрывается ли `Assignment` на `SUBMITTED` или только на `COMPLETED`. Не задана реакция на несовпадение `ExecutionResult.artifact_name/type` с `Task.expected_artifact_*`. |
| **Повторная попытка при сбое (`attempt <= max_retries_per_task`)** | **ОТСУТСТВУЕТ (`HIGH`)** | Указано только `IN_PROGRESS → FAILED` при `> max_retries_per_task`. Нет допустимого перехода для самого повтора (`IN_PROGRESS → ASSIGNED` или `IN_PROGRESS → PENDING`) (`AUDIT-002`). |
| `SUBMITTED → UNDER_REVIEW` | ОК | Но нет явного правила, кто и как ставит задачу в `UNDER_REVIEW` при повторном событии. |
| `UNDER_REVIEW → COMPLETED` | **Проблема (`HIGH`)** | Не зафиксировано требование, что `Review.artifact_id` обязан совпадать с **последней версией** артефакта задачи и быть создан в контексте актуального `plan_version` (`AUDIT-005`). |
| `UNDER_REVIEW → NEEDS_REVISION` | **Конфликт (`CRITICAL`)** | В `GEOM-RESEARCH-001` `T4_REVIEW` возвращает на доработку `T2_MATH`, которая уже обязана быть `COMPLETED` до старта `T3_ACP_CHECK`/`T4_REVIEW` — прямое противоречие с **I9** (`AUDIT-001`). |
| `NEEDS_REVISION → ASSIGNED` | ОК | Требует закрытия старого `Assignment` (если открыт) и создания нового с `attempt_number + 1`. |
| `COMPLETED → *` | ОК (как инвариант) | Необратимость зафиксирована, но не согласована с кросс-задачной проверкой в `GEOM-RESEARCH-001` (`AUDIT-001`). |
| `FAILED → PENDING` | Неполно | Не указано, сбрасываются ли счётчики `retries`/`revisions` при ручном перезапуске `HumanController` и как предотвращается бесконечный цикл сбросов (`AUDIT-002`). |
| `* → CANCELLED` | Неполно | Нет правила закрытия активного `Assignment` при отмене выполняемой задачи (`AUDIT-010`) и нет поведения для `ExecutionResult`, пришедшего **после** отмены (late completion race). |

**Пропущенные условия атомарности:** ни в одном переходе не определены `expected_from_state` и атомарная пара `(state_update, event_append)` внутри одной транзакции (`AUDIT-004`).

---

## 6. EventLog and StateStore Audit

1. **SQLite (WAL) и `InMemoryStore` для MVP:** **полностью достаточны.** Распределённая инфраструктура (Postgres/Kafka/Temporal) не требуется и была бы преждевременным усложнением.
2. **Недостающие операции `StateStore` (`AUDIT-004`):**
   - Нет `save_executor`, `get_executor`, `list_executors` (для сущности `Executor`).
   - Нет `update_project_status` / `set_active_plan_version`.
   - Нет `get_active_assignment(project_id, task_id)`.
   - Нет `supersede_revision(revision_id, reason)`.
   - Нет `update_proposal_status(...)`.
   - В `update_task_status(project_id, task_id, status, event)` и `get_task_status(project_id, task_id)` отсутствует `plan_version` и `expected_from_state`.
3. **Несогласованность контракта логирования:** в §5 утверждается *«Все операции записи логируют соответствующий `EventRecord` в `EventLog`»*, но параметр `event: EventRecord` есть **только** у `update_task_status()`. Для остальных методов не определено, генерирует ли `EventRecord` сам `StateStore` (тогда непонятно, откуда брать `actor_id`) или его обязан передавать вызывающий слой в одной транзакции.
4. **Идемпотентность, восстановление и конкурентность:**
   - Нет требования `UNIQUE(event_id)` (и обработки дубликатов).
   - Нет `UNIQUE(project_id, plan_version)`, `UNIQUE(project_id, name, version)` для `Artifact`, `UNIQUE(project_id, task_id, revision_number)` для `Revision`, и частичного уникального индекса `UNIQUE(project_id, task_id) WHERE is_active = 1` для `Assignment`.
   - Не указано использование `BEGIN IMMEDIATE` в SQLite для исключения потерянных обновлений при одновременном обращении к одной задаче.
   - `export_project_snapshot()` не содержит `schema_version` (`AUDIT-012`).

---

## 7. Executor and Adapter Audit

1. **Разделение AI-агент vs ACP `ComputationBlock`:** архитектурно выдержано корректно (`AcpPrimitiveAdapter` вызывает `SpuExecutor.execute()` → `acp_core.safe_invoke()`, а AI-агенты не оборачиваются в `ComputationBlock`).
2. **Поддержка `SIMULATED`, `REAL` ACP и будущих LLM:** минимальный протокол `ExecutorAdapter` (`adapter_id`, `executor_type`, `execution_mode`, `execute(ctx) -> ExecutionResult`) для этого достаточен. Реальный LLM в M2 не требуется.
3. **Выявленные пробелы (`AUDIT-007`, `AUDIT-013`):**
   - Нет инварианта, запрещающего несоответствие между зарегистрированным `Executor` (`executor_type`, `execution_mode`, `adapter_id`) и выбранным `ExecutorAdapter`.
   - Не описан маппинг статусов `acp_core.Status` (`OK`, `DEGRADED`, `VIOLATION`, `INVALID_INPUT`, `ERROR`) в `ExecutionResult.ok` и последующий вердикт `Review`. В частности, `INVALID_INPUT` и `VIOLATION` у `digital.workflow_check` имеют `execution_outcome=COMPLETED` (проверено в `spu_simple/block.py` стр. 244, 337!), но **это не означает успешную проверку!**
   - `ExecutionContext.timeout_sec` не может безопасно прерывать произвольный блокирующий Python-код на stdlib-потоках — это нужно честно зафиксировать как ограничение M3.
   - Нет проверки соответствия `ExecutionResult.artifact_name` / `artifact_type` ожидаемым полям `Task`.
   - При `config is None` функция `acp_core.compute_config_fingerprint(None)` возвращает `None` (подтверждено `validation.py` стр. 252–253) — важно уточнить, что `config_fingerprint=None` допустим для ACP-блоков без конфигурации.

---

## 8. Verification Model Audit

1. **Разделение `DETERMINISTIC` / `STRUCTURAL` / `LOGICAL_EXPERT`:** концептуально достаточно для MVP и корректно отражает разницу между численным чеком, структурным контролем и логическим доказательством.
2. **Пробел привязки `Review` к актуальному `Artifact` (`AUDIT-005`):** правило `UNDER_REVIEW → COMPLETED` обязано явно требовать `review.artifact_id == latest_artifact_for_task.artifact_id` и совпадения `plan_version`. Без этого `Review(APPROVE)` от `v1` может ошибочно закрыть `v2`.
3. **Самоподтверждение и недостаточность сравнения только `executor_id` (`AUDIT-005`):**
   - `Review.is_independent_executor` передаётся в конструктор как произвольный `bool` — нет проверки/вычисления `reviewer_executor_id != author_artifact.provenance.executor_id`.
   - Сравнение только `executor_id` не выявляет случай, когда два разных `executor_id` используют один и тот же `adapter_id` или одну модель/контекст (особенно в симуляции или при двух ролях одной LLM). Для MVP не нужна формальная криптографическая аттестация, но стоит добавить хотя бы явное поле/проверку `reviewer_adapter_id` или оговорку об уровне независимости (`ID_ONLY` vs `DIFFERENT_ADAPTER` vs `HUMAN`).
4. **Повторная проверка после исправления `Artifact`:** не прописано, сбрасываются ли все виды проверок из `required_verifications` для `v2` (правильный безопасный ответ: **да, для новой версии `Artifact` требуются свежие `Review` по всем `required_verifications`**).
5. **Ограничение `DETERMINISTIC`-проверки:** требование `proof_scope_note` хорошо сформулировано, но для `STRUCTURAL`/`LOGICAL_EXPERT` не уточнено, допустима ли пустая строка.

---

## 9. PlanChangeProposal Audit

- Для **M2** разделение «только схема данных и базовая валидация схемы в M2, движок перепланирования позже» — **правильное и предотвращает преждевременное усложнение**.
- Выявленные контрактные неполноты (`AUDIT-009`):
  - `PlanChangeProposal.status` — `str`, а не `Enum`.
  - Отсутствуют поля решения человека/координатора (`decided_by`, `decided_at`, `rejection_reason`).
  - Не описана минимальная структура `payload` для каждого из 5 `PlanChangeOpKind`.
  - Не определено поведение при попытке изменить `IN_PROGRESS`, `UNDER_REVIEW` или `COMPLETED` задачи.
- **Вывод для M2:** в M2 достаточно типизировать `PlanChangeProposalStatus`, зафиксировать строгую базовую валидацию `base_plan_version`/`resulting_plan_version`/непустых `operations` и явно пометить runtime-применение (`APPROVED → APPLIED` и политику для выполняемых задач) как **вне объёма M2**.

---

## 10. M2/M3 Boundary Audit

| Компонент | Где указано сейчас | Верная граница |
| :--- | :--- | :--- |
| Контракты 8 сущностей + `ArtifactProvenance` + `EventRecord` + `ProjectLimits` | M2 | **M2** |
| `PlanChangeProposal` + `PlanChangeOperation` (только схема + JSON round-trip) | M2 | **M2** |
| `PlanValidator` (ID, висячие ссылки, Kahn/DFS циклы, checksum) | M2 | **M2** |
| Протоколы `StateStore` и `ExecutorAdapter` (`ExecutionContext`/`ExecutionResult`) | M2 | **M2** |
| `bridge/spu_bridge.py` (`TaskPlan → StructureModel`) + тест с `SPU Core` | M2 | **M2** *(с поправкой `AUDIT-006`)* |
| `InMemoryStore`, `SqliteStateStore` (WAL, транзакции, индексы) | M3 | **M3** |
| Исполняемая 9-состояний FSM, `Coordinator`, `VerificationManager`, `HumanController` | M3 | **M3** |
| Реализации адаптеров (`SimulatedAgentAdapter`, `AcpPrimitiveAdapter`, `PythonToolAdapter`, `HumanCheckpointAdapter`) | M3 | **M3** |
| Демо `GEOM-RESEARCH-001` и Эксперимент A vs B | M4 | **M4** |
| Движок динамического перепланирования `PlanChangeProposal` и `ServerLlmAdapter` | Level B | **Post-M4 (Level B)** |

**Важная граница:** `I4–I7`, `I9`, `I10` требуют runtime-движка (FSM + `StateStore`), поэтому их корректное отнесение к **M3** (при сохранении `I1`, `I2`, `I3`, `I8`-контракт, `I11` в **M2**) технически оправдано.

---

## 11. Critical Findings

### AUDIT-001 — Прямое противоречие между `I9` (`COMPLETED` необратим) и кросс-задачной ревизией в `GEOM-RESEARCH-001`
- **Severity:** `CRITICAL`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §4, §10 (`I9`); `docs/AGENTIC_SPU_EXECUTION_MODEL.md` §1; `docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md` §2–§3.
- **Фактическая проблема:** в `GEOM-RESEARCH-001` зависимости `T3_ACP_CHECK` (`T1_GEOM, T2_MATH`) и `T4_REVIEW` (`T2_MATH, T3_ACP_CHECK`) требуют, чтобы `T2_MATH` уже была в `COMPLETED` (правило `PENDING → ASSIGNED`: *«все предшественники в `COMPLETED`»*). Однако в сценарии 2 `T3_ACP_CHECK` обнаруживает ошибку, `T4_REVIEW` создаёт `Review(NEEDS_REVISION)` и `Revision #1`, а `T2_MATH` снова выполняет работу и выпускает `math_hypotheses.json v2`. Это прямо нарушает **I9** (*попытка перевести `COMPLETED` в любое другое состояние отклоняется ошибкой FSM*). Также не определено, какому `task_id` (`T2_MATH` или `T4_REVIEW`) принадлежит запись `Review`.
- **Почему это проблема:** на текущих контрактах канонический контрольный сценарий M4 **невыполним без нарушения главного инварианта FSM**.
- **Конкретный сценарий:** `T2_MATH` проходит свои `required_verifications` → переходит в `COMPLETED` → запускается `T3_ACP_CHECK` → находит ошибку `S_out = π·s²` → `T4_REVIEW` пытается создать `Revision` и перевести `T2_MATH` в `NEEDS_REVISION` → FSM обязан бросить ошибку `I9`.
- **Минимальное исправление:** выбрать и зафиксировать **один** из двух ясных паттернов:
  - **(A, рекомендуется для MVP):** проверки (`STRUCTURAL`, `DETERMINISTIC`, `LOGICAL_EXPERT`) выполняются внутри фазы `UNDER_REVIEW` **самой** задачи `T2_MATH` (до её перехода в `COMPLETED`), а `T3_SYNTH`/`T4_SYNTH` зависит от уже проверенной `T2_MATH`.
  - **(B):** если `T3`/`T4` остаются отдельными задачами DAG, то поздняя ошибка в `COMPLETED`-задаче оформляется **новой** задачей-ревизией (`T2_MATH_REV2` в `TaskPlan v2`), а не возвратом `T2_MATH` в `NEEDS_REVISION`.
- **Влияние на объём M2:** нулевое увеличение кода; требуется уточнить правило `Review.task_id` и пересмотреть граф/порядок проверок в документации.

### AUDIT-002 — Отсутствует переход FSM для повторных попыток (`attempt <= max_retries_per_task`) и сброса счётчиков при `FAILED → PENDING`
- **Severity:** `HIGH`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §4; `docs/AGENTIC_SPU_EXECUTION_MODEL.md` §1.
- **Фактическая проблема:** определено `IN_PROGRESS → FAILED : ошибка / таймаут > max_retries_per_task`, но нет допустимого перехода при `ошибка / таймаут` и `retry_count <= max_retries_per_task`. Не описано также, сбрасывает ли `HumanController` (`FAILED → PENDING`) счётчики попыток и ревизий.
- **Почему это проблема:** реализация FSM либо запретит ретраи, либо будет выполнять их скрыто внутри `IN_PROGRESS` без записей `Assignment`/`EventLog`.
- **Конкретный сценарий:** временная ошибка адаптера на попытке №1 при `max_retries_per_task = 2`: валидного FSM-перехода не существует.
- **Минимальное исправление:** явно добавить переход `IN_PROGRESS → ASSIGNED` (или `IN_PROGRESS → PENDING`) при `retry_count <= max_retries_per_task` с закрытием старого и созданием нового `Assignment` (`attempt_number + 1`) + зафиксировать политику счётчиков при `FAILED → PENDING`.
- **Влияние на объём M2:** минимальное (уточнение таблицы/документации FSM).

### AUDIT-003 — Двойной источник истины (`Task.status` в `TaskPlan` vs `StateStore`) и отсутствие `plan_version` / `expected_from_state`
- **Severity:** `HIGH`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §2.1, §3.2 (`Task`, `TaskPlan`), §5 (`StateStore`).
- **Фактическая проблема:** `Task` содержит поле `status: TaskStatus = TaskStatus.PENDING` внутри иммутабельного `TaskPlan`, а `StateStore.update_task_status(project_id, task_id, status, event)` и `get_task_status(project_id, task_id)` не принимают `plan_version` и `expected_from_state`.
- **Почему это проблема:** легко прочитать устаревший `task.status == PENDING` вместо реального состояния; при появлении `TaskPlan v2` невозможно отличить статус задачи в `v1` от `v2`, а конкурентные обновления могут перезаписать друг друга.
- **Конкретный сценарий:** `Coordinator` проверяет `task.status` из объекта `TaskPlan` после перехода в `COMPLETED` и видит `PENDING`, либо два параллельных обработчика перезаписывают статус `UNDER_REVIEW` без проверки `expected_from_state`.
- **Минимальное исправление:** убрать `status` из определения `Task` внутри `TaskPlan` (оставив его строго как отдельное runtime-состояние в `StateStore` — например, `TaskRuntimeState` или пара `(plan_version, task_id) → status`) и добавить `plan_version` + `expected_from_state` в сигнатуры `StateStore`.
- **Влияние на объём M2:** минимальное и упрощает контракты `Task`, `TaskPlan` и `StateStore`.

### AUDIT-004 — Неполнота `StateStore` (отсутствует `Executor`, ряд методов) и отсутствие контракта атомарности `EventLog`
- **Severity:** `HIGH`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §5; `docs/AGENTIC_SPU_CONTRACT.md` §2.
- **Фактическая проблема:** в `StateStore` нет методов для сущности `Executor` (`save_executor`, `get_executor`, `list_executors`), `update_project_status` / `set_active_plan_version`, `get_active_assignment`, `supersede_revision`, `update_proposal_status`. Утверждается, что *«все операции записи логируют `EventRecord`»*, но `event` принимает только `update_task_status`. Отсутствуют требования по `UNIQUE`-ключам, `event_id` идемпотентности и транзакционному коммиту `(mutation + event)`.
- **Почему это проблема:** `StateStore` в текущем виде не позволяет восстановить проект целиком после рестарта процесса (негде сохранить реестр `Executor` и их `ExecutionMode`), а атомарность `StateStore` ↔ `EventLog` не гарантируется контрактом.
- **Конкретный сценарий:** процесс перезапускается между шагами CLI/Express; при чтении из SQLite неизвестны `executor_type`/`execution_mode` исполнителей для проверки независимости и `ArtifactProvenance`.
- **Минимальное исправление:** добавить недостающие методы в `StateStore` Protocol, явно зафиксировать, кто создаёт `EventRecord`, перечислить обязательные `UNIQUE`-ограничения и правило «1 SQLite-транзакция (`BEGIN IMMEDIATE`) = изменение сущности + запись `EventRecord`».
- **Влияние на объём M2:** небольшое расширение `store/protocol.py` (без реализации SQLite в M2).

### AUDIT-005 — Отсутствует привязка `Review` к актуальному `Artifact` и самопроверка независимости `is_independent_executor`
- **Severity:** `HIGH`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §3.2 (`Review`), §4, §7; `docs/AGENTIC_SPU_EXECUTION_MODEL.md` §2.
- **Фактическая проблема:**
  1. Условие `UNDER_REVIEW → COMPLETED` не фиксирует явно, что все засчитываемые `Review(APPROVE)` должны ссылаться на **текущую последнюю версию** `artifact_id` задачи (и актуальный `plan_version`), а не на предыдущую версию `v1`.
  2. `Review.is_independent_executor` — произвольный `bool`, не вычисляемый и не проверяемый относительно `artifact.provenance.executor_id`.
  3. Сравнение только `executor_id` не выявляет случай общего `adapter_id` / модели / контекста под двумя разными ID.
- **Почему это проблема:** позволяет случайно (или из-за бага оркестратора) закрыть `Artifact v2` старым `Review(APPROVE)` от `v1`, либо создать `Review` с `reviewer_executor_id == author_executor_id` и `is_independent_executor=True`.
- **Конкретный сценарий:** `T2_MATH v1` прошёл `STRUCTURAL(APPROVE)`, но провалил `DETERMINISTIC(NEEDS_REVISION)`. Выпущен `v2`, проходит только `DETERMINISTIC(APPROVE)` — старый `STRUCTURAL(APPROVE)` от `v1` ошибочно засчитывается, и задача закрывается в `COMPLETED` без структурной проверки `v2`.
- **Минимальное исправление:** обязать в контракте проверку `review.artifact_id == current_artifact_id` для всех видов `required_verifications`; вычислять/валидировать `is_independent_executor` детерминированно (не доверять аргументу вызывающего кода); дополнительно фиксировать `reviewer_adapter_id` (или пометить в `metadata`/ограничении, что уровень независимости по ID ≠ гарантии разных моделей).
- **Влияние на объём M2:** минимальное (валидация в `Review` + уточнение правил `VerificationManager`).

### AUDIT-006 — Неточность в описании интеграции с `spu-structural-dag` и ограничения `digital.workflow_check`
- **Severity:** `HIGH`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §9; `docs/AGENTIC_SPU_CONTRACT.md` §3.
- **Фактическая проблема:** спецификация проецирует `TaskPlan` в `StructureModel(structure_type="workflow_graph")` и при этом ссылается на поведение `DirectedGraphAdapter` (`external_references_checked_by_primitive`). По фактическому коду `spu/spu-structural-dag/src/spu_dag/adapters.py`:
  - `DirectedGraphAdapter` поддерживает **только** `("directed_graph", "dag")` (не `"workflow_graph"`!).
  - Для `"workflow_graph"` `SpuExecutor` автоматически выбирает **`EntityRelationAdapter`** (`supported_structure_types = ("entity_relation", "generic_structure", "workflow_graph")`), у которого **нет** `external_references_checked_by_primitive`.
  - `DigitalWorkflowCheckBlock` (`spu/spu-examples/simple-structure/src/spu_simple/block.py`) **не проверяет наличие циклов** — только наличие узла с `in_deg == 0` и узла с `out_deg == 0`.
  - `validate_generic_structure()` отклоняет пустой `elements` с кодом `EMPTY_STRUCTURE`.
- **Почему это проблема:** разработчик M2, следующий §9 буквально, получит неверный адаптер или будет ожидать, что `digital.workflow_check` ловит циклы.
- **Конкретный сценарий:** `TaskPlan` с циклом `T2 -> T3 -> T2` и входами/выходами `T1 -> T2`, `T4` пройдёт `spu_bridge` и `digital.workflow_check` со статусом `workflow_valid=True`, если `PlanValidator` не отсеет его сам; а передача `structural_model_id="structural.dag"` для `"workflow_graph"` вернёт ошибку `INCOMPATIBLE_STRUCTURAL_MODEL`.
- **Минимальное исправление:** исправить §9 `M2 Baseline` и §3 `CONTRACT`: явно указать, что `"workflow_graph"` → `EntityRelationAdapter`, `"dag"` → `DirectedGraphAdapter` (где включается `external_references_checked_by_primitive`), `digital.workflow_check` не проверяет ацикличность, а пустой `TaskPlan` отклоняется `PlanValidator` / `SPU Core`.
- **Влияние на объём M2:** нулевое (исправление документации + корректный выбор `structure_type` в `spu_bridge.py` и тестах M2).

### AUDIT-007 — Не указана валидация соответствия `Executor` ↔ `ExecutorAdapter` и маппинг `acp_core.Status`
- **Severity:** `MEDIUM`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §6.
- **Фактическая проблема:** нет правила, что `executor.executor_type == adapter.executor_type`, `executor.execution_mode == adapter.execution_mode` и `executor.adapter_id == adapter.adapter_id`. Не указано, как `acp_core.Status` (`OK`, `DEGRADED`, `VIOLATION`, `INVALID_INPUT`, `ERROR`) маппится в `ExecutionResult.ok` и `ReviewDecision`, и что делать при несовпадении `ExecutionResult.artifact_name/type` с `Task.expected_artifact_*`.
- **Почему это проблема:** допускает тихую подмену `SIMULATED` адаптера под `Executor(REAL)` или ошибочную трактовку `Status.VIOLATION` (при `execution_outcome=COMPLETED`!) как успешной проверки.
- **Конкретный сценарий:** `digital.workflow_check` возвращает `ExecutionOutcome.COMPLETED` + `Status.INVALID_INPUT` / `VIOLATION`, а адаптер ставит `ExecutionResult(ok=True)`.
- **Минимальное исправление:** зафиксировать проверку совпадения `(adapter_id, executor_type, execution_mode)` при диспетчеризации, проверку `artifact_name`/`artifact_type` и явную таблицу маппинга `acp_core.Status → ExecutionResult / ReviewDecision`.
- **Влияние на объём M2:** минимальное (уточнение контракта в `adapters/protocol.py` и §6).

### AUDIT-008 — Недостаточная иммутабельность вложенных `Mapping` и неоднозначность `TaskPlan.checksum_sha256`
- **Severity:** `MEDIUM`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §3, §7; `docs/AGENTIC_SPU_CONTRACT.md` §2.
- **Фактическая проблема:** `@dataclass(frozen=True, slots=True)` не запрещает мутацию вложенных `dict` (`Artifact.content`, `Task.metadata`, `PlanChangeOperation.payload`). В `spu_core/models/structure.py` эта проблема уже решена через `validate_json_value` + `MappingProxyType`, но в M2-спецификации это требование не зафиксировано. Кроме того, состав полей и сортировка для `TaskPlan.checksum_sha256` описаны лишь общими словами (*«без runtime status»*).
- **Почему это проблема:** риск тихой мутации `Artifact.content` в памяти (нарушение `I7`) и расхождения контрольных сумм `TaskPlan` между реализациями.
- **Конкретный сценарий:** код модифицирует `artifact.content["result"] = ...` после сохранения в `InMemoryStore`, и сохранённая версия `v1` теряет соответствие своему `checksum_sha256`.
- **Минимальное исправление:** принять паттерн `_freeze_mapping` (`acp_core.validate_json_value` + `MappingProxyType`) для всех `Mapping`-полей контрактов и явно указать сортировку задач/зависимостей и точный список полей `Task`, входящих в `TaskPlan.checksum_sha256`.
- **Влияние на объём M2:** минимальное (общий helper в `contracts/`).

### AUDIT-009 — Нетипизированные `str`-статусы и неполный контракт `PlanChangeProposal`
- **Severity:** `MEDIUM`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §2.2, §3.2 (`Project`, `TaskDependency`, `Revision`, `PlanChangeProposal`, `EventRecord`).
- **Фактическая проблема:** 7 перечислений оформлены как `Enum`, а `Project.status`, `TaskDependency.kind`, `Revision.status`, `PlanChangeProposal.status` и `EventRecord.event_type` — как голый `str`. Для `PlanChangeProposal` не описаны поля решения (`decided_by`, `decided_at`), структура `payload` по типам операций и реакция на изменение `IN_PROGRESS`/`COMPLETED` задач.
- **Почему это проблема:** ошибки опечаток в статусах (`"RESOLVD"`, `"APLIED"`) не отлавливаются типами и едиными валидаторами.
- **Конкретный сценарий:** создание `Revision(status="CLOSED")` проходит без ошибки контракта.
- **Минимальное исправление:** добавить `Enum` для `ProjectStatus`, `DependencyKind`, `RevisionStatus`, `PlanChangeProposalStatus` в M2; явно зафиксировать, что семантика `payload` и применение `PlanChangeProposal` к активным задачам относятся к Уровню B (вне M2).
- **Влияние на объём M2:** минимальное (4 небольших `Enum`).

### AUDIT-010 — Утечка активных `Assignment` на терминальных состояниях и дублирование открытых `Revision`
- **Severity:** `MEDIUM`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §4, §8; `docs/AGENTIC_SPU_EXECUTION_MODEL.md` §1, §3.
- **Фактическая проблема:** не зафиксировано правило закрытия активного `Assignment` (`is_active=False`, `unassigned_at`) при переходе задачи в `COMPLETED`, `FAILED`, `CANCELLED`. Не указан запрет на несколько одновременно открытых `Revision` для одной пары `(task_id, target_artifact_id)` и поведение при запоздалом `ExecutionResult` после `CANCELLED`.
- **Почему это проблема:** нарушает инвариант жизненного цикла назначений и оставляет «висячие» активные записи в истории.
- **Конкретный сценарий:** человек отменяет задачу в `IN_PROGRESS`; задача становится `CANCELLED`, но `Assignment.is_active` остаётся `True`, а завершившийся позже адаптер пытается перевести `CANCELLED → SUBMITTED`.
- **Минимальное исправление:** прописать закрытие активного `Assignment` на любом терминальном переходе, игнорирование/логирование запоздалого результата для `CANCELLED` и уникальность открытой `Revision` на `(task_id, target_artifact_id)`.
- **Влияние на объём M2:** нулевое (правило для M3-движка и документации).

### AUDIT-011 — Смешение lineage версий и upstream-входов в `ArtifactProvenance.parent_artifact_ids`
- **Severity:** `MEDIUM`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §3.2 (`ArtifactProvenance`), §7, §10 (`I7`).
- **Фактическая проблема:** одно поле `parent_artifact_ids` используется и для ссылок на входные артефакты от предшествующих задач (напр., `geometric_model.json`), и для ссылки на предыдущую версию того же артефакта (`math_hypotheses.json v1 → v2`). Также не уточнено, что `config_fingerprint=None` валиден для ACP-вызовов с `config=None`.
- **Почему это проблема:** автоматическая проверка `I7` (что `v2` ссылается именно на `v1`, а не только на `T1_GEOM`) становится неочевидной без фильтрации по `(project_id, name)`.
- **Конкретный сценарий:** `T2_MATH v2` включает в `parent_artifact_ids` только `geometric_model.json`, забыв `math_hypotheses.json v1`, но наивная проверка `len(parent_artifact_ids) > 0` проходит.
- **Минимальное исправление:** либо разделить на `input_artifact_ids` и `previous_artifact_id: str | None` (наиболее чисто), либо явно обязать валидатор `I7` проверять наличие `v(N-1)` того же `(project_id, name)` в `parent_artifact_ids`.
- **Влияние на объём M2:** минимальное (1 поле или правило валидации).

### AUDIT-012 — Сериализация `str, Enum` и отсутствие `schema_version` в `export_project_snapshot`
- **Severity:** `LOW`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §3, §5; `acp-core/src/acp_core/validation.py`.
- **Фактическая проблема:** `acp_core.validate_json_value()` возвращает экземпляры `str, Enum` без приведения к чистому `str` (так как `isinstance(enum_val, str)` истинно). Кроме того, `export_project_snapshot()` не оговаривает поле `schema_version`.
- **Почему это проблема:** несоответствие стилю `acp_core`/`spu_core` (`to_dict()` там всегда возвращает `.value`) и усложнение будущей миграции снимков.
- **Минимальное исправление:** во всех методах `to_dict()` явно сериализовать `enum.value` и включить `schema_version` в контракт снимка.
- **Влияние на объём M2:** минимальное.

### AUDIT-013 — Ограниченность `ExecutionContext.timeout_sec` в Python stdlib
- **Severity:** `LOW`
- **Файл и раздел:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` §6.
- **Фактическая проблема:** `timeout_sec` заявлен в контракте без оговорки, как он обеспечивается в однопроцессном Python stdlib.
- **Почему это проблема:** принудительная остановка произвольного блокирующего потока в Python невозможна.
- **Конкретный сценарий:** синхронный инструмент зависает на CPU-цикле, несмотря на `timeout_sec=30.0`.
- **Минимальное исправление:** зафиксировать, что в MVP таймаут применяется кооперативно / к subprocess или HTTP-вызовам (в будущих адаптерах), без обещаний жёсткого прерывания произвольных Python-функций.
- **Влияние на объём M2:** нулевое (документационное уточнение).

### AUDIT-014 — Верификация `SPU 0.2.0` в рамках данного аудита не перепрогонялась
- **Severity:** `LOW`
- **Файл и раздел:** `docs/05_VERIFICATION/AGENTIC_SPU_DOCUMENTATION_RECONCILIATION_REPORT.md` §1; `docs/SPU_020_BASELINE_MANIFEST.md`.
- **Фактическая проблема:** отчёт сверки честно указывает, что тесты (`20/20`, `12/12`, `15/15`, `tsc --noEmit`) относятся к M0 и не перезапускались. Данный аудит также read-only и не запускал тесты или пересчёт SHA-256.
- **Почему это проблема:** не дефект архитектуры, а ограничение доказательной базы на текущий момент.
- **Конкретный сценарий:** случайное изменение файла в `acp-core/` или `spu/spu-core/` не было бы поймано без запуска SHA-256 проверки.
- **Минимальное исправление:** включить обязательный SHA-256 check и прогон всех базовых наборов тестов в качестве gate-условия старта/приёмки M2.
- **Влияние на объём M2:** уже отражено в §11 критериев завершения M2.

---

## 12. Recommended Corrections

1. **Устранить `AUDIT-001` (`CRITICAL`):** выбрать и закрепить в `M2 Baseline`, `EXECUTION_MODEL` и `GEOM-RESEARCH-001` вариант **(A)** (все проверки `Review` выполняются внутри `UNDER_REVIEW` самой задачи `T2_MATH` до `COMPLETED`) либо **(B)** (ошибка после `COMPLETED` порождает новую задачу `T2_MATH_REV2` в `TaskPlan v2`).
2. **Уточнить `StateStore` и `Task`/`TaskPlan` (`AUDIT-003`, `AUDIT-004`):** убрать `status` из `Task` в неизменяемом `TaskPlan`; добавить `plan_version` и `expected_from_state` в `update_task_status`; добавить методы `Executor` (`save_executor`/`get_executor`/`list_executors`), `get_active_assignment`, `update_project_status`/`set_active_plan_version`, `supersede_revision`, `update_proposal_status`; прописать `UNIQUE`-ограничения, `event_id` идемпотентность и транзакционную атомарность.
3. **Закрыть дыры FSM (`AUDIT-002`, `AUDIT-010`):** добавить явный переход для retry (`attempt <= max_retries_per_task`), политику счётчиков при `FAILED → PENDING` и закрытие активного `Assignment` на `COMPLETED`/`FAILED`/`CANCELLED`.
4. **Исправить контракт `Review` и `spu_bridge` (`AUDIT-005`, `AUDIT-006`):** требовать `review.artifact_id == current_artifact_id` для всех `required_verifications`; вычислять/проверять `is_independent_executor`; исправить описание `DirectedGraphAdapter` vs `EntityRelationAdapter` и явно отметить отсутствие проверки циклов в `digital.workflow_check`.
5. **Укрепить контракты M2 (`AUDIT-007`, `AUDIT-008`, `AUDIT-009`, `AUDIT-011`, `AUDIT-012`):** `_freeze_mapping` для `Mapping`-полей, точный состав `TaskPlan.checksum_sha256`, `Enum` для оставшихся строковых статусов, разделение `input_artifact_ids`/`previous_artifact_id` (или строгое правило `I7`), маппинг `acp_core.Status`, `to_dict()` с `.value`, `schema_version` в snapshot.

---

## 13. Proposed Minimal M2 Scope

**Обязательно в M2 (`spu/spu-agentic/`, Python stdlib + `acp_core` + `spu_core`):**
1. Каркас пакета `pyproject.toml` + `src/spu_agentic/`.
2. `contracts/`: `Enum`-перечисления + frozen dataclasses для 8 сущностей (без `Task.status` внутри `TaskPlan`), `ArtifactProvenance`, `PlanChangeProposal`/`PlanChangeOperation` (schema-only), `EventRecord`, `ProjectLimits`, с `_freeze_mapping` и `to_dict()`/`.value`.
3. `validation/`: `PlanValidator` (пустые/дублирующиеся ID, висячие ссылки, Kahn/DFS циклы, пустой план, проверка `TaskPlan.checksum_sha256` и базовой схемы `PlanChangeProposal`).
4. `store/protocol.py`: полный `StateStore` Protocol (включая `Executor`, `plan_version`, `expected_from_state`, snapshot с `schema_version`).
5. `adapters/protocol.py`: `ExecutionContext`, `ExecutionResult`, `ExecutorAdapter` + проверка соответствия `(adapter_id, executor_type, execution_mode)`.
6. `bridge/spu_bridge.py`: `task_plan_to_structure_model(plan)` с корректным `structure_type` (`"dag"` → `DirectedGraphAdapter` или `"workflow_graph"` → `EntityRelationAdapter`) и проверкой совместимости с `SPU Core`.
7. `tests/` (`unittest`): негативные и позитивные тесты `I1`, `I2`, `I3`, `I8` (контракт), `I11`, JSON round-trip, deep immutability, и совместимость с `SPU Core` / `digital.workflow_check`.

**Строго в M3:** `InMemoryStore`, `SqliteStateStore` (WAL, транзакции, `UNIQUE`-индексы), исполняемая 9-состояний FSM, `Coordinator`, `VerificationManager` (свежие `Review` на актуальный `Artifact`, запрет самоподтверждения), `HumanController`, все реализации адаптеров, тесты `I4–I7`, `I8` (enforcement), `I9–I10`.

**Отложить до M4+:** `GEOM-RESEARCH-001`, Эксперимент A vs B, UI, движок динамического перепланирования `PlanChangeProposal`, `ServerLlmAdapter`, расширения Уровня C (`SOL`, `CSP/TDI`, `RCPSP`, аукционы).

---

## 14. Final Assessment

### Вердикт

**`BLOCKED — MAJOR CORRECTIONS REQUIRED`**

### Обоснование вердикта
Фундаментальная архитектура `SPU-Framework-Agentic` (изоляция `ACP Core 2.0.0` и `SPU Core 0.2.0`, 8 сущностей, 9 состояний FSM, отдельный `EventLog`, разделение `ExecutorType × ExecutionMode`, stdlib + SQLite для MVP) **состоятельна и не требует пересмотра (`REJECT BASELINE` не обоснован)**. Однако начинать реализацию M2 по текущей редакции спецификации преждевременно из-за **1 `CRITICAL`** противоречия (`AUDIT-001`: несовместимость `I9` с кросс-задачной ревизией в `GEOM-RESEARCH-001`) и **5 `HIGH`** контрактных дефектов (`AUDIT-002`…`AUDIT-006`), прямо влияющих на `Task`/`TaskPlan`, `StateStore`, FSM и `spu_bridge`. Все исправления локальны и не раздувают объём MVP.

### Пять наиболее важных действий перед началом M2
1. **Разрешить `AUDIT-001`:** зафиксировать, как именно работает цикл `Review → Revision` в `GEOM-RESEARCH-001` без нарушения необратимости `COMPLETED` (**I9**).
2. **Разделить `Task` (определение в `TaskPlan`) и runtime-статус (`AUDIT-003`):** убрать `status` из `TaskPlan`, добавить `plan_version` и `expected_from_state` в `StateStore`.
3. **Дополнить `StateStore` Protocol (`AUDIT-004`):** добавить методы `Executor`, `get_active_assignment`, `supersede_revision`, `update_project_status`, `update_proposal_status`, контракт транзакционной атомарности с `EventLog` и `UNIQUE`-ключи.
4. **Исправить FSM и правила `Review` (`AUDIT-002`, `AUDIT-005`):** добавить retry-переход (`attempt <= max_retries_per_task`), закрытие `Assignment` на терминальных состояниях, проверку `review.artifact_id == current_artifact_id` и детерминированное вычисление `is_independent_executor`.
5. **Исправить §9 `M2 Baseline` под реальный код `spu-structural-dag` (`AUDIT-006`):** точно разделить `EntityRelationAdapter` (`"workflow_graph"`) и `DirectedGraphAdapter` (`"dag"`) и явно зафиксировать, что `digital.workflow_check` не проверяет ацикличность.

*(Данный аудит не является разрешением на реализацию. Даже после внесения исправлений старт M2 требует отдельного решения владельца проекта.)*
