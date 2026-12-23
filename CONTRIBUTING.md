# Contributing to SPU Framework

Thank you for your interest in contributing to **SPU Framework** (`spu-framework`).

## 1. Architectural Boundaries (Required)

Contributors **must** preserve the strict layer isolation across the repository:

1. **ACP Core (`acp-core/`, v2.0.0):** Universal deterministic computation contract (`BlockSpec`, `ComputationBlock`, `ComputationReport`, `safe_invoke()`). Do **not** modify `acp-core/` for SPU domain behavior, UI concerns, or AI agent workflows.
2. **SPU Core (`spu/spu-core/`, v0.2.0):** Domain-neutral structural task environment (`StructureModel`, `ParameterRegistry`, `ConstraintSpec`, registries, validation, `SpuExecutor`). Do **not** import CPM, scheduling math, or AI vendor SDKs into `spu_core`.
3. **Domain Packages (`spu/spu-structural-dag/`, `spu/spu-examples/*`, future `spu-agentic`):** All domain-specific rules, adapters, structural semantics, and ACP computation blocks live strictly in external/domain packages above `spu_core` and `acp_core`.
4. **Application Layer (`server.ts`, `src/`):** Express routes bridge directly to Python CLI entry points; UI components must not duplicate domain solvers in TypeScript.

---

## 2. Inspecting the Architecture

Start with these core references:

- [`docs/SPU_CORE_SPECIFICATION.md`](docs/SPU_CORE_SPECIFICATION.md) — Domain-neutral SPU Core contract and non-goals
- [`docs/SPU_DOMAIN_ARCHITECTURE.md`](docs/SPU_DOMAIN_ARCHITECTURE.md) — Layer separation between ACP Core, SPU Core, Domain Packages, and UI
- [`docs/SPU_DOMAIN_CONTRACT.md`](docs/SPU_DOMAIN_CONTRACT.md) — Onboarding rules for new domains and primitives
- [`docs/SPU_EXTENSION_GUIDE.md`](docs/SPU_EXTENSION_GUIDE.md) — Step-by-step developer guide for adding primitives and adapters
- [`docs/SPU_020_FREEZE_RECORD.md`](docs/SPU_020_FREEZE_RECORD.md) — Frozen `0.2.0` baseline rules
- [`docs/AGENTIC_SPU_ARCHITECTURE.md`](docs/AGENTIC_SPU_ARCHITECTURE.md) — Specified `0.3.0` Agentic SPU architecture

---

## 3. Running Verification Suites

Before submitting any pull request, run all Python unit/regression tests and TypeScript/frontend checks:

```bash
# 1. ACP Core 2.0.0 baseline (20 tests)
PYTHONPATH=acp-core/src python3 -B -m unittest discover -s acp-core/tests -v

# 2. SPU Framework 0.2.0 core, structural models, examples, and CPM migration (12 tests)
PYTHONPATH=acp-core/src:spu/spu-core/src:spu/spu-structural-dag/src:spu/spu-examples/cpm-scheduling/src:spu/spu-examples/simple-structure/src:spu/spu-examples/custom-primitive/src python3 -B -m unittest discover -s spu/tests -v

# 3. Legacy ACP-SPU 0.1.0 compatibility (15 tests)
PYTHONPATH=acp-core/src:acp-spu/src python3 -B -m unittest discover -s acp-spu/tests -v

# 4. TypeScript & Vite production build
npm run lint
npm run build
```

---

## 4. Adding a Structural Model Adapter

1. Implement `spu_core.StructuralModelAdapter` in an independent package (outside `spu/spu-core/`).
2. Define a `StructuralModelDescriptor` specifying `model_id`, `model_version`, `supported_structure_types`, and `capabilities`.
3. Implement `validate_structure(structure, parameters, constraints) -> list[DiagnosticItem]`.
4. Register the adapter in `StructuralModelRegistry` at your composition root (e.g., `spu/spu_workbench.py`).
5. Add unit tests covering supported types, unsupported types, and capability behavior.

---

## 5. Registering a Domain Computational Primitive

1. Implement an `acp_core.ComputationBlock` whose `BlockSpec.id` prefix matches `BlockSpec.domain`, with `deterministic=True`, `stateless=True`, and `contract_version=CONTRACT_VERSION`.
2. Write a pure `input_adapter(structure, parameters, constraints)` mapping `StructureModel` into your block's input schema.
3. Wrap them in `spu_core.PrimitiveRegistration` with a `PrimitiveDescriptor` declaring `supported_structure_types` and `required_capabilities`.
4. Register both the `DomainDescriptor` (in `DomainRegistry`) and `PrimitiveRegistration` (in `PrimitiveRegistry`) without modifying `acp-core/` or `spu/spu-core/`.

See [`docs/SPU_EXTENSION_GUIDE.md`](docs/SPU_EXTENSION_GUIDE.md) for a complete code walkthrough (`custom.attribute_audit`).

---

## 6. Preserving ACP Core Compatibility

- Never bypass `acp_core.safe_invoke()` when invoking a `ComputationBlock` from SPU.
- Never catch and swallow ACP validation errors or override `ComputationReport.status`.
- Verify `acp_core.is_contract_compatible(block.spec.contract_version, CONTRACT_VERSION)` remains satisfied.

---

## 7. Proposing Changes & Reporting Defects

- **Bug Reports:** Open a GitHub Issue using the Bug Report template with reproduction steps, input JSON, Python/Node versions, and exact error output.
- **Architectural Proposals & New Domains:** Open a GitHub Discussion or Feature Request explaining which layer is affected (`SPU Core`, `Structural Adapter`, `Domain Primitive`, `Agentic SPU`, or `Workbench UI`) and confirming zero coupling leaks into `acp-core/` or `spu_core`.
