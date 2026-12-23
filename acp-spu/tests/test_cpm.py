"""CPM calculation, topological ordering, and scenario tests for ACP-SPU."""

from __future__ import annotations

import unittest

from acp_core import Status, safe_invoke
from acp_spu import SpuConfig, SpuCpmScheduleBlock


class TestSpuCpmEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.block = SpuCpmScheduleBlock()
        self.cfg = SpuConfig()

    def test_spu_001_rotor_manufacturing(self) -> None:
        spu_001 = {
            "project_id": "SPU-001",
            "unit": "day",
            "activities": [
                {"id": "A", "name": "Preparation", "duration": 3, "predecessors": []},
                {"id": "B", "name": "Shaft machining", "duration": 5, "predecessors": ["A"]},
                {"id": "C", "name": "Blade manufacturing", "duration": 4, "predecessors": ["A"]},
                {"id": "D", "name": "Assembly", "duration": 2, "predecessors": ["B", "C"]},
                {"id": "E", "name": "Inspection", "duration": 1, "predecessors": ["D"]},
            ],
        }
        report = safe_invoke(self.block, spu_001, self.cfg)
        self.assertEqual(report.status, Status.VALID)
        payload = report.payload
        self.assertEqual(payload["project_duration"], 11.0)
        self.assertEqual(payload["critical_paths"], [["A", "B", "D", "E"]])
        self.assertEqual(payload["critical_activities"], ["A", "B", "D", "E"])

        by_id = {act["id"]: act for act in payload["activities"]}
        self.assertEqual(by_id["C"]["es"], 3.0)
        self.assertEqual(by_id["C"]["ef"], 7.0)
        self.assertEqual(by_id["C"]["ls"], 4.0)
        self.assertEqual(by_id["C"]["lf"], 8.0)
        self.assertEqual(by_id["C"]["tf"], 1.0)
        self.assertEqual(by_id["C"]["ff"], 1.0)
        self.assertFalse(by_id["C"]["critical"])

        for cid in ("A", "B", "D", "E"):
            self.assertEqual(by_id[cid]["tf"], 0.0)
            self.assertTrue(by_id[cid]["critical"])

    def test_zero_duration_activity(self) -> None:
        net = {
            "project_id": "SPU-ZERO",
            "unit": "day",
            "activities": [
                {"id": "A", "name": "Work", "duration": 5, "predecessors": []},
                {"id": "M", "name": "Milestone", "duration": 0, "predecessors": ["A"]},
                {"id": "B", "name": "Finish", "duration": 2, "predecessors": ["M"]},
            ],
        }
        report = safe_invoke(self.block, net, self.cfg)
        self.assertEqual(report.status, Status.VALID)
        self.assertEqual(report.payload["project_duration"], 7.0)
        self.assertEqual(report.payload["critical_paths"], [["A", "M", "B"]])

    def test_multiple_critical_paths(self) -> None:
        net = {
            "project_id": "SPU-MULTI",
            "unit": "day",
            "activities": [
                {"id": "S", "name": "Start", "duration": 1, "predecessors": []},
                {"id": "P1", "name": "Path 1", "duration": 4, "predecessors": ["S"]},
                {"id": "P2", "name": "Path 2", "duration": 4, "predecessors": ["S"]},
                {"id": "F", "name": "Finish", "duration": 2, "predecessors": ["P1", "P2"]},
            ],
        }
        report = safe_invoke(self.block, net, self.cfg)
        self.assertEqual(report.status, Status.VALID)
        self.assertEqual(report.payload["project_duration"], 7.0)
        self.assertEqual(
            report.payload["critical_paths"],
            [["S", "P1", "F"], ["S", "P2", "F"]],
        )

    def test_single_activity_network(self) -> None:
        net = {
            "project_id": "SPU-ONE",
            "unit": "hour",
            "activities": [
                {"id": "ONLY", "name": "Single Op", "duration": 8, "predecessors": []}
            ],
        }
        report = safe_invoke(self.block, net, self.cfg)
        self.assertEqual(report.status, Status.VALID)
        self.assertEqual(report.payload["project_duration"], 8.0)
        self.assertEqual(report.payload["critical_paths"], [["ONLY"]])
        rec = report.payload["activities"][0]
        self.assertEqual((rec["es"], rec["ef"], rec["ls"], rec["lf"], rec["tf"]), (0.0, 8.0, 0.0, 8.0, 0.0))
        self.assertTrue(rec["critical"])

    def test_input_order_invariance(self) -> None:
        forward = [
            {"id": "A", "name": "A", "duration": 3, "predecessors": []},
            {"id": "B", "name": "B", "duration": 5, "predecessors": ["A"]},
            {"id": "C", "name": "C", "duration": 4, "predecessors": ["A"]},
            {"id": "D", "name": "D", "duration": 2, "predecessors": ["B", "C"]},
            {"id": "E", "name": "E", "duration": 1, "predecessors": ["D"]},
        ]
        reversed_list = list(reversed(forward))
        r1 = safe_invoke(self.block, {"project_id": "INV", "unit": "day", "activities": forward}, self.cfg)
        r2 = safe_invoke(self.block, {"project_id": "INV", "unit": "day", "activities": reversed_list}, self.cfg)
        self.assertEqual(r1.to_json(), r2.to_json())


if __name__ == "__main__":
    unittest.main()
