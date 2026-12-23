# SPU Framework 0.2.0 — Freeze Record

- **Freeze Status:** **FROZEN (Stable Architectural Baseline)**
- **Date Recorded:** `2026-12-23T00:28:12-08:00`
- **SPU Core Version:** `0.2.0` (`spu/spu-core/`)
- **ACP Core Baseline:** `2.0.0` (`acp-core/`, byte-for-byte unmodified)
- **Repository Revision Anchor:** Git is not initialized in this workspace (`git status` -> `fatal: not a git repository`), so version tagging is unavailable. Immutability is anchored via the SHA-256 baseline manifest recorded in `docs/SPU_020_BASELINE_MANIFEST.md`.

---

## 1. Frozen Architectural Baseline

1. **Level 1 — ACP Core `2.0.0` (`acp-core/`):** Universal deterministic computation contract (`BlockSpec`, `ComputationBlock`, `ComputationReport`, `Status`, `DiagnosticItem`, `CheckOutcome`, `safe_invoke()`). Unmodified.
2. **Level 2 — SPU Core `0.2.0` (`spu/spu-core/`):** Domain-neutral structural task constructor (`StructureModel`, `ParameterRegistry`, `ConstraintSpec`), pluggable registries (`StructuralModelRegistry`, `PrimitiveRegistry`, `DomainRegistry`), generic/compatibility validation, `SpuExecutor`, and `SpuExecutionResult`. Zero CPM imports or domain math.
3. **Level 3 — Domain Packages (`spu/spu-structural-dag/`, `spu/spu-examples/*`):**
   - `structural.dag` (`DirectedGraphAdapter`) and `structural.entity_relation` (`EntityRelationAdapter`)
   - `spu.cpm_schedule` (Industrial SPU, preserving `SPU-001` golden vector)
   - `simple.structure_summary` (Generic Structural)
   - `digital.workflow_check` (Digital SPU)
   - `custom.attribute_audit` (Custom Extension)
4. **Level 4 — Application Layer (`server.ts`, `src/`):** Express bridge spawning `spu/spu_workbench.py` (plus legacy `acp_spu.cli`) and React + TypeScript SPU Workbench.

---

## 2. Verification Summary at Freeze Time

- **ACP Core Baseline Tests (`acp-core/tests`):** `20/20 PASSED` (`0.007s`)
- **SPU Framework 0.2.0 Tests (`spu/tests`):** `12/12 PASSED` (`0.012s`)
- **Legacy ACP-SPU 0.1.0 Tests (`acp-spu/tests`):** `15/15 PASSED` (`0.059s`)
- **TypeScript (`npm run lint` / `tsc --noEmit`):** `0` errors
- **Frontend Production Build (`npm run build` / `vite build`):** Passed (`566ms`, `1668` modules -> `dist/`)
- **ACP Core Integrity:** `diff -rq /tmp/acp-core/acp-core ./acp-core` = `NO_DIFF`
- **SPU Core Domain Independence:** `grep` confirms zero CPM/domain imports inside `spu/spu-core/src/`

---

## 3. Freeze Governance Rules

1. **Do not modify `acp-core/`.**
2. **Do not make breaking changes to `spu/spu-core/` public contracts or introduce domain/vendor-specific logic into `spu_core`.**
3. **Keep Industrial CPM (`spu.cpm_schedule`) and legacy `/api/spu/evaluate` intact** as working domain examples and backward-compatibility paths.
4. **Implement Agentic SPU `0.3.0` strictly as a separate domain package/extension layered above frozen SPU Core `0.2.0` and ACP Core `2.0.0`.**

---

## 4. Known 0.2.0 Baseline Limitations

- Automated cross-model structure conversion (`supports_conversion`) has contract flags without concrete converter adapters.
- Non-CPM `ExecutionView` visualizations render structured summary cards and JSON payloads rather than domain-specific custom diagrams.
- Educational SPU, Research SPU, and multi-step `WorkflowChain` orchestrators are outside `0.2.0` scope.
