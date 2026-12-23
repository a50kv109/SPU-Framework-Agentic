# M1 — Research and Architecture (`SPU-Framework-Agentic`)

- **Статус этапа:** `DONE` (архивное исследование M1; **актуальным источником истины** является [`docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](../AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md))
- **Базовый фундамент (не изменён):** `ACP Core 2.0.0` (`acp-core/`), `SPU Core 0.2.0` (`spu/spu-core/`, frozen)
- **Правило верификации фактов:** каждый раздел явно помечает:
  - **[ФАКТ]** — подтверждённые сведения из официальной документации/репозиториев или фактического кода Remix;
  - **[ВЫВОД]** — инженерный вывод на основе сопоставления фактов с ограничениями проекта;
  - **[ГИПОТЕЗА]** — проверяемое архитектурное предположение, требующее эксперимента в M3–M4.

---

## 1. Обзор существующих архитектур и фреймворков

### 1.1 LangGraph (`langchain-ai/langgraph`)
- **[ФАКТ]** Архитектура строится вокруг явного графа состояний (`StateGraph`), где узлы читают/обновляют типизированное состояние, а `checkpointer` сохраняет снимок на каждом super-step (для тестов — `MemorySaver`, для продакшена — SQLite/Postgres) с привязкой к `thread_id`. Источник: официальная документация и репозиторий [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph).
- **[ФАКТ]** Human-in-the-loop реализован через динамический `interrupt(payload)` и возобновление `Command(resume=...)`. Важная особенность: при возобновлении узел с `interrupt()` запускается заново с начала, поэтому побочные эффекты до `interrupt()` должны быть идемпотентны.
- **[ФАКТ]** Паттерн **Plan-and-Execute** разделяет `Planner`, `Executor` и `Replanner` с явным общим состоянием (`plan`, `past_steps`, `response`) — см. официальный ноутбук [plan-and-execute.ipynb](https://github.com/langchain-ai/langgraph/blob/main/docs/docs/tutorials/plan-and-execute/plan-and-execute.ipynb) и [гайд Plan-and-Execute](https://langchain-ai.github.io/langgraph/tutorials/plan-and-execute/plan-and-execute/).
- **[ВЫВОД]** Берём принцип детерминированных переходов состояния, чекпоинтов по шагам и разделения Planner/Executor/Replanner. **Не** тянем зависимость от `langgraph`, чтобы сохранить независимость ядра и Python stdlib-первый подход.

### 1.2 Microsoft AutoGen, Magentic-One и Microsoft Agent Framework (MAF)
- **[ФАКТ]** Исходный репозиторий [microsoft/autogen](https://github.com/microsoft/autogen) переведён в режим поддержки; Microsoft объединила **AutoGen** и **Semantic Kernel** в единый **[Microsoft Agent Framework (MAF)](https://github.com/microsoft/agent-framework)** (Python/.NET/Go).
- **[ФАКТ]** Ключевая идея из **Magentic-One** (Microsoft Research, [arXiv:2411.04468](https://arxiv.org/abs/2411.04468)) — **двухреестровый оркестратор**:
  - **Task Ledger** (внешний цикл): факты, предположения, общий план; обновляется при перепланировании.
  - **Progress Ledger** (внутренний цикл): оценка текущего шага, проверка застревания, выбор следующего исполнителя и подзадачи.
- **[ФАКТ]** `autogen-core` строит асинхронную actor-модель со строго типизированными сообщениями, а **MAF** добавляет поверх неё графовые workflow с чекпоинтами, HITL, middleware и протоколами MCP/A2A.
- **[ВЫВОД]** Для `SPU-Framework-Agentic` исключительно ценно разделение **макро-плана (`TaskLedger` / `TaskPlan`)** и **микро-контроля исполнения (`ProgressLedger` / журнал шагов и `Review`)**. В отличие от actor-распределённости `autogen-core`, на первом этапе нам не нужны распределённые рантаймы (Orleans и т. п.).

### 1.3 CrewAI (`Flows` + `Crews`)
- **[ФАКТ]** CrewAI разделяет декларативные ролевые команды (`Crew`: `Process.sequential` или `Process.hierarchical` с `manager_llm`) и событийный слой оркестрации **`Flows`** (`@start()`, `@listen()`, `@router()` с общим Pydantic/dict `self.state`).
- **[ФАКТ]** Задачи (`Task`) описывают `description`, `expected_output`, `async_execution`, `human_input=True`; память (`Memory`) объединяет краткосрочную/долгосрочную/entity-память с LLM-классификацией важности.
- **[ВЫВОД]** Полезна идея `expected_output` + жёсткого разделения детерминированного потока (`Flow`) и ролевой работы. Слабое место для научных/инженерных задач — непрозрачность скрытых LLM-делегаций в `Process.hierarchical` и отсутствие формального версионируемого `Artifact`/`Review`/`Revision` из коробки.

### 1.4 Semantic Kernel (Process Framework + Orchestration Patterns)
- **[ФАКТ]** Semantic Kernel предлагает два уровня: (1) диалоговые паттерны агентов (`Sequential`, `Concurrent`, `Handoff`, `GroupChat`, `Magentic`) и (2) событийный **Process Framework** (конечный автомат `Process`/`Step` с персистентным состоянием, паузами HITL и аудитом).
- **[ВЫВОД]** Архитектурное разделение «строгий автомат процесса» vs «вероятностная работа внутри шага» идеально совпадает с границей SPU Core / ACP Core / Agentic SPU.

### 1.5 Google ADK, OpenAI Agents SDK и классический Blackboard
- **[ФАКТ]** **Google ADK** разделяет детерминированные композиторы (`SequentialAgent`, `ParallelAgent`, `LoopAgent`) и общий `Session State`/артефакты.
- **[ФАКТ]** **OpenAI Agents SDK** (преемник Swarm) предлагает минималистичный набор: `Agent`, `Agent.as_tool()` (иерархический контроль), `Handoffs` (передача управления) и параллельные `Guardrails`.
- **[ФАКТ]** Классическая **Blackboard Architecture** исключает «испорченный телефон» между агентами: специалисты не общаются хаотично точка-в-точку, а читают и публикуют структурированные артефакты в общем контролируемом хранилище.
- **[ВЫВОД]** Сочетание **гибридного координатора** + **версионируемого Blackboard-реестра артефактов** + **ACP-оракулов** даёт максимальную проверяемость и прозрачность при минимальной сложности.

---

## 2. Сравнительная таблица подходов

| Критерий | LangGraph | AutoGen / Magentic-One (→ MAF) | CrewAI (Flows + Crews) | Semantic Kernel / Process FW | Blackboard + Adaptive DAG (выбранная база) |
| --- | --- | --- | --- | --- | --- |
| **Простота реализации** | Средняя (нужен DSL графа/редьюсеров) | Сложная (actor runtime / MAF SDK) | Высокая (быстрый старт) | Средняя–сложная | Высокая (чистые Python dataclass + SQLite) |
| **Управляемость** | Высокая (явные рёбра и роутинг) | Средняя–высокая (в MAF выше) | Средняя (в `hierarchical` ниже) | Высокая (Process FW) | **Очень высокая** (детерминированный FSM + валидируемый план) |
| **Масштабируемость** | Высокая | Очень высокая (распределённо) | Средняя | Высокая | Достаточная для прототипа и средних исследовательских проектов |
| **Прозрачность выполнения** | Высокая (чекпоинты) | Средняя (много чатовых сообщений) | Низкая–средняя | Высокая | **Очень высокая** (версии плана, `Assignment`, `Review`, `Revision`, provenance) |
| **Проверяемость результатов** | Через узлы-валидаторы | Через verifier-агента/оркестратор | Базовая (output + human) | Через события и проверки | **Встроенная**: `SUBMITTED → UNDER_REVIEW`, независимый `Review`, ACP `safe_invoke()` |
| **Поддержка человека (HITL)** | Отличная (`interrupt`/`Command`) | Через `UserProxy`/паузы | Хорошая (`human_input`) | Хорошая (паузы Process FW) | **Первоклассная**: явные чекпоинты, переназначение, одобрение перепланирования |
| **Мультимодельность и инструменты** | Высокая | Высокая (MCP/A2A в MAF) | Высокая | Высокая | **Абсолютная**: через `ExecutorAdapter` (`AI_AGENT`, `HUMAN`, `TOOL`, `ACP_PRIMITIVE`, `EXTERNAL_SERVICE`) |
| **Адаптивное перепланирование** | Явное (`Replanner` node) | Встроено (`Task Ledger`) | Ограниченное (`@router`) | Ручное (ветвления) | **Центральное**: версионируемые `PlanChangeProposal` + проверка согласованности DAG |
| **Требования к ресурсам / зависимостям** | Внешний стек LangChain | Тяжёлые зависимости | Средние зависимости | Тяжёлый/ориентирован на .NET/Python SDK | **Минимальные**: Python stdlib (`sqlite3`, `dataclasses`, `hashlib`, `json`) |

---

## 3. Выбранная архитектура: Hybrid Coordinator + Versioned Blackboard (`SPU-Framework-Agentic`)

**[ВЫВОД]** Выбирается **гибридная архитектура** из четырёх взаимодополняющих принципов:

1. **Устойчивый план вместо привязки к агентам (`TaskPlan` ≠ `Assignment`):** центр системы — версионируемый граф задач (`TaskPlan`), а исполнители — сменяемые ресурсы, привязываемые через `Assignment`.
2. **Централизованный координатор + Blackboard артефактов:** `Coordinator` управляет переходами состояний, волнами параллельности, лимитами и политиками; все результаты передаются через иммутабельный версионируемый `ArtifactRegistry` (без хаотичного чата).
3. **Инициатива снизу для адаптации плана:** любой исполнитель (или `VERIFIER`, или человек) может подать структурированный **`PlanChangeProposal`** (добавить задачу, изменить зависимость, уточнить критерий приёмки, предложить замену роли). Координатор валидирует предложение (отсутствие циклов, ссылок на несуществующие узлы, соблюдение лимитов) и либо принимает его (создавая `TaskPlan v(k+1)`), либо отклоняет, либо передаёт на утверждение человеку (`HumanController`).
4. **Строгое сохранение фундамента:** `ACP Core 2.0.0` остаётся детерминированным вычислительным контрактом (вызываемым только через `ACP_PRIMITIVE`/`TOOL`), `SPU Core 0.2.0` остаётся доменно-нейтральным структурным ядром (для валидации проекции `TaskPlan → StructureModel`), а вся агентская логика живёт в `spu/spu-agentic/`.

**[ГИПОТЕЗА]** Гибридная модель с версионируемым `TaskPlan` и `PlanChangeProposal` позволит одной и той же исследовательской цели стабильно выполняться как одним полимат-агентом в нескольких ролях, так и смешанной командой (AI + человек + Python/ACP-инструменты) без переписывания плана при смене моделей. *Проверяется в M4.*

---

## 4. Схема основных сущностей и связей

```mermaid
erDiagram
    PROJECT ||--o{ TASK_PLAN : "versions (v1, v2...)"
    PROJECT ||--o{ EXECUTOR : "uses"
    TASK_PLAN ||--|{ TASK : "contains"
    TASK_PLAN ||--o{ DEPENDENCY : "links"
    TASK_PLAN ||--o{ PLAN_CHANGE_PROPOSAL : "evolves via"
    TASK }o--|| ROLE : "requires"
    TASK ||--o{ ASSIGNMENT : "history of"
    ASSIGNMENT }o--|| EXECUTOR : "binds"
    TASK ||--o{ ARTIFACT : "produces (v1, v2...)"
    TASK ||--o{ REVIEW : "evaluated by"
    REVIEW }o--|| ARTIFACT : "inspects"
    REVIEW ||--o| REVISION : "triggers"
    REVISION }o--|| TASK : "requests rework"
    PROJECT ||--o{ MESSAGE : "coordination log"
    PROJECT ||--o{ AUDIT_EVENT : "append-only history"
```

### Ключевые разделения контрактов
- **`Executor`** разделяет две ортогональные оси:
  - `executor_type: ExecutorType` ∈ `{AI_AGENT, HUMAN, TOOL, ACP_PRIMITIVE, EXTERNAL_SERVICE}`
  - `execution_mode: ExecutionMode` ∈ `{REAL, SIMULATED}`
  - Примеры честной маркировки: `(HUMAN, REAL)`, `(ACP_PRIMITIVE, REAL)`, `(AI_AGENT, SIMULATED)`, `(AI_AGENT, REAL)`.
- **`Task`** (внутри `TaskPlan`): `task_id`, `title`, `objective`, `required_role`, `required_capabilities`, `expected_artifacts`, `acceptance_criteria`, `requires_human_approval`, `status`, `active_assignment_id` (ссылка, не владелец!).
- **`Assignment`** (отдельная история): `assignment_id`, `task_id`, `executor_id`, `role_id`, `assigned_at`, `assigned_by`, `unassigned_at`, `reason`, `is_active`. Переназначение закрывает прежнюю запись и создаёт новую без изменения `Task`.
- **`Review`**: самостоятельная неизменяемая запись (`review_id`, `task_id`, `artifact_id`, `reviewer_executor_id`, `reviewer_role`, `decision: APPROVE | NEEDS_REVISION | REJECT`, `checks`, `findings`, `created_at`). **Правило независимости:** `reviewer_executor_id` не может утверждать свой собственный `artifact` под той же ролью (в одноагентном режиме допускается смена роли с явной пометкой `single_executor_role_switch=True`).
- **`Revision`**: самостоятельная запись (`revision_id`, `task_id`, `source_review_id`, `target_artifact_id`, `feedback`, `revision_number`, `status`, `created_at`). Предыдущие артефакты не удаляются; новая версия ссылается через `parent_artifact_ids`.
- **`PlanChangeProposal`**: (`proposal_id`, `base_plan_version`, `proposed_by`, `reason`, `operations[]`, `status: PROPOSED | VALIDATED | APPROVED | APPLIED | REJECTED`, `resulting_plan_version`).

---

## 5. Модель жизненного цикла задачи

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> ASSIGNED : зависимости COMPLETED + выбран Executor (создан Assignment)
    PENDING --> CANCELLED : HumanController

    ASSIGNED --> IN_PROGRESS : adapter.receive_task()
    ASSIGNED --> PENDING : снятие/переназначение
    ASSIGNED --> CANCELLED

    IN_PROGRESS --> SUBMITTED : получен результат + базовая проверка схемы (Artifact vN)
    IN_PROGRESS --> FAILED : ошибка/таймаут после max_retries
    IN_PROGRESS --> CANCELLED

    SUBMITTED --> UNDER_REVIEW : назначен независимый VERIFIER / Human / ACP-проверка
    SUBMITTED --> COMPLETED : только если задача не требует review (explicit policy)

    UNDER_REVIEW --> COMPLETED : Review(APPROVE) (+ human approval при флаге)
    UNDER_REVIEW --> NEEDS_REVISION : Review(NEEDS_REVISION) -> создана Revision
    UNDER_REVIEW --> REJECTED : Review(REJECT) или превышен max_revisions

    NEEDS_REVISION --> ASSIGNED : переназначение / повторный запуск (revision_number + 1)
    NEEDS_REVISION --> REJECTED : превышен max_revisions
    NEEDS_REVISION --> CANCELLED

    FAILED --> PENDING : явный сброс HumanController
    REJECTED --> PENDING : явное переоткрытие HumanController
    COMPLETED --> [*]
    CANCELLED --> [*]
```

**Принципиальные гарантии:**
1. Завершение вызова исполнителя переводит задачу в **`SUBMITTED`**, а не в `COMPLETED`.
2. **`COMPLETED` — необратимое состояние для данной версии задачи** (в отличие от прежнего черновика `docs/AGENTIC_SPU_EXECUTION_MODEL.md`, где `COMPLETED` откатывался назад). Если после завершения выявлена ошибка, координатор оформляет либо новую задачу-проверку/исправление через `PlanChangeProposal`, либо новую итерацию через явную `Revision` под контролем человека.
3. Все `Review`, `Revision` и версии `Artifact` хранятся в режиме **append-only**.

---

## 6. Модель адаптивного планирования

Исследованы 3 модели координации:

| Модель | Плюсы | Минусы | Применимость |
| --- | --- | --- | --- |
| **Иерархическая (строгий координатор)** | Предсказуемость, простота контроля лимитов и безопасности | Недостаточная гибкость: исполнители не могут расширять структуру исследования | Хорошо для фиксированных конвейеров |
| **Коллективная (одноранговый обмен)** | Высокая гибкость генерации идей и открытий | Трудно гарантировать сходимость, отсутствие циклов и независимость проверки; дорого по токенам | Подходит для мозгового штурма, плохо — как ядро |
| **Гибридная (координатор + предложения по плану)** | Сочетает дисциплину и версионность DAG с адаптивностью исследования | Нужен протокол валидации изменений и политика прав утверждения | **Оптимально для SPU-Framework-Agentic** |

### Протокол изменения `TaskPlan` в ходе выполнения (`PlanChangeProposal`)
1. **Инициация:** исполнитель (например, `VERIFIER`, обнаруживший противоречие, или `MATHEMATICIAN`, выявивший пробел) либо человек формирует `PlanChangeProposal` с атомарными операциями: `ADD_TASK`, `ADD_DEPENDENCY`, `REMOVE_DEPENDENCY`, `UPDATE_ACCEPTANCE_CRITERIA`, `CANCEL_TASK` (только для незапущенных), `INSERT_REVIEW_GATE`.
2. **Детерминированная валидация согласованности (`PlanValidator`):**
   - проекция будущего плана в `spu_core.StructureModel(structure_type="workflow_graph")`;
   - проверка уникальности ID, отсутствия висячих зависимостей и **отсутствия циклов** (Kahn / DFS);
   - проверка, что уже `COMPLETED`/`IN_PROGRESS` задачи не удаляются и не получают новых невыполненных жёстких зависимостей задним числом;
   - проверка лимитов (`max_tasks`, `max_plan_revisions`).
3. **Авторизация:** мелкие локальные уточнения (если разрешено политикой проекта) либо обязательное подтверждение `HumanController` / `Coordinator`.
4. **Фиксация новой версии:** создаётся иммутабельный снимок `TaskPlan v(k+1)` с `parent_version = k`, ссылкой на `proposal_id` и записью в `audit_events`. Выполнение продолжается со следующего планируемого шага без потери истории `v1..vk`.

*(Примечание: для структурных проверок проекции в `SPU Core` нельзя слепо полагаться на `DirectedGraphAdapter`, так как он включает `external_references_checked_by_primitive` и отключает проверку висячих рёбер в `SpuExecutor.validate_task()`. В `spu-agentic` проверка ссылок и циклов выполняется явно в `PlanValidator`.)*

---

## 7. Модель хранения состояния

Сравнение вариантов для первого прототипа (M2–M5):

| Критерий | In-memory | JSON / File-based | SQLite (stdlib `sqlite3`) |
| --- | --- | --- | --- |
| **Зависимости** | Нет | Нет | Нет (`sqlite3` встроен в Python 3.11) |
| **Совместимость со stateless Express → Python CLI** | ❌ Теряет состояние между вызовами `spawn` | ⚠️ Возможно, но риск гонок при параллельной записи | ✅ **Полная**: транзакции, WAL, ACID между вызовами CLI |
| **История версий (`TaskPlan`, `Assignment`, `Artifact`, `Review`, `Revision`)** | Только внутри одного прогона | Сложнее поддерживать целостность связей | ✅ **Естественная** реляционная модель + внешние ключи + append-only таблицы |
| **Аудит и инспекция** | Через дамп в конце | Легко читать глазами | Легко запрашивать + экспорт любого проекта в канонический JSON |
| **Параллельные волны** | Гонки при потоках | Риск перезаписи файла | Атомарные транзакции + блокировка записи |

**[ВЫВОД]** Выбирается **гибридный вариант**:
1. Чистый интерфейс `StateStore` (Repository pattern) в `spu-agentic`.
2. **`InMemoryStore`** — для быстрых детерминированных юнит-тестов.
3. **`SqliteStateStore`** (Python stdlib `sqlite3`, один файл `.spu_agentic.db` в рабочей директории вне `acp-core/` и `spu/spu-core/`, с WAL-режимом и каноническим JSON-экспортом) — для CLI-демонстрации M4 и веб-моста M5.

Минимальные таблицы SQLite (8 таблиц):
- `projects` (`project_id`, `title`, `objective`, `status`, `active_plan_version`, `metadata_json`, `created_at`)
- `plan_versions` (`project_id`, `version`, `parent_version`, `proposal_id`, `plan_json`, `checksum_sha256`, `created_at`)
- `tasks` (`project_id`, `task_id`, `plan_version`, `status`, `payload_json`, `updated_at`)
- `assignments` (`assignment_id`, `project_id`, `task_id`, `executor_id`, `role_id`, `is_active`, `assigned_by`, `reason`, `assigned_at`, `unassigned_at`)
- `artifacts` (`artifact_id`, `project_id`, `task_id`, `name`, `artifact_type`, `version`, `executor_id`, `executor_type`, `execution_mode`, `role_id`, `parent_ids_json`, `content_json`, `checksum_sha256`, `created_at`)
- `reviews` (`review_id`, `project_id`, `task_id`, `artifact_id`, `reviewer_executor_id`, `reviewer_role`, `decision`, `findings_json`, `created_at`)
- `revisions` (`revision_id`, `project_id`, `task_id`, `source_review_id`, `revision_number`, `feedback`, `status`, `created_at`)
- `messages` (`message_id`, `project_id`, `task_id`, `sender`, `receiver`, `message_type`, `payload_ref`, `correlation_id`, `summary`, `created_at`)
- `audit_events` (`event_id`, `project_id`, `entity_type`, `entity_id`, `event_type`, `actor`, `payload_json`, `created_at`)

*(Итого 9 компактных таблиц с явным `plan_change_proposals` при необходимости — либо хранением предложений в отдельной 10-й таблице `plan_change_proposals`.)*

---

## 8. Архитектурные решения (ADR)

Полный реестр зафиксирован в [`docs/agentic/ADR_INDEX.md`](ADR_INDEX.md):
- **ADR-001:** Сохранение неизменности `ACP Core 2.0.0` и `SPU Core 0.2.0`; изоляция агентского слоя в `spu/spu-agentic/`.
- **ADR-002:** Разделение `TaskPlan` (устойчивая структура задач) и `Assignment` (сменяемая привязка исполнителей с историей).
- **ADR-003:** Ортогональное разделение `ExecutorType` и `ExecutionMode` (`REAL` / `SIMULATED`).
- **ADR-004:** Введение стадий `SUBMITTED` и `UNDER_REVIEW`, выделение самостоятельных записей `Review` и `Revision`, необратимость `COMPLETED` для версии задачи.
- **ADR-005:** Гибридная модель координации + Blackboard-реестр артефактов + адаптивное перепланирование через `PlanChangeProposal` с версионированием `TaskPlan`.
- **ADR-006:** Явное разграничение AI-агентов и ACP `ComputationBlock` (вызов ACP только как `ACP_PRIMITIVE`/`TOOL` через `SpuExecutor`/`safe_invoke()`).
- **ADR-007:** Абстракция `StateStore` с реализациями `InMemoryStore` (тесты) и `SqliteStateStore` (runtime, Python stdlib) + канонический JSON-экспорт.
- **ADR-008:** Стратегия честной демонстрации (в M4 первичные прогоны явно маркируются как `SIMULATED`, детерминированные математические/структурные проверки — как `(ACP_PRIMITIVE, REAL)` / `(TOOL, REAL)`).

---

## 9. Обновлённая дорожная карта `M0–M6`

| Этап | Название | Статус | Ключевой результат |
| --- | --- | --- | --- |
| **M0** | Architecture Discovery | **ПРИНЯТ** | Аудит Remix, проверка базовых тестов (`20+12+15`), границы наследуемого ядра |
| **M1** | Research and Architecture | **DONE** *(консолидирован в M2 Baseline)* | Данный отчёт, `ADR_INDEX.md`, согласованная модель `TaskPlan`/`Assignment`, 9-состояний FSM, `StateStore` |
| **M2** | Core Contracts | Не начат *(SPEC ALIGNED)* | Пакет `spu/spu-agentic/` (`contracts/`, `bridge/`), валидатор `PlanValidator`, проекция в `StructureModel`, юнит-тесты контрактов |
| **M3** | Minimal Agentic Engine | Не начат | `StateStore` (`InMemory` + `SQLite`), реестры, 9-состояний FSM, `Coordinator`, `VerificationManager`, `HumanController`, юнит-тесты *(динамический движок `PlanChangeProposal` вынесен за базовый цикл)* |
| **M4** | Demonstration | Не начат | Сценарий `GEOM-RESEARCH-001` (Эксперимент A vs Эксперимент B, цикл `NEEDS_REVISION`, переназначение без мутации `TaskPlan`, реальный `ACP_PRIMITIVE`-чек) |
| **M5** | Workbench UI | Не начат | Маршруты `/api/agentic/*` в `server.ts` и раздел Agentic Workspace в `src/` рядом с SPU `0.2.0` |
| **M6** | Verification | Не начат | Полный прогон всех тестов (`acp-core`, `spu`, `acp-spu`, `spu-agentic`, `tsc`, `vite build`, проверка в браузере), аудит неизменности ядра, синхронизация документации и корневых метаданных |

---

## 10. Критерии завершения M1

M1 считается завершённым, когда подтверждены следующие пункты:
1. Проведён сравнительный анализ актуальных подходов (LangGraph, AutoGen/Magentic-One → Microsoft Agent Framework, CrewAI, Semantic Kernel/Process FW, Google ADK, OpenAI Agents SDK, Blackboard) с отделением проверенных фактов от выводов и гипотез и ссылками на источники.
2. Зафиксирована выбранная гибридная архитектура и схема основных сущностей (включая разделение `TaskPlan`/`Assignment`, `ExecutorType`/`ExecutionMode`, `Review`/`Revision`).
3. Определён конечный автомат задачи с промежуточными стадиями `SUBMITTED` и `UNDER_REVIEW` и необратимостью `COMPLETED`.
4. Описан протокол адаптивного перепланирования (`PlanChangeProposal` → `PlanValidator` → авторизация → `TaskPlan v(k+1)`).
5. Выбрана и обоснована минимальная архитектура хранения состояния (`StateStore`: `InMemoryStore` + `SqliteStateStore`).
6. Зафиксированы ADR-001…ADR-008 и единая дорожная карта `M0–M6`.
7. Подтверждено отсутствие изменений в `acp-core/`, `spu/spu-core/` и отсутствие преждевременного кода движка M2.
