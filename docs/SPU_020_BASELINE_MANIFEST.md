# SPU Framework 0.2.0 — Baseline Manifest

**Revision Anchor:** Workspace SHA-256 Snapshot (`2026-12-23T00:28:12-08:00`, non-Git container environment)

---

## 1. Layer Inventory & Versions

| Layer | Package / Path | Version | Role & Boundary |
| :--- | :--- | :--- | :--- |
| **ACP Core** | `acp-core/src/acp_core/` | `2.0.0` (Contract `2.0.0`) | Deterministic computation contract and `safe_invoke()`. Must remain untouched. |
| **SPU Core** | `spu/spu-core/src/spu_core/` | `0.2.0` | Domain-neutral structural constructor, registries, compatibility checks, `SpuExecutor`. Zero domain imports. |
| **Structural Adapters** | `spu/spu-structural-dag/src/spu_dag/` | `0.2.0` | `DirectedGraphAdapter` (`structural.dag`) and `EntityRelationAdapter` (`structural.entity_relation`). |
| **Industrial CPM Example** | `spu/spu-examples/cpm-scheduling/src/spu_cpm/` | `0.1.0` (integrated on `0.2.0`) | `spu.cpm_schedule` block + `structure_to_cpm_input` adapter + `spu_001.json` golden vector. |
| **Generic & Digital Examples** | `spu/spu-examples/simple-structure/src/spu_simple/` | `0.2.0` | `simple.structure_summary` and `digital.workflow_check` without CPM fields. |
| **Custom Extension Example** | `spu/spu-examples/custom-primitive/src/spu_custom/` | `0.2.0` | `custom.attribute_audit` demonstrating extension without core edits. |
| **Legacy CPM Package** | `acp-spu/src/acp_spu/` | `0.1.0` | Retained intact for `/api/spu/evaluate` backward compatibility. |
| **Composition Root & Bridge** | `spu/spu_workbench.py`, `server.ts` | `0.2.0` | Express API delegating to Python CLI. |
| **SPU Workbench UI** | `src/` | `0.2.0` | React + TypeScript workbench supporting model/primitive discovery, editing, validation, execution, and reporting. |

---

## 2. Test Inventory

- `acp-core/tests/test_acp_core.py` — **20 tests** (ACP contract & safety baseline)
- `spu/tests/test_spu_core.py` — **4 tests** (zero-CPM import isolation, generic structure/parameters, compatibility rejection, missing primitive rejection)
- `spu/tests/test_structural_models.py` — **3 tests** (`structural.dag`, `structural.entity_relation`, registry resolution, dangling checks)
- `spu/tests/test_spu_examples.py` — **3 tests** (`simple.structure_summary`, `digital.workflow_check`, `custom.attribute_audit`)
- `spu/tests/test_cpm_migration.py` — **2 tests** (`SPU-001` via `SpuExecutor` + `spu_001.json` golden vectors)
- `acp-spu/tests/` (`test_cpm.py`, `test_golden_vectors.py`, `test_validation.py`) — **15 tests** (legacy CPM regression)

---

## 3. SHA-256 Baseline Checksums (16-hex prefix)

```text
07b3c21bd70b8849  acp-core/src/acp_core/__init__.py
d612486a10812d76  acp-core/src/acp_core/invocation.py
c7e6ddf3af1aa316  acp-core/src/acp_core/models.py
a46f712914110ac2  acp-core/src/acp_core/statuses.py
1436124e1195446f  acp-core/src/acp_core/validation.py
2ed29d7a738f16a0  acp-core/src/acp_core/versions.py
6aa4e0f3ca703366  spu/spu-core/src/spu_core/__init__.py
fe52d45a995abac6  spu/spu-core/src/spu_core/contracts/__init__.py
9c29494fc688dc95  spu/spu-core/src/spu_core/contracts/descriptors.py
8ab4659fd074eee3  spu/spu-core/src/spu_core/execution/__init__.py
1407597a0248ff14  spu/spu-core/src/spu_core/execution/executor.py
0c7f0fa20bdbf228  spu/spu-core/src/spu_core/models/__init__.py
34a2d481d00423e3  spu/spu-core/src/spu_core/models/constraints.py
529c4e3e23e75000  spu/spu-core/src/spu_core/models/parameters.py
6cd295c2eeb9a33e  spu/spu-core/src/spu_core/models/structure.py
285af8238cb7830c  spu/spu-core/src/spu_core/registry/__init__.py
28e2d5343334a31a  spu/spu-core/src/spu_core/registry/registries.py
c7e2f57d8e817bee  spu/spu-core/src/spu_core/reporting/__init__.py
48b81af0c72a8ad9  spu/spu-core/src/spu_core/reporting/report_adapter.py
21d075a1141f514d  spu/spu-core/src/spu_core/validation/__init__.py
b6ea399c26522c2e  spu/spu-core/src/spu_core/validation/validator.py
71d2e6b7c840f11d  spu/spu-structural-dag/src/spu_dag/__init__.py
010b9f73c3d3b2ee  spu/spu-structural-dag/src/spu_dag/adapters.py
9da75ebd160ecadd  spu/spu-examples/cpm-scheduling/examples/rotor_manufacturing.json
cbc034e17784f278  spu/spu-examples/cpm-scheduling/src/spu_cpm/__init__.py
c38de13fb012d432  spu/spu-examples/cpm-scheduling/src/spu_cpm/block.py
d3f99b185a6c9a90  spu/spu-examples/cpm-scheduling/src/spu_cpm/engines/cpm_engine.py
7d0905888ce08b1c  spu/spu-examples/cpm-scheduling/src/spu_cpm/engines/topology_engine.py
02a436807362149c  spu/spu-examples/cpm-scheduling/src/spu_cpm/models.py
d29b5ebf8629e944  spu/spu-examples/cpm-scheduling/src/spu_cpm/reporting/report_generator.py
6f6c9738972782b2  spu/spu-examples/cpm-scheduling/src/spu_cpm/spu_integration.py
a3710f54e34cd118  spu/spu-examples/cpm-scheduling/src/spu_cpm/validation/cycle_detector.py
10b9f3b5df85b64a  spu/spu-examples/cpm-scheduling/src/spu_cpm/validation/network_validator.py
2d092a7023cd1e1b  spu/spu-examples/cpm-scheduling/tests/golden_vectors/spu_001.json
2a10f0440e4383b7  spu/spu-examples/custom-primitive/src/spu_custom/__init__.py
688d8fa9c62f173d  spu/spu-examples/custom-primitive/src/spu_custom/block.py
84a8ea7b781b2d75  spu/spu-examples/simple-structure/src/spu_simple/__init__.py
89a33d8860e6c471  spu/spu-examples/simple-structure/src/spu_simple/block.py
897521a49553affc  spu/spu_workbench.py
5a85b3cc5bf0488b  server.ts
```
