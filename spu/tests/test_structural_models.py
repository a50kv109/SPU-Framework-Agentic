"""Tests for pluggable StructuralModelAdapter implementations and StructuralModelRegistry."""

from __future__ import annotations

import unittest

from spu_core import (
    StructuralModelRegistry,
    StructureElement,
    StructureModel,
    StructureRelationship,
    validate_generic_structure,
)
from spu_dag import (
    DirectedGraphAdapter,
    EntityRelationAdapter,
    register_standard_structural_models,
)


class TestStructuralModels(unittest.TestCase):
    def test_registry_discovers_dag_and_entity_relation_adapters(self) -> None:
        registry = StructuralModelRegistry()
        register_standard_structural_models(registry)

        all_models = {m.descriptor.model_id: m for m in registry.list_all()}
        self.assertIn("structural.dag", all_models)
        self.assertIn("structural.entity_relation", all_models)

        dag_matches = registry.find_for_structure_type("directed_graph")
        self.assertEqual([m.descriptor.model_id for m in dag_matches], ["structural.dag"])

        er_matches = registry.find_for_structure_type("entity_relation")
        self.assertEqual([m.descriptor.model_id for m in er_matches], ["structural.entity_relation"])

    def test_directed_graph_adapter_validates_supported_and_unsupported_types(self) -> None:
        adapter = DirectedGraphAdapter()
        self.assertIn("directed_edges", adapter.descriptor.capabilities)
        self.assertIn("external_references_checked_by_primitive", adapter.descriptor.capabilities)

        valid_struct = StructureModel(
            structure_id="DG-1",
            structure_type="directed_graph",
            elements=(StructureElement(id="A"), StructureElement(id="B")),
            relationships=(
                StructureRelationship(id="R1", kind="precedes", source_id="A", target_id="B"),
            ),
        )
        self.assertEqual(adapter.validate_structure(valid_struct, (), ()), [])

        bad_struct = StructureModel(
            structure_id="ER-1",
            structure_type="entity_relation",
            elements=(StructureElement(id="A"),),
        )
        diags = adapter.validate_structure(bad_struct, (), ())
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].code, "UNSUPPORTED_STRUCTURE_TYPE")

    def test_entity_relation_adapter_validates_non_dag_and_rejects_dag(self) -> None:
        adapter = EntityRelationAdapter()
        self.assertIn("non_dag_relations", adapter.descriptor.capabilities)

        wf_struct = StructureModel(
            structure_id="WF-1",
            structure_type="workflow_graph",
            elements=(StructureElement(id="S1"), StructureElement(id="S2")),
            relationships=(
                StructureRelationship(id="H1", kind="handoff", source_id="S1", target_id="S2"),
            ),
        )
        self.assertEqual(adapter.validate_structure(wf_struct, (), ()), [])

        dangling_struct = StructureModel(
            structure_id="ER-DANGLING",
            structure_type="entity_relation",
            elements=(StructureElement(id="S1"),),
            relationships=(
                StructureRelationship(id="L1", kind="links", source_id="S1", target_id="MISSING"),
            ),
        )
        gen = validate_generic_structure(dangling_struct, allow_dangling_relationships=False)
        self.assertFalse(gen.valid)
        self.assertTrue(any(d.code == "UNKNOWN_RELATIONSHIP_TARGET" for d in gen.diagnostics))


if __name__ == "__main__":
    unittest.main()
