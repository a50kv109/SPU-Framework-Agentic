# ACP-SPU 0.1.0 — Project Passport

## 1. Identity
- **Project Name:** ACP-SPU (Engineering Structural Planning Unit)
- **Package Name:** `acp-spu`
- **Version:** `0.1.0`
- **Block Identifier:** `spu.cpm_schedule`
- **Domain:** `spu`
- **Block Kind:** `EVALUATOR`
- **Execution Guarantees:** `deterministic=True`, `stateless=True`

## 2. Purpose & Scope
`acp-spu` is a deterministic, stateless computational primitive for structural network validation and Critical Path Method (CPM) scheduling over Finish-to-Start Directed Acyclic Graphs (DAGs). It is **not** an autonomous AI agent, scheduler orchestrator, or resource optimizer.

### Scope Included in `0.1.0`
- Formal JSON/dataclass network ingestion and type validation.
- Structural verification (unique IDs, valid predecessor references, non-negative finite durations, self-dependency detection, deterministic cycle detection, source/terminal checks, connectivity checks).
- Deterministic Kahn topological sorting with lexicographic tie-breaking.
- CPM forward/backward passes (`ES`, `EF`, `LS`, `LF`, `TF`, `FF`) and critical path enumeration.
- Machine-readable `ComputationReport` generation via ACP Core 2.0 `safe_invoke()`.
- Interactive Express + React + TypeScript engineering workbench.

### Scope Explicitly Excluded from `0.1.0`
- PERT three-point probabilistic estimation.
- Resource leveling and capacity constraints.
- Non-FS relationship types (SS, FF, SF) or lag/lead offsets.
- Autonomous AI schedule synthesis inside the computational block.

## 3. Architectural Role & Layering
| Layer | Artifact | Role |
| --- | --- | --- |
| Contract Foundation | `acp-core` (`2.0.0`) | Contracts (`BlockSpec`, `ComputationBlock`, `ComputationReport`), status derivation, `safe_invoke()` safety boundary |
| Domain Primitive | `acp-spu` (`0.1.0`) | Domain-specific DAG validation, topology ordering, CPM mathematics, diagnostic/check reporting |
| Runtime Execution Bridge | `server.ts` | Stateless Express HTTP bridge spawning `python3 -B -m acp_spu.cli` |
| Engineering Workbench | `src/` | Interactive UI for editing, DAG/cycle inspection, CPM waterfall/matrix, report & passport verification |

## 4. ACP Core 2.0 Dependency
- **Declared Dependency (`acp-spu/pyproject.toml`):** `acp-core>=2.0.0,<3.0.0`
- **Contract Version:** `2.0.0` (`acp_core.CONTRACT_VERSION`)
- **Core Version:** `2.0.0` (`acp_core.CORE_VERSION`)
- **Environment Connection:** `acp-core/` is preserved byte-for-byte unmodified from `a50kv109/acp-core`. Because `pip` is absent in the container runtime, `PYTHONPATH=acp-core/src:acp-spu/src` provides direct module resolution.

## 5. Block Specification (`DEFAULT_SPU_SPEC`)
- **ID:** `spu.cpm_schedule`
- **Domain:** `spu`
- **Block Version:** `0.1.0`
- **Contract Version:** `2.0.0`
- **Kind:** `BlockKind.EVALUATOR`
- **Deterministic / Stateless:** `True` / `True`
- **Numeric Tolerance:** `ToleranceSpec(abs_tol=1e-9, rel_tol=1e-12)`
- **Units:** `duration`, `es`, `ef`, `ls`, `lf`, `tf`, `ff`, `project_duration`, `float_tol` -> `"time_unit"`
- **Schema Refs:** `schemas/input.json`, `schemas/config.json`, `schemas/output.json`
- **Golden Vectors Ref:** `tests/golden_vectors/spu_001.json`
- **Registered Failure/Diagnostic Codes (17):** `CRITICAL_PATHS_TRUNCATED`, `CYCLIC_DEPENDENCY`, `DISCONNECTED_NETWORK`, `DUPLICATE_ACTIVITY_ID`, `EMPTY_NETWORK`, `INVALID_CONFIG`, `INVALID_FIELD`, `INVALID_TYPE`, `INVALID_UNIT`, `MISSING_BOUNDARY_NODES`, `MISSING_FIELD`, `MISSING_PREDECESSOR`, `NEGATIVE_DURATION`, `NON_FINITE_DURATION`, `NUMERIC_OVERFLOW`, `SELF_DEPENDENCY`, `ZERO_DURATION_ACTIVITY`.

## 6. Input & Output Contracts
- **Input (`schemas/input.json`):** `{ project_id: string, unit: "minute"|"hour"|"day"|"week"|"month"|"unit", activities: [{ id, name, duration >= 0, predecessors: string[] }] }`
- **Config (`schemas/config.json`):** `{ allow_disconnected: bool (true), float_tol: number >= 0 (1e-9), max_critical_paths: int [1..1024] (64) }`
- **Output (`ComputationReport` + `schemas/output.json`):**
  - Envelope: `block_id`, `block_version`, `contract_version`, `core_version`, `execution_outcome`, `input_validity`, `domain_evaluation`, `status`, `config_fingerprint`, `checks[]`, `diagnostics[]`, `payload`.
  - Payload: `project_id`, `unit`, `input_valid`, `network_valid`, `cpm_executed`, `connected_components`, `project_duration`, `topology_order[]`, `source_nodes[]`, `terminal_nodes[]`, `critical_activities[]`, `critical_paths[][]`, `cycle_path`, `self_dependencies[]`, `missing_predecessors[]`, `activities[]` (`es`, `ef`, `ls`, `lf`, `tf`, `ff`, `critical`).

## 7. Internal Modules & Execution Flow
1. **Input Adapter** (`models.py`: `parse_spu_config`, `parse_network_input`) -> rejects malformed types, `bool`, `NaN`/`±Infinity`, negative durations, empty networks, duplicate IDs as `INVALID_INPUT`.
2. **Structure Builder** (`validation/network_validator.py`: `build_graph`) -> creates immutable `DirectedGraph` adjacency structures.
3. **Network Validator** (`validation/network_validator.py` & `cycle_detector.py`: `validate_network`, `detect_cycles`) -> verifies predecessor refs, self-dependencies, cycles, boundary nodes, and connectivity; blocks CPM on `VIOLATION`.
4. **Topology Engine** (`engines/topology_engine.py`: `topological_sort`) -> deterministic min-heap Kahn ordering.
5. **CPM Engine** (`engines/cpm_engine.py`: `compute_cpm`) -> forward/backward pass, float calculation, critical path DFS, binary64 overflow protection (`ERROR`).
6. **Report Generator** (`reporting/report_generator.py`: `build_computation_report`) -> assembles `CheckOutcome`s, `DiagnosticItem`s, and `ComputationReport`.
7. **ACP Boundary** (`block.py`: `SpuCpmScheduleBlock` + `acp_core.safe_invoke()`).

## 8. UI Architecture
Single-page React + TypeScript workbench (`src/App.tsx`) communicating over HTTP JSON with Express (`server.ts`):
- **Workspace:** `ActivityEditor` + live `NetworkGraph` + selected activity timing readout.
- **Network:** Full-scale interactive SVG DAG with zoom, critical path highlights, cycle highlights, source/terminal/topology summary.
- **CPM Analysis:** Summary KPIs, `CpmTimelineChart` float waterfall, and full `ES/EF/LS/LF/TF/FF` schedule table.
- **Report:** ACP orthogonal status triad, `CheckOutcome` verification table, `DiagnosticItem` log, canonical JSON copy/download.
- **Passport:** Live `BlockSpec`, JSON schema tabs, and live Python `unittest` execution button.

## 9. Known Limitations
1. Container lacks `pip`/`setuptools`, so standard `pip install ./acp-core ./acp-spu` could not be executed in-container; `PYTHONPATH` resolution is used instead.
2. Critical path enumeration caps at `config.max_critical_paths` (default `64`) to prevent exponential blowup on highly symmetric graphs.
3. Only deterministic Finish-to-Start (FS) edges are supported in `0.1.0`.

## 10. Verification Status
- **ACP Core 2.0.0 Baseline:** 20 / 20 tests passing (`0.008s`).
- **ACP-SPU 0.1.0 Domain & Golden Suite:** 15 / 15 tests passing (`0.191s`), covering all 5 ACP statuses (`VALID`, `DEGRADED`, `VIOLATION`, `INVALID_INPUT`, `ERROR`).
- **Frontend Build & TypeScript Lint:** `vite build` succeeded; `tsc --noEmit` passed with 0 errors.
- **Express-Python HTTP Integration:** Verified live via `curl` across all 4 API routes and error cases.
