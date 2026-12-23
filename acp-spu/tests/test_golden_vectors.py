"""Golden-vector verification tests for spu.cpm_schedule."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from acp_core import approx_equal, safe_invoke
from acp_spu import SpuConfig, SpuCpmScheduleBlock

_VECTORS_PATH = Path(__file__).parent / "golden_vectors" / "spu_001.json"


class TestSpuGoldenVectors(unittest.TestCase):
    def test_all_golden_vectors(self) -> None:
        raw = json.loads(_VECTORS_PATH.read_text(encoding="utf-8"))
        block = SpuCpmScheduleBlock()

        self.assertEqual(raw["block_id"], block.spec.id)
        self.assertEqual(raw["block_version"], block.spec.block_version)
        self.assertEqual(raw["contract_version"], block.spec.contract_version)

        vectors = raw["vectors"]
        self.assertGreaterEqual(len(vectors), 1)

        seen_statuses: set[str] = set()
        for vec in vectors:
            vid = vec["id"]
            cfg = SpuConfig(
                allow_disconnected=vec["config"]["allow_disconnected"],
                float_tol=vec["config"]["float_tol"],
                max_critical_paths=vec["config"]["max_critical_paths"],
            )
            with self.subTest(vector_id=vid, description=vec["description"]):
                report = safe_invoke(block, vec["input"], cfg)
                seen_statuses.add(report.status.value)

                self.assertEqual(report.status.value, vec["expected_status"])
                self.assertEqual(report.execution_outcome.value, vec["expected_execution_outcome"])
                self.assertEqual(report.input_validity.value, vec["expected_input_validity"])
                self.assertEqual(report.domain_evaluation.value, vec["expected_domain_evaluation"])

                if vec["expected_project_duration"] is None:
                    if report.payload is not None:
                        self.assertIsNone(report.payload["project_duration"])
                        self.assertEqual(report.payload["critical_paths"], vec["expected_critical_paths"])
                else:
                    self.assertIsNotNone(report.payload)
                    self.assertTrue(
                        approx_equal(
                            report.payload["project_duration"],
                            vec["expected_project_duration"],
                            abs_tol=1e-9,
                            rel_tol=1e-12,
                        )
                    )
                    self.assertEqual(report.payload["critical_paths"], vec["expected_critical_paths"])

                    if "expected_activities" in vec:
                        by_id = {a["id"]: a for a in report.payload["activities"]}
                        for aid, exp in vec["expected_activities"].items():
                            got = by_id[aid]
                            for key in ("es", "ef", "ls", "lf", "tf"):
                                self.assertTrue(
                                    approx_equal(got[key], exp[key], abs_tol=1e-9, rel_tol=1e-12),
                                    f"{aid}.{key}: got {got[key]}, expected {exp[key]}",
                                )
                            self.assertEqual(got["critical"], exp["critical"])

        self.assertEqual(
            seen_statuses,
            {"VALID", "DEGRADED", "VIOLATION", "INVALID_INPUT", "ERROR"},
        )


if __name__ == "__main__":
    unittest.main()
