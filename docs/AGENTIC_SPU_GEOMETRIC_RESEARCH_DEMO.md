# Agentic SPU — Geometric Research Demo (`GEOM-RESEARCH-001`)

- **Статус документа:** `PROPOSED / SPEC ALIGNED` с [`AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md`](AGENTIC_SPU_M2_IMPLEMENTATION_BASELINE.md) (**не утверждён** владельцем проекта; для независимой проверки)
- **Статус реализации runtime:** `NOT IMPLEMENTED` (целевой этап **M4**)
- **Каноническая тема:** квадрат со стороной $s$ и вписанная/описанная окружности *(уточнение: ссылки на «2D-ферму под нагрузками» в сторонних обзорах не относятся к этому сценарию)*.

---

## 1. Цель проекта (`Project`)

- **Project ID:** `GEOM-RESEARCH-001`
- **Title:** `Geometric Research Team — Square & Circle Relationship`
- **Objective:** построить геометрическую модель квадрата со стороной $s$ и двух окружностей (вписанной и описанной), сформулировать математические гипотезы о соотношениях радиусов, площадей и периметров, независимо проверить вычисления детерминированными инструментами ACP и сформировать проверенный итоговый отчёт.

---

## 2. Пример `TaskPlan v1` и назначений (`Assignment`)

| Task ID | Задача | Зависимости | Обязательные проверки (`VerificationKind`) | Пример назначения (`ExecutorType`, `ExecutionMode`) | Выходной артефакт |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `T1_GEOM` | Задать вершины квадрата, центр $(0,0)$, $r_{in}$, $r_{out}$ и допущения | — | `STRUCTURAL` | `exec.geometer` (`AI_AGENT`, `SIMULATED`) | `geometric_model.json` |
| `T2_MATH` | Вывести формулы $r_{in}=s/2$, $r_{out}=s\sqrt{2}/2$, отношения площадей и гипотезу для правильного $n$-угольника | `T1_GEOM` | `STRUCTURAL`, `DETERMINISTIC` | `exec.mathematician` (`AI_AGENT`, `SIMULATED`) | `math_hypotheses.json` |
| `T3_ACP_CHECK` | Детерминированно проверить формулы ($s=10, 1, \sqrt{3}$), остатки и валидность графа плана (`digital.workflow_check` через `ACP_PRIMITIVE` + численный чекер формул через `TOOL`) | `T1_GEOM`, `T2_MATH` | `DETERMINISTIC` | `exec.acp_verifier` (`ACP_PRIMITIVE` / `TOOL`, `REAL`) | `acp_check_report.json` *(с `ArtifactProvenance` и `config_fingerprint`)* |
| `T4_REVIEW` | Независимо сопоставить модель, формулы и отчёт ACP; отделить факты от гипотез и зафиксировать `proof_scope_note` | `T2_MATH`, `T3_ACP_CHECK` | `LOGICAL_EXPERT` | `exec.reviewer` (`AI_AGENT`, `SIMULATED`, `!= exec.mathematician`) | `Review` + `verification_report.json` |
| `T5_SYNTH` | Собрать итоговый отчёт с разделением проверенных фактов, выводов, гипотез, открытых вопросов и противоречий | `T4_REVIEW` | `STRUCTURAL` *(при `requires_human_approval=True` — независимый гейт `HUMAN`)* | `exec.synthesizer` (`AI_AGENT`, `SIMULATED`) + гейт `exec.human` (`HUMAN`, `REAL`) | `final_research_report.json` |

---

## 3. Сценарные режимы M4

1. **Позитивный прогон (команда):** независимые роли; `T1_GEOM` → `T2_MATH` → `T3_ACP_CHECK` (`REAL`) → `T4_REVIEW` → `T5_SYNTH`.
2. **Цикл исправления ошибки (`Review → Revision`):** в `T2_MATH` v1 намеренно вносится ошибка (например, $S_{out} = \pi s^2$ вместо $\pi s^2 / 2$). `T3_ACP_CHECK` (`REAL`) фиксирует невязку, `T4_REVIEW` создаёт `Review(NEEDS_REVISION)` и `Revision #1`, `T2_MATH` выпускает `math_hypotheses.json` v2 (`parent_artifact_ids: [v1]`), после повторной проверки формируется финальный отчёт с сохранённой историей `v1 → v2`.
3. **Замена исполнителя:** переназначение задачи через закрытие старого `Assignment` и создание нового без изменения `TaskPlan.checksum_sha256`.
4. **Сравнительные эксперименты M4 (проверка гипотезы о пользе MAS):**
   - **Эксперимент A:** один AI-исполнитель с тем же набором детерминированных инструментов ACP;
   - **Эксперимент B:** несколько специализированных ролей под координацией Agentic SPU.
   - При сопоставимых ограничениях по шагам, вызовам и бюджету сравниваются: корректность результата, выявление внесённых ошибок, стоимость и воспроизводимость.

---

## 4. Эпистемическая дисциплина итогового отчёта

`final_research_report.json` строго разделяет: `verified_facts` (только реально проверенные утверждения), `mathematical_derivations`, `hypotheses`, `unresolved_questions` и `detected_contradictions`. Завершение задачи **не** означает формальное доказательство теоремы; численная проверка ACP всегда сопровождается `proof_scope_note`.
