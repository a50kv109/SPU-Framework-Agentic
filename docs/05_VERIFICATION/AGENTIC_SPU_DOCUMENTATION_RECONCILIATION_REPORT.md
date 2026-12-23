# Agentic SPU — Documentation Reconciliation Report

- **Статус отчёта:** `FOR INDEPENDENT REVIEW` (**не утверждён** владельцем проекта; M2 **не утверждён** и **не начат**)
- **Репозиторий:** `SPU-Framework-Agentic` (`https://github.com/a50kv109/SPU-Framework-Agentic`)
- **Кандидат единого источника истины:** `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` (`PROPOSED / FOR INDEPENDENT REVIEW`)
- **Неизменяемая база:** `ACP Core 2.0.0` (`acp-core/`), `SPU Core 0.2.0` (`spu/spu-core/`, frozen)
- **Дата сверки:** 2026-12-23

---

## 1. Цель и границы проверки

Цель работы — устранить расхождения между документами Agentic SPU и привести документационную базу к единой модели уровня A (`M2 Implementation Baseline`) для независимой проверки ChatGPT и последующего решения владельца проекта.

**Соблюдённые ограничения:**
- Исходный репозиторий `SPU-Framework-`, а также `acp-core/` (`2.0.0`), `spu/spu-core/` (`0.2.0`), `spu/spu-structural-dag/`, `spu/spu-examples/`, `acp-spu/`, `server.ts`, `src/` **не изменялись**.
- Пакет `spu/spu-agentic/` и исполняемый Agentic runtime **не создавались**; реализация M2 и M3 **не начиналась**.
- Старые документы не удалялись; legacy-файлы `0.1.0` (`ARCHITECTURE.md`, `SPECIFICATION.md`, `index.html`, `package.json`, `metadata.json`) сохранены до этапа M6.
- Ни одному документу **не присвоен** статус `APPROVED` / `Accepted`.
- Результаты тестов в ходе этой чисто документационной правки **не выдумывались и не перезапускались** (упомянутые прогоны `20/20`, `12/12`, `15/15`, `tsc --noEmit` относятся к этапу M0).

---

## 2. Обнаруженные проблемы

1. **Преждевременные формулировки утверждения (`APPROVED` / `Accepted` / `Принято` / `одобрено архитектурно`):**
   - В `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` стоял статус `ACTIVE BASELINE`, а в таблице решений `D1–D11` — `Принято`.
   - В `docs/AGENTIC_SPU_CONTRACT.md` строка статуса содержала `одобрено архитектурно`.
   - В `docs/agentic/ADR_INDEX.md` все 8 записей `ADR-001…ADR-008` имели статус `Accepted in M2 Baseline`.
   - В `README.md`, `PROJECT_STATUS.md`, `ROADMAP.md` не хватало явного указания `NOT APPROVED` для M2 Baseline.
2. **Недосказанность по неизменяемости `TaskPlan` и `Task.status`:**
   - В `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` сущность `Task` содержит поле `status: TaskStatus = TaskStatus.PENDING`, и одновременно `TaskPlan.checksum_sha256` описывался как SHA-256 от `(tasks + dependencies)` без оговорки, что runtime-статус исключается из контрольной суммы и обновляется отдельно через `StateStore.update_task_status(...)`.
   - В `docs/AGENTIC_SPU_CONTRACT.md` это различие также не было явно зафиксировано.
3. **Неполная согласованность по инвариантам `I1–I11` и границе M2 / M3:**
   - В `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md` таблица `I1–I11` не содержала отдельной колонки этапа проверки (`M2` vs `M3`).
   - В `docs/AGENTIC_SPU_ARCHITECTURE.md` раздел 5 содержал 4 обобщённых пункта вместо явного сопоставления с `I1–I11` и явного разделения M2/M3.
   - В `docs/AGENTIC_SPU_CONTRACT.md` и `docs/AGENTIC_SPU_EXECUTION_MODEL.md` отсутствовала явная трассировка к инвариантам `I1–I11`.
   - В `ROADMAP.md` для M2 были перечислены `I1–I3, I8, I11`, но для M3 не были явно перечислены `I4–I7, I9–I10` (и разделение `I8` на контракт vs приёмку).
4. **Мелкие пропуски в профильных документах:**
   - В `docs/AGENTIC_SPU_EXECUTION_MODEL.md` не были явно отражены `StateStore`, значения `Revision.status` (`OPEN | RESOLVED | SUPERSEDED`) и ортогональные оси `ExecutorType × ExecutionMode`.
   - В `docs/AGENTIC_SPU_CONTRACT.md` отсутствовало перечисление значений `Revision.status`, `version` / `canonical_json` для `Artifact`, явный пункт о `StateStore` и уточнение, что `APPROVED` внутри `PlanChangeProposal.status` — это значение будущего runtime-перечисления, а не статус документа.
   - В `docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md` требовалось уточнить, что `T3_ACP_CHECK` сочетает `digital.workflow_check` (`ACP_PRIMITIVE`) и детерминированный чекер формул (`TOOL`), а гейт `HUMAN` на `T5_SYNTH` срабатывает при `requires_human_approval=True`.
   - В `README.md` (диаграмма раздела 8) метка `[BASELINE READY]` на `T3_ACP_CHECK` могла восприниматься как готовность готового блока геометрической проверки вместо связки `SpuExecutor` + будущий чекер формул.
5. **Устаревшие формулировки из более ранних поколений архитектуры (устранённые при предыдущей сверке и проверенные в этой):**
   - `ResearchProject`, `Workflow`/`WorkflowEdge`, `WorkflowCoordinator`, `GEOMETRIC_MODEL_BUILDER`, 10-состояний FSM (`CREATED`/`READY`/`RUNNING`/`WAITING`/`REJECTED` и откат `COMPLETED → NEEDS_REVISION`), метки `0.3.0` и этапы `M1–M4`.
6. **Архивные особенности `docs/agentic/M1_RESEARCH_AND_ARCHITECTURE.md` (файл сохранён без переписывания):**
   - Документ помечен как архивное исследование M1 со ссылкой на M2 Baseline; в нём сохраняется исходное изложение M1 (в том числе перечисление `PlanChangeProposal.status: ... APPROVED ...` как runtime-статуса предложения и ссылка на этапы M1–M6). Вся актуальная терминология зафиксирована в M2 Baseline и согласованных документах.

---

## 3. Выполненные исправления

1. **`docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`:**
   - Статус изменён на `PROPOSED / FOR INDEPENDENT REVIEW` (**не утверждён** владельцем проекта).
   - Статусы решений `D1–D11` заменены с `Принято` на `PROPOSED` (`PROPOSED (план M4)` для `D11`).
   - Уточнено, что `Task.status` в dataclass — начальное значение (`PENDING`), а live runtime-состояния FSM хранятся отдельно через `StateStore.update_task_status(...)`; `TaskPlan.checksum_sha256` считается по описаниям задач без runtime `status`.
   - Уточнено, что `APPROVED` в `PlanChangeProposal.status` — runtime-статус предложения, а не статус документа.
   - В таблицу инвариантов `I1–I11` добавлена колонка этапа проверки (`M2`, `M3`, `M2 + M3`).
   - В разделе 11 зафиксировано: реализация M2 не утверждена и не начата.
2. **`docs/AGENTIC_SPU_CONTRACT.md`:**
   - Статус переведён в `PROPOSED / SPEC ALIGNED` (удалено `одобрено архитектурно`).
   - Добавлены уточнения по `TaskPlan.checksum_sha256`, `Task.status`, `Artifact.version`/`canonical_json`, `Review.proof_scope_note`, `Revision.status` (`OPEN | RESOLVED | SUPERSEDED`), `PlanChangeProposal.status` (runtime enum) и `StateStore`.
   - Добавлены раздел совместимости с `ACP Core 2.0.0` и `SPU Core 0.2.0` и явное сопоставление с `I1–I11` и разделением M2/M3.
3. **`docs/AGENTIC_SPU_EXECUTION_MODEL.md`:**
   - Статус переведён в `PROPOSED / SPEC ALIGNED` (убрано слово «утверждённую» для 9-состояний FSM).
   - Добавлены пункты о `StateStore` (`InMemoryStore` / `SqliteStateStore` в M3, протокол в M2), `Revision.status` (`OPEN → RESOLVED | SUPERSEDED`), ортогональных осях `ExecutorType × ExecutionMode`, `config_fingerprint` и раздел 5 со связью с `I1–I11`.
4. **`docs/AGENTIC_SPU_ARCHITECTURE.md`:**
   - Статус переведён в `PROPOSED / SPEC ALIGNED`.
   - Добавлен отдельный раздел 5 (разделение **M2** и **M3**) и раздел 6 (явное сопоставление с инвариантами **`I1–I11`**).
5. **`docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md`:**
   - Статус переведён в `PROPOSED / SPEC ALIGNED`.
   - Уточнена роль `T3_ACP_CHECK` (`digital.workflow_check` через `ACP_PRIMITIVE` + численный чекер формул через `TOOL`, оба `REAL`, с `ArtifactProvenance` и `config_fingerprint`) и условие срабатывания независимого гейта `HUMAN` на `T5_SYNTH`.
6. **`README.md`:**
   - Бейдж обновлён на `M2_Baseline_Proposed`.
   - В таблицах компонентов, статусов, разделе 8 и разделе 12 явно указано `PROPOSED / NOT APPROVED / NOT IMPLEMENTED`.
   - В диаграмме раздела 8 убрана метка `[BASELINE READY]` с `T3_ACP_CHECK` и явно отмечено `ACP_PRIMITIVE / TOOL / REAL`.
7. **`PROJECT_STATUS.md`:**
   - Заголовок и таблица иерархии документов обновлены: M2 Baseline отмечен как **кандидат** (`PROPOSED / FOR INDEPENDENT REVIEW`, `NOT APPROVED`), добавлена ссылка на этот отчёт.
   - Уточнены строки M0, M1 (`research phase`), M2 (`PROPOSED / SPEC ALIGNED`, `NOT APPROVED`, `NOT IMPLEMENTED`) и распределение проверок `I1–I11` между M2 и M3.
8. **`ROADMAP.md`:**
   - M1 отмечен как исследовательская фаза, кандидат M2 Baseline ожидает независимой проверки и утверждения владельцем.
   - M2 помечен `PROPOSED / SPEC ALIGNED · NOT APPROVED · NOT IMPLEMENTED`.
   - Инварианты явно распределены: M2 (`I1`, `I2`, `I3`, `I8` контракт, `I11`) и M3 (`I1` регрессия, `I4–I7`, `I8` приёмка, `I9–I10`).
9. **`docs/agentic/ADR_INDEX.md`:**
   - Статус набора и всех 8 записей `ADR-001…ADR-008` изменён с `Accepted in M2 Baseline` на `Proposed for M2 Baseline (не утверждено)`.

---

## 4. Изменённые и созданные файлы

- **Создан:**
  - `docs/05_VERIFICATION/AGENTIC_SPU_DOCUMENTATION_RECONCILIATION_REPORT.md`
- **Изменены (документация):**
  - `README.md`
  - `PROJECT_STATUS.md`
  - `ROADMAP.md`
  - `docs/AGENTIC_SPU_ARCHITECTURE.md`
  - `docs/AGENTIC_SPU_CONTRACT.md`
  - `docs/AGENTIC_SPU_EXECUTION_MODEL.md`
  - `docs/AGENTIC_SPU_GEOMETRIC_RESEARCH_DEMO.md`
  - `docs/AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`
  - `docs/agentic/ADR_INDEX.md`
- **Не изменялись:**
  - `acp-core/`, `spu/spu-core/`, `spu/spu-structural-dag/`, `spu/spu-examples/`, `acp-spu/`, `server.ts`, `src/`, `package.json`, `index.html`, `metadata.json`, `ARCHITECTURE.md`, `SPECIFICATION.md`, `docs/SPU_020_*.md`, `docs/agentic/M1_RESEARCH_AND_ARCHITECTURE.md`, `CHANGELOG.md`.

---

## 5. Проверка согласованности по 9 ключевым темам

| Тема | Согласованность | Комментарий |
| :--- | :---: | :--- |
| **`TaskPlan` и `Assignment`** | Высокая | Разделены во всех документах; `TaskPlan` immutable (без runtime `status` в checksum), `Assignment` — append-only история (не более 1 активного на задачу). |
| **`ExecutorType` и `ExecutionMode`** | Высокая | Ортогональные оси (`AI_AGENT \| HUMAN \| TOOL \| ACP_PRIMITIVE \| EXTERNAL_SERVICE` × `REAL \| SIMULATED`) едины во всех документах. |
| **`ArtifactProvenance` и версионирование** | Высокая | 12 обязательных полей provenance, монотонная версия `1, 2, 3…`, `parent_artifact_ids`, SHA-256 от `canonical_json`. |
| **Независимая проверка `Review`** | Высокая | 3 вида `VerificationKind`, 3 решения `ReviewDecision`, `proof_scope_note`, запрет самоподтверждения при строгой политике. |
| **`PlanChangeProposal`** | Высокая | 5 операций `PlanChangeOpKind`; контракт в M2, движок перепланирования вынесен за базовый цикл (Уровень B). |
| **`StateStore`** | Высокая | Протокол в M2; `InMemoryStore` и `SqliteStateStore` (stdlib `sqlite3`, WAL) в M3. |
| **Инварианты `I1–I11`** | Высокая | Полная таблица в M2 Baseline с этапом проверки; согласованные ссылки добавлены в `ARCHITECTURE`, `CONTRACT`, `EXECUTION_MODEL`, `PROJECT_STATUS`, `ROADMAP`. |
| **Разделение M2 и M3** | Высокая | M2 — только контракты, протоколы, `PlanValidator`, `spu_bridge` и тесты; M3 — FSM-движок, `StateStore`, координатор, адаптеры. |
| **Интеграция `ACP Core` и `SPU Core`** | Высокая | `acp-core/` (`2.0.0`) и `spu/spu-core/` (`0.2.0`) заморожены; оговорка про `DirectedGraphAdapter` и собственную проверку Kahn/DFS в `PlanValidator` отражена везде. |

---

## 6. Оставшиеся вопросы (для независимой проверки и решения владельца)

1. **Точная формулировка канонического расчёта `TaskPlan.checksum_sha256`:** в M2 нужно закрепить в реализации `spu_bridge` / `contracts`, какие именно поля `Task` входят в хеш (исключая `status`). Сейчас это согласовано на уровне принципа.
2. **Объём `proof_scope_note` для `STRUCTURAL` и `LOGICAL_EXPERT`:** для `DETERMINISTIC` непустое значение строго обязательно (`I8`); для `STRUCTURAL`/`LOGICAL_EXPERT` стоит решить на ревью, допускается ли пустая строка или нужно краткое пояснение всегда.
3. **Размещение численного чекера формул для `T3_ACP_CHECK` в M4:** будет ли он оформлен как `PythonToolAdapter` (`TOOL`, `REAL`) или как новый внешний `ACP_PRIMITIVE` (`spu-examples/` или внутри `spu-agentic/adapters/`). Не блокирует M2.
4. **Архивный `docs/agentic/M1_RESEARCH_AND_ARCHITECTURE.md`:** содержит историческую терминологию M1. Сохранять как есть с пометкой «архив» (текущий вариант) либо дополнить короткой сноской к разделу 9 после ревью.
5. **Подключение GitHub:** локальная среда в AI Studio не инициализирована как `.git`-репозиторий; публикация обновлённых файлов выполняется через встроенную панель GitHub в AI Studio (см. инструкцию в ответе).

---

## 7. Вывод о готовности к независимой проверке M2

- **Оценка согласованности:** документация `SPU-Framework-Agentic` согласована между всеми активными проектными файлами по всем 9 обязательным пунктам (`TaskPlan`/`Assignment`, `ExecutorType × ExecutionMode`, `ArtifactProvenance`, `Review`, `PlanChangeProposal`, `StateStore`, `I1–I11`, M2 vs M3, интеграция `ACP Core`/`SPU Core`).
- **Статус готовности:** документационная база **готова к независимой проверке ChatGPT** как пакет предложений (`PROPOSED / FOR INDEPENDENT REVIEW`).
- **Статус утверждения и реализации:** M2 **НЕ утверждён**, код `spu/spu-agentic/` **НЕ создан**, реализация **НЕ начата** — ожидание решения владельца проекта.
