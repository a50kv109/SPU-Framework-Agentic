# Agentic SPU 0.3.0 — Geometric Research Team Demonstration Spec

**Status:** M1 Demo Specification (Target implementation: M3)  
**Execution Mode in 0.3.0 Prototype:** `SIMULATED` (explicitly marked `ExecutionMode.SIMULATED`; deterministic coordination without claiming live LLM reasoning)

---

## 1. Research Objective

- **Project ID:** `GEOM-RESEARCH-001`
- **Title:** `Geometric Research Team — Square & Circle Relationship`
- **Objective:**  
  *"Investigate a geometric relationship involving a square and a circle, formulate mathematical hypotheses, construct geometric representations, verify the results and prepare a research report."*
- **Scope:** Compare inscribed and circumscribed circle–square configurations, track geometric invariants, derive algebraic descriptions, surface alternative formulations, independently verify consistency, and synthesize findings with explicit epistemic classification.

---

## 2. Functional Roles & Expected Artifacts

| Task ID | Role (`RoleType`) | Responsibilities | Dependencies | Output Artifact |
| :--- | :--- | :--- | :--- | :--- |
| `T1_GEOMETRY` | `GEOMETRIC_MODEL_BUILDER` | Define square vertices, side length $s$, center $(0,0)$, inscribed/circumscribed circle radii, coordinates, and explicit geometric assumptions/invariants. | None | `geometric_model.json` |
| `T2_MATH` | `MATHEMATICIAN` | Formulate algebraic equations for radii $r_{in} = s/2$ and $r_{out} = s\sqrt{2}/2$, area/perimeter ratios, and analytical derivations referencing `geometric_model.json`. | `T1_GEOMETRY` | `mathematical_analysis.json` |
| `T3_RESEARCH` | `RESEARCHER` | Explore alternative formulations (polar/parametric representation, coordinate transformation, discrete approximation), propose additional hypotheses, and list unresolved questions. | `T1_GEOMETRY` *(runs in parallel with `T2_MATH` when >=2 executors are available)* | `research_notes.json` |
| `T4_VERIFY` | `VERIFIER` | Independently inspect `geometric_model.json`, `mathematical_analysis.json`, and `research_notes.json`; check consistency, numerical invariants, and unsupported assumptions; trigger `NEEDS_REVISION` if a contradiction or gap is seeded/detected. | `T2_MATH`, `T3_RESEARCH` | `verification_report.json` |
| `T5_SYNTHESIS` | `SYNTHESIZER` | Combine all validated artifacts and verification findings into the final structured research report with full artifact provenance. | `T4_VERIFY` | `final_research_report.json` |

---

## 3. Team Topologies Supported

1. **Single-Agent Multi-Role Mode (`1` AI Executor):**
   - One `AI_AGENT` (`exec.polymath.sim`) registers capabilities spanning geometry, math, research, verification, and synthesis.
   - `WorkflowCoordinator` assigns `T1 -> T2 -> T3 -> T4 -> T5` sequentially, switching `assigned_role` per task and recording distinct role provenance on every artifact.
2. **Four-Agent Collaborative Team Mode (`4+` Executors):**
   - Distinct executors (`exec.geometer.sim`, `exec.mathematician.sim`, `exec.researcher.sim`, `exec.verifier.sim`, plus optional `exec.synthesizer.sim` / `exec.acp_math_checker`).
   - After `T1_GEOMETRY` completes, `T2_MATH` and `T3_RESEARCH` become `READY` simultaneously and execute in parallel (`parallel_wave`).
3. **Revision Loop Demonstration:**
   - Configurable scenario (`inject_contradiction=True` or inconsistent assumption in `T1`/`T2` v1): `T4_VERIFY` rejects v1 with `NEEDS_REVISION`, returning `T2_MATH` (or `T1_GEOMETRY`) for revision (`v2`), re-running `T4_VERIFY` (`VALID`), and preserving both `v1` and `v2` artifact versions + provenance before `T5_SYNTHESIS` produces the final report.

---

## 4. Synthesis Epistemic Discipline

`final_research_report.json` must explicitly separate five sections—**never claiming a mathematical theorem has been formally proven merely because a workflow completed**:
1. `verified_facts` — Checks explicitly validated by `VERIFIER` and deterministic numerical evaluations.
2. `mathematical_derivations` — Symbolic/algebraic expressions recorded in `mathematical_analysis.json`.
3. `hypotheses` — Candidate conjectures proposed by `RESEARCHER` requiring further investigation.
4. `unresolved_questions` — Open edge cases or unverified generalizations.
5. `detected_contradictions` — Discrepancies found across `v1`/`v2` iterations or between artifacts.
