"""Validation, input-adapter, cycle-detection, and ACP contract tests for ACP-SPU."""

from __future__ import annotations

import copy
import json
import math
import unittest

from acp_core import (
    CONTRACT_VERSION,
    CORE_VERSION,
    BlockKind,
    DomainEvaluation,
    ExecutionOutcome,
    InputValidity,
    Status,
    safe_invoke,
)
from acp_spu import (
    SPU_BLOCK_ID,
    SPU_BLOCK_VERSION,
    SPU_DOMAIN,
    SpuConfig,
    SpuCpmScheduleBlock,
)


class TestSpuValidationAndContract(unittest.TestCase):
    def setUp(self) -> None:
        self.block = SpuCpmScheduleBlock()
        self.cfg = SpuConfig()

    def test_block_spec_and_acp_protocol(self) -> None:
        spec = self.block.spec
        self.assertEqual(spec.id, SPU_BLOCK_ID)
        self.assertEqual(spec.domain, SPU_DOMAIN)
        self.assertEqual(spec.block_version, SPU_BLOCK_VERSION)
        self.assertEqual(spec.contract_version, CONTRACT_VERSION)
        self.assertEqual(spec.kind, BlockKind.EVALUATOR)
        self.assertTrue(spec.deterministic)
        self.assertTrue(spec.stateless)

    def test_missing_predecessor_blocks_cpm(self) -> None:
        net = {
            "project_id": "T-MISSING",
            "unit": "day",
            "activities": [
                {"id": "A", "name": "Prep", "duration": 2, "predecessors": []},
                {"id": "B", "name": "Next", "duration": 4, "predecessors": ["UNKNOWN"]},
            ],
        }
        report = safe_invoke(self.block, net, self.cfg)
        self.assertEqual(report.status, Status.VIOLATION)
        self.assertEqual(report.execution_outcome, ExecutionOutcome.COMPLETED)
        self.assertEqual(report.input_validity, InputValidity.VALID)
        self.assertEqual(report.domain_evaluation, DomainEvaluation.VIOLATION)
        self.assertFalse(report.payload["network_valid"])
        self.assertFalse(report.payload["cpm_executed"])
        self.assertIsNone(report.payload["project_duration"])
        self.assertEqual(
            report.payload["missing_predecessors"],
            [{"activity_id": "B", "missing_predecessor": "UNKNOWN"}],
        )
        self.assertTrue(any(d.code == "MISSING_PREDECESSOR" for d in report.diagnostics))

    def test_duplicate_activity_id_rejected(self) -> None:
        net = {
            "project_id": "T-DUP",
            "unit": "day",
            "activities": [
                {"id": "A", "name": "One", "duration": 2, "predecessors": []},
                {"id": "A", "name": "Two", "duration": 3, "predecessors": []},
            ],
        }
        report = safe_invoke(self.block, net, self.cfg)
        self.assertEqual(report.status, Status.INVALID_INPUT)
        self.assertEqual(report.input_validity, InputValidity.INVALID)
        self.assertIsNone(report.payload)
        self.assertTrue(any(d.code == "DUPLICATE_ACTIVITY_ID" for d in report.diagnostics))

    def test_negative_and_bool_and_nan_durations_rejected(self) -> None:
        for bad_dur in (-1, -0.5, True, False, float("nan"), float("inf")):
            net = {
                "project_id": "T-DUR",
                "unit": "day",
                "activities": [
                    {"id": "A", "name": "Bad", "duration": bad_dur, "predecessors": []}
                ],
            }
            report = safe_invoke(self.block, net, self.cfg)
            self.assertEqual(report.status, Status.INVALID_INPUT)
            self.assertIsNone(report.payload)

    def test_self_dependency_violation(self) -> None:
        net = {
            "project_id": "T-SELF",
            "unit": "day",
            "activities": [
                {"id": "A", "name": "Loop", "duration": 3, "predecessors": ["A"]},
            ],
        }
        report = safe_invoke(self.block, net, self.cfg)
        self.assertEqual(report.status, Status.VIOLATION)
        self.assertFalse(report.payload["cpm_executed"])
        self.assertEqual(report.payload["self_dependencies"], ["A"])
        self.assertTrue(any(d.code == "SELF_DEPENDENCY" for d in report.diagnostics))

    def test_cyclic_dependency_violation(self) -> None:
        net = {
            "project_id": "T-CYCLE",
            "unit": "day",
            "activities": [
                {"id": "A", "name": "Step A", "duration": 2, "predecessors": ["C"]},
                {"id": "B", "name": "Step B", "duration": 3, "predecessors": ["A"]},
                {"id": "C", "name": "Step C", "duration": 4, "predecessors": ["B"]},
            ],
        }
        report = safe_invoke(self.block, net, self.cfg)
        self.assertEqual(report.status, Status.VIOLATION)
        self.assertFalse(report.payload["cpm_executed"])
        self.assertIsNotNone(report.payload["cycle_path"])
        self.assertEqual(report.payload["cycle_path"][0], report.payload["cycle_path"][-1])
        self.assertTrue(any(d.code == "CYCLIC_DEPENDENCY" for d in report.diagnostics))

    def test_disconnected_network_degraded_vs_strict_violation(self) -> None:
        net = {
            "project_id": "T-DISC",
            "unit": "day",
            "activities": [
                {"id": "A", "name": "Comp 1", "duration": 3, "predecessors": []},
                {"id": "B", "name": "Comp 2", "duration": 5, "predecessors": []},
            ],
        }
        degraded = safe_invoke(self.block, net, SpuConfig(allow_disconnected=True))
        self.assertEqual(degraded.status, Status.DEGRADED)
        self.assertTrue(degraded.payload["cpm_executed"])
        self.assertEqual(degraded.payload["connected_components"], 2)
        self.assertEqual(degraded.payload["project_duration"], 5.0)

        strict = safe_invoke(self.block, net, SpuConfig(allow_disconnected=False))
        self.assertEqual(strict.status, Status.VIOLATION)
        self.assertFalse(strict.payload["cpm_executed"])

    def test_immutability_and_determinism(self) -> None:
        net = {
            "project_id": "T-DET",
            "unit": "day",
            "activities": [
                {"id": "B", "name": "Second", "duration": 5, "predecessors": ["A"]},
                {"id": "A", "name": "First", "duration": 3, "predecessors": []},
            ],
        }
        snapshot = copy.deepcopy(net)
        r1 = safe_invoke(self.block, net, self.cfg)
        r2 = safe_invoke(self.block, net, self.cfg)
        self.assertEqual(net, snapshot)
        self.assertEqual(r1.to_json(), r2.to_json())
        self.assertEqual(r1.core_version, CORE_VERSION)
        json.loads(r1.to_json())

    def test_cli_non_dict_input_and_config_fingerprint(self) -> None:
        import io
        import sys
        from unittest.mock import patch
        from acp_spu import cli

        with patch.object(sys, "stdin", io.StringIO("[]")):
            buf = io.StringIO()
            with patch("sys.stdout", buf):
                rc = cli.cmd_evaluate()
            self.assertEqual(rc, 0)
            rep = json.loads(buf.getvalue())
            self.assertEqual(rep["status"], "INVALID_INPUT")

        payload = json.dumps(
            {
                "input": {
                    "project_id": "FP-1",
                    "unit": "day",
                    "activities": [
                        {"id": "A", "name": "Only", "duration": 2, "predecessors": []}
                    ],
                },
                "config": {"allow_disconnected": True, "float_tol": 1e-9, "max_critical_paths": 64},
            }
        )
        with patch.object(sys, "stdin", io.StringIO(payload)):
            buf = io.StringIO()
            with patch("sys.stdout", buf):
                rc = cli.cmd_evaluate()
            self.assertEqual(rc, 0)
            rep = json.loads(buf.getvalue())
            self.assertEqual(rep["status"], "VALID")
            self.assertIsNotNone(rep["config_fingerprint"])
            self.assertEqual(len(rep["config_fingerprint"]), 64)


if __name__ == "__main__":
    unittest.main()
