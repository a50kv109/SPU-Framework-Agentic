# ACP-SPU Architecture

## Separation of Responsibilities

| Layer | Component | Responsibility |
| --- | --- | --- |
| Contract & Safety Boundary | `acp-core` (`2.0.0`) | `BlockSpec`, `ComputationBlock`, `ComputationReport`, `CheckOutcome`, `DiagnosticItem`, `safe_invoke()` |
| Domain Computational Primitive | `acp-spu` (`0.1.0`) | Input Adapter, Structure Builder, Network Validator, Topology Engine, CPM Engine, Report Generator |
| Runtime Bridge | `server.ts` | Stateless Express API spawning `python3 -m acp_spu.cli` |
| Engineering Workbench | `src/` | React + TypeScript editor, interactive DAG canvas, CPM schedule matrix, report & passport inspector |

## Six Computational Modules (`acp-spu`)

1. **Module A — Input Adapter (`models.py`)**: Validates project ID, time units, activity records, non-negative finite durations, and unique activity IDs.
2. **Module B — Structure Builder (`validation/network_validator.py`)**: Builds immutable predecessor/successor adjacency mappings and identifies source/terminal nodes.
3. **Module C — Network Validator (`validation/network_validator.py` & `cycle_detector.py`)**: Verifies predecessor references, detects self-dependencies and directed cycles via deterministic 3-color DFS, checks connectivity, and enforces that invalid networks never enter CPM calculation.
4. **Module D — Topology Engine (`engines/topology_engine.py`)**: Deterministic Kahn's topological sorting with min-heap lexicographic tie-breaking.
5. **Module E — CPM Engine (`engines/cpm_engine.py`)**: Forward pass (`ES`, `EF`), backward pass (`LS`, `LF`), `TF`, `FF`, critical activity flags, and deterministic critical path enumeration.
6. **Module F — Report Generator (`reporting/report_generator.py` & `block.py`)**: Produces `CheckOutcome` records, `DiagnosticItem` entries, and `ComputationReport` adhering to ACP status semantics (`VALID`, `DEGRADED`, `VIOLATION`, `INVALID_INPUT`, `ERROR`).
