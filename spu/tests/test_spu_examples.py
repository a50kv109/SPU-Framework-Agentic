"""Tests for Simple Structure, Digital SPU Workflow, and Custom Primitive examples."""

from __future__ import annotations

import unittest

from acp_core import Status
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
from spu_custom import register_custom_primitive
from spu_dag import register_standard_structural_models
from spu_simple import register_simple_and_digital_primitives


class TestSpuExamples(unittest.TestCase):
    def setUp(self) -> None:
        self.models = StructuralModelRegistry()
        self.prims = PrimitiveRegistry()
        self.domains = DomainRegistry()
        register_standard_structural_models(self.models)
        register_simple_and_digital_primitives(self.prims, self.domains)
        register_custom_primitive(self.prims, self.domains)
        self.executor = SpuExecutor(self.models, self.prims)

    def test_simple_structure_summary_without_cpm_fields(self) -> None:
        struct = StructureModel(
            structure_id="SYS-01",
            structure_type="entity_relation",
            elements=(
                StructureElement(id="P1", kind="sensor", label="Temp Probe"),
                StructureElement(id="P2", kind="controller", label="PLC"),
                StructureElement(id="P3", kind="actuator", label="Valve"),
            ),
            relationships=(
                StructureRelationship(id="L1", kind="feeds", source_id="P1", target_id="P2"),
                StructureRelationship(id="L2", kind="commands", source_id="P2", target_id="P3"),
            ),
        )
        r1 = self.executor.execute(struct, primitive_id="simple.structure_summary")
        r2 = self.executor.execute(struct, primitive_id="simple.structure_summary")
        self.assertEqual(r1.to_json(), r2.to_json())
        self.assertEqual(r1.report.status, Status.VALID)
        self.assertEqual(r1.report.payload["element_count"], 3)
        self.assertEqual(r1.report.payload["relationship_count"], 2)
        self.assertEqual(r1.report.payload["isolated_elements"], [])

    def test_digital_workflow_check_valid_and_cycle_violation(self) -> None:
        wf = StructureModel(
            structure_id="DIG-WF-01",
            structure_type="workflow_graph",
            elements=(
                StructureElement(id="INGEST", kind="agent", label="Spec Parser"),
                StructureElement(id="VERIFY", kind="tool", label="Validator"),
                StructureElement(id="EMIT", kind="agent", label="Report Writer"),
            ),
            relationships=(
                StructureRelationship(id="H1", kind="handoff", source_id="INGEST", target_id="VERIFY"),
                StructureRelationship(id="H2", kind="handoff", source_id="VERIFY", target_id="EMIT"),
            ),
        )
        res = self.executor.execute(wf, primitive_id="digital.workflow_check")
        self.assertEqual(res.report.status, Status.VALID)
        self.assertEqual(res.report.payload["entry_nodes"], ["INGEST"])
        self.assertEqual(res.report.payload["exit_nodes"], ["EMIT"])

        closed_loop = StructureModel(
            structure_id="DIG-LOOP",
            structure_type="workflow_graph",
            elements=(
                StructureElement(id="A1", kind="agent", label="Agent 1"),
                StructureElement(id="A2", kind="agent", label="Agent 2"),
            ),
            relationships=(
                StructureRelationship(id="H1", kind="handoff", source_id="A1", target_id="A2"),
                StructureRelationship(id="H2", kind="handoff", source_id="A2", target_id="A1"),
            ),
        )
        bad = self.executor.execute(closed_loop, primitive_id="digital.workflow_check")
        self.assertEqual(bad.report.status, Status.VIOLATION)

    def test_custom_attribute_audit_primitive(self) -> None:
        struct = StructureModel(
            structure_id="AUD-01",
            structure_type="generic_structure",
            elements=(
                StructureElement(id="E1", kind="module", label="Core", attributes={"owner": "team-a"}),
                StructureElement(id="E2", kind="module", label="Adapter", attributes={}),
            ),
        )
        res = self.executor.execute(
            struct,
            primitive_id="custom.attribute_audit",
            parameters=[ParameterSpec(name="required_attribute", value="owner", data_type="string")],
        )
        self.assertEqual(res.report.status, Status.VIOLATION)
        self.assertEqual(res.report.payload["missing_element_ids"], ["E2"])


if __name__ == "__main__":
    unittest.main()
