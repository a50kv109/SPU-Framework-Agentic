# Agentic SPU — Execution Model & 9-State FSM (Aligned with M2 Baseline)

- **Статус документа:** `PROPOSED / SPEC ALIGNED` с [`AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md) (**не утверждён** владельцем проекта; для независимой проверки)
- **Статус реализации runtime:** `NOT IMPLEMENTED` (протоколы в **M2**, исполняемый FSM и адаптеры в **M3**)

> **Примечание о согласовании:** прежняя 10-состояний модель (`CREATED`/`READY`/`RUNNING`/`WAITING`/`REJECTED` и откат `COMPLETED → NEEDS_REVISION`) **заменена** на предлагаемую **9-состояний FSM** с необратимым `COMPLETED`, отдельным этапом `UNDER_REVIEW` и самостоятельными объектами `Review` и `Revision`.

---

## 1. Матрица переходов 9-состояний FSM

| Текущее состояние | Допустимые переходы | Условие / триггер |
| :--- | :--- | :--- |
| `PENDING` | `ASSIGNED`, `CANCELLED` | Все предшественники из `TaskPlan.dependencies` в `COMPLETED`; создан активный `Assignment`. |
| `ASSIGNED` | `IN_PROGRESS`, `PENDING`, `CANCELLED` | Адаптер принял задачу (`IN_PROGRESS`) или назначение снято/заменено до старта (`PENDING`). |
| `IN_PROGRESS` | `SUBMITTED`, `FAILED`, `CANCELLED` | Результат прошёл базовую схему и сохранён как `Artifact` с полным `ArtifactProvenance`. Прямой переход `IN_PROGRESS → COMPLETED` **запрещён**. Ошибка/таймаут сверх `max_retries_per_task` → `FAILED`. |
| `SUBMITTED` | `UNDER_REVIEW`, `CANCELLED` | Координатор запускает все проверки из `task.required_verifications`. |
| `UNDER_REVIEW` | `COMPLETED`, `NEEDS_REVISION`, `FAILED`, `CANCELLED` | • `COMPLETED` — только если по всем `required_verifications` есть `Review(APPROVE)` на актуальный `Artifact`, соблюдено правило независимости и (при `requires_human_approval=True`) получено одобрение `HUMAN`.<br>• `NEEDS_REVISION` — хотя бы один `Review(NEEDS_REVISION)`; создаётся запись `Revision`.<br>• `FAILED` — `Review(REJECT)` либо превышение `max_revisions_per_task`. |
| `NEEDS_REVISION` | `ASSIGNED`, `CANCELLED` | Создаётся новое `Assignment` (новая попытка и новая версия `Artifact` со ссылкой в `parent_artifact_ids`). |
| `COMPLETED` | *(терминально для данной версии задачи)* | Разблокирует зависимые задачи. Повторное открытие этой же версии запрещено (исправление поздней ошибки оформляется новой задачей/версией `TaskPlan`). |
| `FAILED` | `PENDING`, `CANCELLED` | Перезапуск возможен **только** явным действием `HumanController`. |
| `CANCELLED` | *(терминально)* | Отмена человеком или политикой проекта. |

---

## 2. Независимая проверка и границы доказательности

1. **Три вида проверок (`VerificationKind`):**
   - `STRUCTURAL` — полнота схемы, наличие `parent_artifact_ids`, корректность `ArtifactProvenance` и графа плана;
   - `DETERMINISTIC` — воспроизводимые численные/программные/ACP-проверки через `spu_core.SpuExecutor` → `acp_core.safe_invoke()` с записью `config_fingerprint`;
   - `LOGICAL_EXPERT` — смысловой, логический или экспертный разбор независимым `AI_AGENT` или `HUMAN`.
2. **Ограничение `DETERMINISTIC`-проверки:** численное равенство с заданным допуском **не** доказывает логическую истинность общего математического утверждения; поле `Review.proof_scope_note` обязательно, и `DETERMINISTIC` не снимает требование `LOGICAL_EXPERT`, если оно задано в `Task.required_verifications`.
3. **Запрет самоподтверждения:** при строгой политике `Review` с `is_independent_executor == False` (`reviewer_executor_id == artifact.provenance.executor_id`) не переводит задачу в `COMPLETED`.

---

## 3. Переназначение, ревизии и будущая адаптация плана

- **Переназначение (`Assignment`):** старый `Assignment` закрывается (`is_active=False`, `unassigned_at`), создаётся новый с `attempt_number + 1`. `TaskPlan` (включая `checksum_sha256`) и сохранённые артефакты не изменяются (**I4**).
- **Цикл ревизии (`Revision`):** `Artifact v1` сохраняется неизменно; новая попытка порождает `Artifact v2` с `parent_artifact_ids=(v1.artifact_id,)`, а `Revision` (`OPEN → RESOLVED | SUPERSEDED`) закрывается только после нового `Review(APPROVE)` (**I7**).
- **Хранение состояния (`StateStore`):** интерфейс `StateStore` определяется в **M2**; в **M3** реализуются `InMemoryStore` (тесты) и `SqliteStateStore` (Python stdlib `sqlite3`, WAL). Все runtime-переходы `TaskStatus` записываются через `StateStore.update_task_status(...)` вместе с `EventRecord` в `EventLog`, не мутируя иммутабельный `TaskPlan` (**I10**).
- **Ортогональные режимы исполнителей:** `ExecutorAdapter` сохраняет независимые `ExecutorType` (`AI_AGENT | HUMAN | TOOL | ACP_PRIMITIVE | EXTERNAL_SERVICE`) и `ExecutionMode` (`REAL | SIMULATED`), пробрасывая их в `ArtifactProvenance` (**I3**).
- **Интеграция ACP-инструментов:** вызов детерминированных блоков идёт строго через `AcpPrimitiveAdapter` (`ACP_PRIMITIVE`, `REAL`) → `SpuExecutor.execute()` → `acp_core.safe_invoke()`, а `ComputationReport` (включая `config_fingerprint`) сохраняется как `Artifact` (**I1**).
- **Адаптивное перепланирование (`PlanChangeProposal`):** контракт атомарных операций зафиксирован в **M2** (**I11**); динамическое перепланирование (создание `TaskPlan v(k+1)` с проверкой циклов) внедряется **после** верификации базового цикла исполнения (Уровень B).

---

## 4. Управление человеком (`HumanController`)

- `approve` — подтверждение на этапе `UNDER_REVIEW` при `requires_human_approval=True`;
- `request_revision` — создание `Review(NEEDS_REVISION)` и `Revision`;
- `reject` — отклонение (`FAILED`);
- `reassign` — закрытие текущего `Assignment` и создание нового;
- `pause` / `cancel` — остановка проекта или отмена задачи.
- Каждое действие фиксируется в append-only **`EventLog`**.

---

## 5. Связь с инвариантами `I1–I11`

Модель исполнения напрямую реализует и проверяет (в **M3**, опираясь на контракты **M2**): **I1** (неизменность ядра), **I3** (маркировка `REAL`/`SIMULATED` в `ArtifactProvenance`), **I4** (неизменность `TaskPlan` при переназначении), **I5** (`IN_PROGRESS → COMPLETED` запрещён), **I6** (запрет самоподтверждения), **I7** (append-only артефакты и `parent_artifact_ids`), **I8** (обязательный `proof_scope_note` для `DETERMINISTIC` и неснятие `LOGICAL_EXPERT`), **I9** (необратимость `COMPLETED`), **I10** (`EventLog` и лимиты `ProjectLimits`). Полная таблица приведена в [`AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md), раздел 10.
