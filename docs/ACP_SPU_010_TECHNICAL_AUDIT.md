# ACP-SPU 0.1.0 — Technical Audit Report

**Audit Date:** 2026-12-23  
**Scope:** Independent source inspection, architectural boundary check, ACP Core 2.0 integration verification, computational verification, Express-Python bridge verification, UI code audit, and defect remediation for **ACP-SPU 0.1.0**.

---

## 1. Overall Audit Conclusion

**PASS (with 4 defects identified and fixed during audit; 1 environment packaging limitation documented).**

ACP-SPU `0.1.0` is a genuine, deterministic, stateless Python domain package (`spu.cpm_schedule`) built directly on top of an unmodified copy of **ACP Core 2.0.0** (`acp-core/`). The Express server (`server.ts`) bridges HTTP requests directly to Python (`python3 -B -m acp_spu.cli`) using `acp_core.safe_invoke()`, and the React + TypeScript frontend consumes the resulting `ComputationReport` without duplicating or simulating ACP Core or CPM logic in TypeScript.

---

## 2. Complete Source Code Inventory

### 2.1 ACP Core 2.0.0 (Unmodified Dependency)
- `acp-core/pyproject.toml` — Package metadata (`name = "acp-core"`, `version = "2.0.0"`, zero third-party runtime dependencies).
- `acp-core/README.md` — Upstream ACP Core 2.0 documentation.
- `acp-core/src/acp_core/__init__.py` — Public API exports (`BlockSpec`, `ComputationBlock`, `ComputationReport`, `CheckOutcome`, `DiagnosticItem`, `safe_invoke`, `derive_status`, etc.).
- `acp-core/src/acp_core/versions.py` — `CORE_VERSION = "2.0.0"`, `CONTRACT_VERSION = "2.0.0"`, `SemVer`, `is_contract_compatible()`.
- `acp-core/src/acp_core/statuses.py` — `ExecutionOutcome`, `InputValidity`, `DomainEvaluation`, `Status`, `derive_status()`.
- `acp-core/src/acp_core/models.py` — `BlockKind`, `CheckSeverity`, `DiagnosticCategory`, `DiagnosticLevel`, `ToleranceSpec`, `BlockSpec`, `CheckOutcome`, `DiagnosticItem`, `ComputationReport`, `StepRecord`.
- `acp-core/src/acp_core/validation.py` — Strict JSON validation, non-finite scanning (`NaN`, `±Infinity`), `bool` rejection, `approx_equal()`, `canonical_json()`, `compute_config_fingerprint()`.
- `acp-core/src/acp_core/invocation.py` — `ComputationBlock` protocol and `safe_invoke()` execution boundary.
- `acp-core/tests/test_acp_core.py` — 20 baseline contract unit tests.

### 2.2 ACP-SPU 0.1.0 Python Domain Package
- `acp-spu/pyproject.toml` — Declares `name = "acp-spu"`, `version = "0.1.0"`, `dependencies = ["acp-core>=2.0.0,<3.0.0"]`.
- `acp-spu/src/acp_spu/__init__.py` — Package exports (`SpuCpmScheduleBlock`, `DEFAULT_SPU_SPEC`, `SpuConfig`, `SpuNetworkInput`, etc.).
- `acp-spu/src/acp_spu/models.py` — **Module A (Input Adapter)** and immutable dataclasses (`ActivityInput`, `SpuNetworkInput`, `SpuConfig`, `ActivityScheduleRecord`, `parse_network_input()`, `parse_spu_config()`).
- `acp-spu/src/acp_spu/validation/cycle_detector.py` — Deterministic 3-color DFS cycle and self-dependency detector (`detect_cycles()`).
- `acp-spu/src/acp_spu/validation/network_validator.py` — **Module B (Structure Builder)** (`build_graph()`) and **Module C (Network Validator)** (`validate_network()`).
- `acp-spu/src/acp_spu/engines/topology_engine.py` — **Module D (Topology Engine)** (`topological_sort()` using Kahn's algorithm with min-heap lexicographical tie-breaking).
- `acp-spu/src/acp_spu/engines/cpm_engine.py` — **Module E (CPM Engine)** (`compute_cpm()` forward/backward passes, `ES`/`EF`/`LS`/`LF`/`TF`/`FF`, critical activity detection, deterministic critical path enumeration, overflow guard).
- `acp-spu/src/acp_spu/reporting/report_generator.py` — **Module F (Report Generator)** (`build_computation_report()`).
- `acp-spu/src/acp_spu/block.py` — **Module G (ACP Contract Interface)** (`SpuCpmScheduleBlock`, `DEFAULT_SPU_SPEC`).
- `acp-spu/src/acp_spu/cli.py` — JSON CLI entrypoint (`evaluate`, `passport`, `test`) invoking `safe_invoke()`.
- `acp-spu/src/acp_spu/schemas/{input.json,config.json,output.json}` — JSON Schemas for input, configuration, and payload contracts.
- `acp-spu/examples/rotor_manufacturing.json` — Reference SPU-001 scenario.
- `acp-spu/tests/golden_vectors/spu_001.json` — 10 golden test vectors covering SPU-001 and all 5 ACP statuses.
- `acp-spu/tests/{test_validation.py,test_cpm.py,test_golden_vectors.py}` — 15 domain, contract, and golden-vector tests.

### 2.3 Express-to-Python Bridge & Frontend Application
- `server.ts` — Express server on port 3000 spawning `python3 -B -m acp_spu.cli` with `PYTHONPATH=acp-core/src:acp-spu/src`, 10s timeout handling, Vite middleware in dev, static `dist/` serving in production.
- `src/types/spu.ts` — TypeScript data interfaces mirroring ACP-SPU JSON contracts (no computation logic).
- `src/App.tsx` — Top-level workbench coordinating API calls (`/api/spu/evaluate`, `/api/spu/passport`, `/api/spu/examples`, `/api/spu/run-tests`) and 5 workspace sections.
- `src/components/ActivityEditor.tsx` — Activity/dependency CRUD, preset loader, JSON import/export, config toggles.
- `src/components/NetworkGraph.tsx` — Interactive SVG DAG visualization (topological layering, critical path edges, cycle edges, zoom/selection).
- `src/components/CpmTimelineChart.tsx` — Schedule horizon & Total Float waterfall chart.
- `src/components/EngineeringReportView.tsx` — `ComputationReport` envelope, checks matrix, diagnostics log, canonical JSON copy/download.
- `src/components/PassportView.tsx` — `BlockSpec` passport, JSON schemas viewer, live Python `unittest` runner UI.
- `src/components/StatusReadout.tsx` — Unboxed semantic ACP status display.

---

## 3. ACP Core 2.0 Integration Verification

1. **Unmodified Baseline:** `diff -rq /tmp/acp-core/acp-core ./acp-core` returned exit code `0` with zero differences. All 20 tests in `acp-core/tests/test_acp_core.py` pass.
2. **Import Mechanism:** Because `pip`/`setuptools` are not installed in this container environment, both packages are resolved via explicit `PYTHONPATH=acp-core/src:acp-spu/src` (used both in test commands and in `server.ts` `ACP_PYTHONPATH`).
3. **Exact Public Imports in `acp-spu/src/acp_spu/block.py`:**
   ```python
   from acp_core import (
       CONTRACT_VERSION, CORE_VERSION, BlockKind, BlockSpec, ComputationReport,
       DiagnosticCategory, DiagnosticItem, DiagnosticLevel, DomainEvaluation,
       ExecutionOutcome, InputValidity, Status, ToleranceSpec,
   )
   ```
   And in `acp-spu/src/acp_spu/cli.py`:
   ```python
   from acp_core import CONTRACT_VERSION, CORE_VERSION, safe_invoke
   ```
4. **Protocol Conformance:** Runtime check `isinstance(SpuCpmScheduleBlock(), ComputationBlock)` returns `True`. `DEFAULT_SPU_SPEC` sets `id="spu.cpm_schedule"`, `domain="spu"`, `block_version="0.1.0"`, `contract_version=CONTRACT_VERSION` (`"2.0.0"`), `kind=BlockKind.EVALUATOR`, `deterministic=True`, `stateless=True`.
5. **Safe Invocation & No TypeScript Simulation:** All schedule computation is executed inside Python via `safe_invoke(SpuCpmScheduleBlock(), input_data, config, include_config_fingerprint=True)`. No TypeScript CPM or ACP contract logic exists.

---

## 4. Computational Verification (SPU-001 Benchmark)

Executed directly via `safe_invoke(SpuCpmScheduleBlock(), spu_001, SpuConfig())`:
- **Status:** `VALID` (`COMPLETED` / `VALID` / `VALID`)
- **Project Duration:** `11.0` days (Expected: `11`)
- **Critical Path:** `[["A", "B", "D", "E"]]` (Expected: `A -> B -> D -> E`)

| ID | Name | Dur | ES | EF | LS | LF | TF | FF | Critical | Expected |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `A` | Preparation | 3 | 0.0 | 3.0 | 0.0 | 3.0 | 0.0 | 0.0 | `true` | Match (`TF=0`, Critical) |
| `B` | Shaft machining | 5 | 3.0 | 8.0 | 3.0 | 8.0 | 0.0 | 0.0 | `true` | Match (`TF=0`, Critical) |
| `C` | Blade manufacturing | 4 | 3.0 | 7.0 | 4.0 | 8.0 | 1.0 | 1.0 | `false` | Match (`TF=1`, Non-critical) |
| `D` | Assembly | 2 | 8.0 | 10.0 | 8.0 | 10.0 | 0.0 | 0.0 | `true` | Match (`TF=0`, Critical) |
| `E` | Inspection | 1 | 10.0 | 11.0 | 10.0 | 11.0 | 0.0 | 0.0 | `true` | Match (`TF=0`, Critical) |

Reproducibility verified: repeated invocations produce byte-identical `report.to_json()` output, and reversing activity input order produces identical CPM results (`test_input_order_invariance`).

---

## 5. Defects Identified & Remediated

| Severity | Component | Defect Description | Fix Applied |
| --- | --- | --- | --- |
| **HIGH** | `src/components/ActivityEditor.tsx` | Table row used `key={`${idx}-${act.id}`}`. Editing an activity ID changed the React key on every keystroke, unmounting the row and losing input focus. | Changed row key to stable `key={idx}`. |
| **MEDIUM** | `acp-spu/src/acp_spu/cli.py` | `cmd_evaluate()` called `req.get("input", req)` without checking `isinstance(req, dict)`, causing `AttributeError` when JSON input was a list or scalar (`[]`) instead of letting `safe_invoke()` return `INVALID_INPUT`. Also `include_config_fingerprint=True` was omitted. | Guarded `isinstance(req, dict)` and enabled `include_config_fingerprint=True` in `safe_invoke()`. Added regression test `test_cli_non_dict_input_and_config_fingerprint`. |
| **MEDIUM** | `server.ts` | Malformed JSON bodies sent to `/api/spu/evaluate` fell through to Express's default HTML error handler instead of returning structured JSON. Also `/api/spu/run-tests` parsed `spuRes.stdout` without checking for empty output. | Added JSON `SyntaxError` middleware returning HTTP `400` JSON and guarded empty `spuRes.stdout` in `/api/spu/run-tests`. |
| **LOW** | `src/components/NetworkGraph.tsx` | `<g key={node.id}>` would emit React duplicate-key warnings while editing/testing duplicate activity IDs in the UI. | Updated node key to `${node.id}-${node.layer}-${node.row}`. |
