"""Composition root CLI bridging Express API routes to SPU Core 0.2.0 + registered domains."""

from __future__ import annotations

import io
import json
import sys
import unittest
from pathlib import Path
from typing import Any

from acp_core import CONTRACT_VERSION, CORE_VERSION
from spu_core import (
    ConstraintSpec,
    DomainRegistry,
    ParameterSpec,
    PrimitiveRegistry,
    SpuExecutor,
    StructuralModelRegistry,
    StructureModel,
    __version__ as SPU_CORE_VERSION,
)
from spu_cpm import register_cpm_primitive
from spu_custom import register_custom_primitive
from spu_dag import register_standard_structural_models
from spu_simple import register_simple_and_digital_primitives

_SPU_ROOT = Path(__file__).resolve().parent


def build_workbench_registries() -> tuple[
    StructuralModelRegistry, PrimitiveRegistry, DomainRegistry, SpuExecutor
]:
    model_registry = StructuralModelRegistry()
    primitive_registry = PrimitiveRegistry()
    domain_registry = DomainRegistry()

    register_standard_structural_models(model_registry)
    register_cpm_primitive(primitive_registry, domain_registry)
    register_simple_and_digital_primitives(primitive_registry, domain_registry)
    register_custom_primitive(primitive_registry, domain_registry)

    executor = SpuExecutor(model_registry, primitive_registry)
    return model_registry, primitive_registry, domain_registry, executor


def _parse_request(
    req: Any,
) -> tuple[StructureModel, list[ParameterSpec], list[ConstraintSpec], str, str | None, Any]:
    if not isinstance(req, dict):
        raise ValueError("Request payload must be a JSON object")

    raw_struct = req.get("structure")
    if not isinstance(raw_struct, dict):
        raise ValueError("Request must include a 'structure' object")

    structure = StructureModel.from_dict(raw_struct)
    params = [
        ParameterSpec.from_dict(p)
        for p in (req.get("parameters") or [])
        if isinstance(p, dict)
    ]
    constraints = [
        ConstraintSpec.from_dict(c)
        for c in (req.get("constraints") or [])
        if isinstance(c, dict)
    ]
    primitive_id = str(req.get("primitive_id") or "")
    raw_model_id = req.get("structural_model_id")
    structural_model_id = str(raw_model_id) if raw_model_id else None
    config = req.get("config")
    return structure, params, constraints, primitive_id, structural_model_id, config


def cmd_passport() -> int:
    models, primitives, domains, _ = build_workbench_registries()
    out = {
        "framework": "SPU Framework",
        "spu_core_version": SPU_CORE_VERSION,
        "acp_core_version": CORE_VERSION,
        "acp_contract_version": CONTRACT_VERSION,
        "structural_models": [m.descriptor.to_dict() for m in models.list_all()],
        "domains": [d.to_dict() for d in domains.list_all()],
        "primitives": [p.to_dict() for p in primitives.list_all()],
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0


def cmd_structural_models() -> int:
    models, _, _, _ = build_workbench_registries()
    print(
        json.dumps(
            {"structural_models": [m.descriptor.to_dict() for m in models.list_all()]},
            ensure_ascii=False,
        )
    )
    return 0


def cmd_primitives() -> int:
    _, primitives, domains, _ = build_workbench_registries()
    print(
        json.dumps(
            {
                "domains": [d.to_dict() for d in domains.list_all()],
                "primitives": [p.to_dict() for p in primitives.list_all()],
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_validate() -> int:
    raw_text = sys.stdin.read()
    try:
        req = json.loads(raw_text) if raw_text.strip() else {}
        structure, params, constraints, primitive_id, model_id, _ = _parse_request(req)
    except Exception as exc:
        print(json.dumps({"valid": False, "error": str(exc)}))
        return 1

    _, _, _, executor = build_workbench_registries()
    ok, diags, adapter, primitive = executor.validate_task(
        structure,
        primitive_id=primitive_id,
        structural_model_id=model_id,
        parameters=params,
        constraints=constraints,
    )
    out = {
        "valid": ok,
        "structural_model_id": adapter.descriptor.model_id if adapter else None,
        "primitive_id": primitive.descriptor.primitive_id if primitive else primitive_id,
        "diagnostics": [d.to_dict() for d in diags],
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0


def cmd_execute() -> int:
    raw_text = sys.stdin.read()
    try:
        req = json.loads(raw_text) if raw_text.strip() else {}
        structure, params, constraints, primitive_id, model_id, config = _parse_request(req)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}))
        return 1

    _, _, _, executor = build_workbench_registries()
    result = executor.execute(
        structure,
        primitive_id=primitive_id,
        structural_model_id=model_id,
        parameters=params,
        constraints=constraints,
        config=config,
    )
    print(result.to_json())
    return 0


def cmd_test() -> int:
    tests_dir = _SPU_ROOT / "tests"
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(tests_dir))
    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=2)
    result = runner.run(suite)

    summary = {
        "passed": result.wasSuccessful(),
        "tests_run": result.testsRun,
        "failures": [{"test": str(t), "trace": tr} for t, tr in result.failures],
        "errors": [{"test": str(t), "trace": tr} for t, tr in result.errors],
        "output": stream.getvalue(),
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "passport"
    if mode == "passport":
        return cmd_passport()
    if mode == "structural-models":
        return cmd_structural_models()
    if mode == "primitives":
        return cmd_primitives()
    if mode == "validate":
        return cmd_validate()
    if mode == "execute":
        return cmd_execute()
    if mode == "test":
        return cmd_test()
    print(json.dumps({"error": f"Unknown command: {mode}"}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
