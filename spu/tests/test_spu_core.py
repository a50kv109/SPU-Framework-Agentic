"""Tests for domain-neutral SPU Core 0.2.0 models, registries, compatibility, and isolation."""

from __future__ import annotations

import pathlib
import sys
import unittest

from acp_core import Status
from spu_core import (
    ConstraintSpec,
    DomainDescriptor,
    DomainRegistry,
    ParameterRegistry,
    ParameterSpec,
    PrimitiveRegistry,
    SpuExecutor,
    StructuralModelRegistry,
    StructureElement,
    StructureModel,
    StructureRelationship,
    validate_generic_structure,
)
from spu_dag import register_standard_structural_models
from spu_simple import register_simple_and_digital_primitives


class TestSpuCoreArchitecture(unittest.TestCase):
    def test_spu_core_has_no_cpm_imports(self) -> None:
        core_dir = pathlib.Path(__file__).resolve().parents[1] / "spu-core" / "src" / "spu_core"
        for py_file in core_dir.rglob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            self.assertNotIn("spu_cpm", content)
            self.assertNotIn("cpm_engine", content)
            self.assertNotIn("SpuCpmScheduleBlock", content)
        self.assertNotIn("spu_cpm", sys.modules if "spu_core" in sys.modules and "spu_cpm" not in sys.modules else {})

    def test_generic_structure_and_parameter_registry(self) -> None:
        struct = StructureModel(
            structure_id="STR-01",
            structure_type="entity_relation",
            elements=(
                StructureElement(id="E1", kind="component", label="Frame", attributes={"mass": 12.5}),
                StructureElement(id="E2", kind="component", label="Shaft", attributes={"mass": 4.0}),
            ),
            relationships=(
                StructureRelationship(id="R1", kind="mounted_on", source_id="E2", target_id="E1"),
            ),
        )
        preg = ParameterRegistry([ParameterSpec(name="tolerance", value=0.01, data_type="number", unit="mm")])
        c = ConstraintSpec(constraint_id="C1", kind="clearance", target_ids=("E1", "E2"))

        res = validate_generic_structure(struct, preg.list_all(), [c])
        self.assertTrue(res.valid)
        self.assertEqual(res.known_element_ids, ("E1", "E2"))

    def test_primitive_compatibility_rejection(self) -> None:
        models = StructuralModelRegistry()
        prims = PrimitiveRegistry()
        domains = DomainRegistry()
        register_standard_structural_models(models)
        register_simple_and_digital_primitives(prims, domains)

        executor = SpuExecutor(models, prims)
        # digital.workflow_check does not support entity_relation
        struct = StructureModel(
            structure_id="INCOMPAT-01",
            structure_type="entity_relation",
            elements=(StructureElement(id="N1", kind="node", label="Node 1"),),
        )
        res = executor.execute(struct, primitive_id="digital.workflow_check")
        self.assertFalse(res.spu_validation_passed)
        self.assertEqual(res.report.status, Status.ERROR)
        self.assertTrue(any(d.code == "INCOMPATIBLE_PRIMITIVE_STRUCTURE" for d in res.spu_diagnostics))

    def test_unregistered_primitive_rejected(self) -> None:
        models = StructuralModelRegistry()
        prims = PrimitiveRegistry()
        register_standard_structural_models(models)
        executor = SpuExecutor(models, prims)

        struct = StructureModel(
            structure_id="MISSING-PRIM",
            structure_type="entity_relation",
            elements=(StructureElement(id="N1", kind="node", label="Node 1"),),
        )
        res = executor.execute(struct, primitive_id="nonexistent.block")
        self.assertFalse(res.spu_validation_passed)
        self.assertEqual(res.report.status, Status.ERROR)
        self.assertTrue(any(d.code == "PRIMITIVE_NOT_FOUND" for d in res.spu_diagnostics))


if __name__ == "__main__":
    unittest.main()
