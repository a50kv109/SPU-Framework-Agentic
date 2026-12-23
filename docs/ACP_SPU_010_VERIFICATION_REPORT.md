# ACP-SPU 0.1.0 — Verification Report

**Verification Date:** 2026-12-23  
**Environment:** Linux container · Python `3.11.2` · Node.js `v22.24.0` · Vite `8.3.0` · TypeScript `7.0.2`

Status classifications used strictly per audit rules:
- **VERIFIED** — confirmed by actual command execution or direct source inspection.
- **PARTIALLY VERIFIED** — partial execution/inspection evidence exists, but full end-to-end runtime coverage is incomplete.
- **NOT VERIFIED** — not executed in this environment.
- **FAILED** — executed and failed.

---

## 1. Architectural & Dependency Verification Matrix

| Check | Status | Evidence |
| --- | --- | --- |
| ACP Core 2.0.0 unmodified | **VERIFIED** | `diff -rq /tmp/acp-core/acp-core ./acp-core` returned 0 differences. |
| ACP Core `BlockSpec`, `ComputationBlock`, `ComputationReport`, `safe_invoke()` usage | **VERIFIED** | Direct inspection of `acp-spu/src/acp_spu/block.py` and `cli.py`; `isinstance(SpuCpmScheduleBlock(), ComputationBlock)` passed. |
| No TypeScript ACP Core or CPM simulation | **VERIFIED** | Inspected `src/types/spu.ts`, `src/App.tsx`, and all `src/components/*.tsx`; all evaluations call `POST /api/spu/evaluate`. |
| `pip install ./acp-core ./acp-spu` packaging check | **NOT VERIFIED** | `python3 -m pip` and `setuptools` are not installed in the container (`No module named pip`); execution verified via `PYTHONPATH`. |

---

## 2. Test Suite Execution Results

### 2.1 ACP Core 2.0.0 Baseline Suite
- **Command:** `PYTHONPATH=/app/applet/acp-core/src python3 -B -m unittest discover -s /app/applet/acp-core/tests -v`
- **Result:** **VERIFIED** — **20 ran, 20 passed, 0 failed, 0 skipped** (`0.008s`).

### 2.2 ACP-SPU 0.1.0 Domain, Contract & Golden Vector Suite
- **Command:** `PYTHONPATH=/app/applet/acp-core/src:/app/applet/acp-spu/src python3 -B -m unittest discover -s /app/applet/acp-spu/tests -v`
- **Result:** **VERIFIED** — **15 ran, 15 passed, 0 failed, 0 skipped** (`0.191s`).
- **Breakdown of Verified Cases:**
  - Golden vector `SPU-001` (`gv_spu_001_rotor_manufacturing`): **VERIFIED** (`VALID`, duration `11.0`, critical path `A -> B -> D -> E`, `C` TF=`1.0`).
  - All 5 ACP statuses (`VALID`, `DEGRADED`, `VIOLATION`, `INVALID_INPUT`, `ERROR`): **VERIFIED** (asserted across 10 golden vectors in `test_golden_vectors.py` and live via `/api/spu/evaluate`).
  - Duplicate activity IDs (`INVALID_INPUT` / `DUPLICATE_ACTIVITY_ID`): **VERIFIED**.
  - Negative, boolean, `NaN`, `±Infinity` durations (`INVALID_INPUT`): **VERIFIED**.
  - Missing predecessor (`VIOLATION` / `MISSING_PREDECESSOR`, `cpm_executed=False`): **VERIFIED**.
  - Self-dependency (`VIOLATION` / `SELF_DEPENDENCY`, `cpm_executed=False`): **VERIFIED**.
  - Cyclic dependency (`VIOLATION` / `CYCLIC_DEPENDENCY`, `cpm_executed=False`): **VERIFIED**.
  - Disconnected network (`DEGRADED` when `allow_disconnected=True`; `VIOLATION` when `False`): **VERIFIED**.
  - Zero-duration milestone, single-activity network, multiple critical paths: **VERIFIED**.
  - Determinism, input immutability, input-order invariance, and CLI non-dict JSON handling + `config_fingerprint`: **VERIFIED**.

---

## 3. Express-Python Integration & Live API Verification

| Endpoint / Behavior | Status | Observed Result |
| --- | --- | --- |
| `GET /api/spu/passport` | **VERIFIED** | HTTP 200; returned `core_version: "2.0.0"`, `contract_version: "2.0.0"`, `spec.id: "spu.cpm_schedule"`, `deterministic: true`, `stateless: true`. |
| `GET /api/spu/examples` | **VERIFIED** | HTTP 200; returned 5 scenarios including `spu-001` from `rotor_manufacturing.json`. |
| `POST /api/spu/evaluate` (all 5 ACP statuses) | **VERIFIED** | HTTP 200; returned authentic `ComputationReport` JSON for `VALID`, `DEGRADED`, `VIOLATION` (cycle & missing pred), `INVALID_INPUT` (dup, neg, `[]`), and `ERROR` (`1e308` overflow). `config_fingerprint` populated (64-char SHA-256 hex) when `config` is provided. |
| `POST /api/spu/evaluate` (malformed JSON) | **VERIFIED** | HTTP 400; returned JSON `{"error": "Malformed JSON request body: ..."}`. |
| `POST /api/spu/run-tests` | **VERIFIED** | HTTP 200; returned `spu.passed: true` (`15` tests) and `core.passed: true`. |
| 10-second Python subprocess timeout kill path | **PARTIALLY VERIFIED** | Timeout logic (`setTimeout(() => child.kill('SIGKILL'), 10000)`) verified by source inspection in `server.ts`; not fault-injected at runtime. |

---

## 4. Build, Lint & UI Verification

| Check | Status | Observed Result |
| --- | --- | --- |
| TypeScript lint (`npm run lint` / `tsc --noEmit`) | **VERIFIED** | Exit code `0`, zero TypeScript errors. |
| Frontend production build (`npm run build` / `vite build`) | **VERIFIED** | Succeeded; compiled bundle cleanly. |
| Express dev server (`restart_dev_server` on port 3000) | **VERIFIED** | Running and serving API routes on `http://localhost:3000`. |
| Production `NODE_ENV=production node server.ts` startup | **PARTIALLY VERIFIED** | Verified Node `v22.24.0` native TypeScript import compatibility; full production server boot on port 3000 not separately launched because dev server occupies port 3000. |
| UI components & interaction wiring | **PARTIALLY VERIFIED** | Source-verified all components (`ActivityEditor`, `NetworkGraph`, `CpmTimelineChart`, `EngineeringReportView`, `PassportView`) and fixed row-focus unmount bug (`key={idx}`); live headless browser click-through was not executed in this environment. |
