"""Regression tests for migrated spu-examples/cpm-scheduling through SPU Core 0.2.0."""

from __future__ import annotations

import json
import pathlib
import unittest

from acp_core import Status, approx_equal, safe_invoke
from spu_core import (
    DomainRegistry,
    ParameterSpec,
    PrimitiveRegistry,
    SpuExecutor,
    StructuralModelRegistry,
    StructureElement,
    StructureModel,
    StructureRelationship,
)
from spu_cpm import SpuConfig, SpuCpmScheduleBlock, register_cpm_primitive
from spu_dag import register_standard_structural_models

_GOLDEN_PATH = (
    pathlib.Path(__file__).resolve().parents[1]
    / "spu-examples"
    / "cpm-scheduling"
    / "tests"
    / "golden_vectors"
    / "spu_001.json"
)


class TestCpmMigrationRegression(unittest.TestCase):
    def setUp(self) -> None:
        self.models = StructuralModelRegistry()
        self.prims = PrimitiveRegistry()
        self.domains = DomainRegistry()
        register_standard_structural_models(self.models)
        register_cpm_primitive(self.prims, self.domains)
        self.executor = SpuExecutor(self.models, self.prims)

    def test_spu_001_through_spu_core_executor(self) -> None:
        struct = StructureModel(
            structure_id="SPU-001",
            structure_type="directed_graph",
            elements=(
                StructureElement(id="A", kind="activity", label="Preparation", attributes={"duration": 3}),
                StructureElement(id="B", kind="activity", label="Shaft machining", attributes={"duration": 5}),
                StructureElement(id="C", kind="activity", label="Blade manufacturing", attributes={"duration": 4}),
                StructureElement(id="D", kind="activity", label="Assembly", attributes={"duration": 2}),
                StructureElement(id="E", kind="activity", label="Inspection", attributes={"duration": 1}),
            ),
            relationships=(
                StructureRelationship(id="E1", kind="precedes", source_id="A", target_id="B"),
                StructureRelationship(id="E2", kind="precedes", source_id="A", target_id="C"),
                StructureRelationship(id="E3", kind="precedes", source_id="B", target_id="D"),
                StructureRelationship(id="E4", kind="precedes", source_id="C", target_id="D"),
                StructureRelationship(id="E5", kind="precedes", source_id="D", target_id="E"),
            ),
        )
        result = self.executor.execute(
            struct,
            primitive_id="spu.cpm_schedule",
            structural_model_id="structural.dag",
            parameters=[ParameterSpec(name="unit", value="day", data_type="string")],
            config={"allow_disconnected": True, "float_tol": 1e-9, "max_critical_paths": 64},
        )
        self.assertTrue(result.spu_validation_passed)
        self.assertEqual(result.domain_id, "industrial")
        self.assertEqual(result.report.status, Status.VALID)
        payload = result.report.payload
        self.assertEqual(payload["project_duration"], 11.0)
        self.assertEqual(payload["critical_paths"], [["A", "B", "D", "E"]])
        by_id = {a["id"]: a for a in payload["activities"]}
        self.assertEqual(by_id["C"]["tf"], 1.0)
        for cid in ("A", "B", "D", "E"):
            self.assertEqual(by_id[cid]["tf"], 0.0)
            self.assertTrue(by_id[cid]["critical"])

    def test_migrated_cpm_golden_vectors(self) -> None:
        raw = json.loads(_GOLDEN_PATH.read_text(encoding="utf-8"))
        block = SpuCpmScheduleBlock()
        for vec in raw["vectors"]:
            cfg = SpuConfig(
                allow_disconnected=vec["config"]["allow_disconnected"],
                float_tol=vec["config"]["float_tol"],
                max_critical_paths=vec["config"]["max_critical_paths"],
            )
            with self.subTest(vector_id=vec["id"]):
                report = safe_invoke(block, vec["input"], cfg)
                self.assertEqual(report.status.value, vec["expected_status"])
                if vec["expected_project_duration"] is not None:
                    self.assertTrue(
                        approx_equal(
                            report.payload["project_duration"],
                            vec["expected_project_duration"],
                            abs_tol=1e-9,
                            rel_tol=1e-12,
                        )
                    )
                    self.assertEqual(report.payload["critical_paths"], vec["expected_critical_paths"])


if __name__ == "__main__":
    unittest.main()
