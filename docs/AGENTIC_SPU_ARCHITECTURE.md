# Agentic SPU — Architecture (Aligned with M2 Baseline)

- **Статус документа:** `PROPOSED / SPEC ALIGNED` с [`AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md) (**не утверждён** владельцем проекта; для независимой проверки)
- **Статус реализации runtime:** `NOT IMPLEMENTED` (пакет `spu/spu-agentic/` ещё не создан)
- **Замороженный фундамент:** `ACP Core 2.0.0` (`acp-core/`), `SPU Core 0.2.0` (`spu/spu-core/`)
- **Единая дорожная карта:** `M0–M6`

> **Примечание о согласовании:** прежняя редакция этого файла (M1 черновик `0.3.0`, сущности `ResearchProject`/`Workflow`, 10 состояний и этапы `M1–M4`) приведена в полное соответствие с `AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`.

---

## 1. Назначение и архитектурный принцип

**SPU-Framework-Agentic** — специализированный слой над замороженным **SPU Core 0.2.0**, организующий совместную интеллектуальную деятельность разнородных исполнителей (`AI_AGENT`, `HUMAN`, `TOOL`, `ACP_PRIMITIVE`, `EXTERNAL_SERVICE`) вокруг общей цели проекта (`Project`).

Фундаментальный принцип: **план важнее конкретного агента, а выполнение не равно приёмке.** Система разделяет устойчивую версионируемую структуру задач (`TaskPlan`), сменяемые назначения (`Assignment`), версионируемые результаты (`Artifact`) и независимую проверку (`Review` / `Revision`).

---

## 2. Строгое разделение слоёв

| Слой | Путь / граница | Ответственность | Запрещённые зависимости |
| :--- | :--- | :--- | :--- |
| **1. ACP Core (`2.0.0`)** | `acp-core/` *(IMPLEMENTED, unmodified)* | Детерминированный контракт `ComputationBlock`, `BlockSpec`, `ComputationReport`, `Status`, `safe_invoke()`, `config_fingerprint`. | Нет агентов, LLM-SDK и координации задач. |
| **2. SPU Core (`0.2.0`)** | `spu/spu-core/` *(IMPLEMENTED, frozen)* | Доменно-нейтральные `StructureModel`, `ParameterSpec`, `ConstraintSpec`, реестры, `validate_generic_structure()`, `SpuExecutor`. | Нет агентов, LLM-SDK и доменной математики. |
| **3. SPU Domain Extensions (`0.2.0`)** | `spu/spu-structural-dag/`, `spu/spu-examples/*` *(IMPLEMENTED)* | Адаптеры `DirectedGraphAdapter` / `EntityRelationAdapter` и готовые примитивы (`spu.cpm_schedule`, `simple.structure_summary`, `digital.workflow_check`, `custom.attribute_audit`). | Не изменяют `acp-core/` и `spu/spu-core/`. |
| **4. Agentic SPU Layer** | `spu/spu-agentic/` *(NOT IMPLEMENTED, целевой слой M2–M4)* | 8 основных сущностей Уровня A (`Project`, `TaskPlan`, `Task`, `Assignment`, `Executor`, `Artifact`, `Review`, `Revision`), контракты `PlanChangeProposal`, инфраструктурный `EventLog`, интерфейс `StateStore`, FSM (9 состояний), `PlanValidator`, `Coordinator`, `VerificationManager`, `HumanController`. | Не изменяет `acp-core/` и `spu/spu-core/`; не импортирует vendor LLM-SDK внутрь доменных сущностей. |
| **5. Executor Adapters** | `spu/spu-agentic/src/spu_agentic/adapters/` *(NOT IMPLEMENTED)* | Реализации `ExecutorAdapter` для `SIMULATED` AI-ролей, `ACP_PRIMITIVE` (через `SpuExecutor`), `TOOL` (allowlist Python), `HUMAN` и (позже) `ServerLlmAdapter` (`AI_AGENT`, `REAL`). | Обязаны разделять `ExecutorType` и `ExecutionMode`; никаких произвольных shell-команд. |
| **6. Application Layer** | `server.ts`, `src/` *(SPU 0.2.0 IMPLEMENTED; Agentic UI — M5)* | Express-мост и React Workbench. Будущие маршруты `/api/agentic/*` и вкладка Agentic Workspace добавляются отдельно, не ломая SPU `0.2.0`. | Не имитирует backend-переходы состояний на клиенте. |

---

## 3. Почему AI-агент не является ACP `ComputationBlock`

| Измерение | ACP `ComputationBlock` (`ACP_PRIMITIVE`, `REAL`) | AI-агент (`AI_AGENT`, `REAL` / `SIMULATED`) |
| :--- | :--- | :--- |
| **Природа** | Детерминированный, stateless, ограниченный `safe_invoke()`. | Вероятностный, контекстный, итеративный. |
| **Жизненный цикл** | Один вызов → `ComputationReport`. | Назначение (`Assignment`), исполнение, `SUBMITTED`, проверка (`UNDER_REVIEW`), ревизия (`NEEDS_REVISION`). |
| **Роль в системе** | Проверяемый инструмент / оракул, вызываемый из задачи. | Исполнитель, создающий гипотезы, модели, код или экспертную проверку. |

---

## 4. Компоненты Уровня A (первая рабочая версия)

- **8 основных сущностей:** `Project`, `TaskPlan`, `Task`, `Assignment`, `Executor`, `Artifact`, `Review`, `Revision`.
- **Заложенный контракт эволюции плана:** `PlanChangeProposal` + `PlanChangeOperation` (контракт в **M2**, движок перепланирования — после базового цикла исполнения).
- **Инфраструктура:** append-only `EventLog` (`EventRecord`) и абстракция `StateStore` (`InMemoryStore` для тестов, `SqliteStateStore` на stdlib `sqlite3` WAL для рабочего состояния).
- **Планировщик и валидация:** `PlanValidator` явно проверяет уникальность ID, висячие ссылки и направленные циклы (Kahn/DFS), так как `DirectedGraphAdapter` в SPU Core отключает проверку висячих рёбер в `SpuExecutor.validate_task()`.
- **Контроль качества:** `VerificationManager` с 3 видами проверок (`DETERMINISTIC`, `STRUCTURAL`, `LOGICAL_EXPERT`) и запретом самоподтверждения (`reviewer_executor_id != author_executor_id` в строгой политике).
- **Контроль человека:** `HumanController` (`approve`, `request_revision`, `reject`, `reassign`, `pause`, `cancel`).

### Сознательно отложено (Уровни B / C)
- Динамический движок перепланирования и каскадный `STALE` (Уровень B);
- `Message`-шина и полноценная многоконтурная память (Уровень B/C);
- Внешние экспериментальные концепции `SOL 5.2`, `CSP-0.1`/`TDI`, 14-состояний FSM и аукционы исполнителей (Уровень C).

---

## 5. Разделение этапов M2 и M3

- **M2 — Core Contracts (`NOT IMPLEMENTED`, `NOT APPROVED`):** каркас `spu/spu-agentic/`, контракты 8 сущностей + `PlanChangeProposal` + `EventRecord`, `PlanValidator` (Kahn/DFS + висячие ссылки), протоколы `StateStore` и `ExecutorAdapter`, мост `bridge/spu_bridge.py` (`TaskPlan → StructureModel`), модульные тесты контрактов.
- **M3 — Minimal Agentic Engine (`NOT IMPLEMENTED`):** реализации `InMemoryStore` и `SqliteStateStore` (WAL), исполняемая 9-состояний FSM, `Coordinator`, `VerificationManager`, `HumanController`, адаптеры исполнителей (`SimulatedAgentAdapter`, `AcpPrimitiveAdapter`, `PythonToolAdapter`, `HumanCheckpointAdapter`).

---

## 6. Ключевые инварианты `I1–I11`

Полный перечень и критерии тестов зафиксированы в [`AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md), раздел 10:

1. **Изоляция и целостность (M2/M3):** `acp-core/` и `spu/spu-core/` не изменяются (**I1**); `PlanValidator` отклоняет циклы, пустые/дублирующиеся ID и висячие ссылки (**I2**); `PlanChangeProposal` канонически сериализуется (**I11**).
2. **Честная маркировка и история (M2/M3):** `ExecutorType` и `ExecutionMode` (`REAL` / `SIMULATED`) независимы и пробрасываются в `ArtifactProvenance` (**I3**); переназначение не меняет `TaskPlan.checksum_sha256` (**I4**); артефакты и проверки append-only с `parent_artifact_ids` (**I7**).
3. **Приёмка и контроль циклов (M3):** выполнение ≠ приёмка (**I5**); запрет самоподтверждения при строгой политике (**I6**); `DETERMINISTIC` требует `proof_scope_note` и не снимает `LOGICAL_EXPERT` (**I8**); `COMPLETED` необратим (**I9**); каждый переход пишется в `EventLog`, а лимиты `ProjectLimits` переводят превышение в `FAILED` (**I10**).
