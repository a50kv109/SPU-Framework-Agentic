"""Behavioral test suite for ACP Core 2.0 contracts and safe_invoke()."""
from __future__ import annotations

import copy
import json
import math
import unittest
from typing import Any

from acp_core import (
    CONTRACT_VERSION,
    CORE_VERSION,
    BlockKind,
    BlockSpec,
    CheckOutcome,
    CheckSeverity,
    ComputationReport,
    ContractViolationError,
    DiagnosticCategory,
    DiagnosticItem,
    DiagnosticLevel,
    DomainEvaluation,
    ExecutionOutcome,
    InputValidity,
    InvalidInputError,
    Status,
    StepRecord,
    ToleranceSpec,
    approx_equal,
    derive_status,
    is_contract_compatible,
    is_finite_number,
    parse_semver,
    safe_invoke,
)


def _make_spec(
    *,
    block_id: str = "demo.check",
    domain: str = "demo",
    block_version: str = "1.2.3",
    contract_version: str = CONTRACT_VERSION,
    kind: BlockKind = BlockKind.VALIDATOR,
    numeric_tolerance: ToleranceSpec | None = None,
) -> BlockSpec:
    return BlockSpec(
        id=block_id,
        domain=domain,
        block_version=block_version,
        contract_version=contract_version,
        kind=kind,
        deterministic=True,
        stateless=True,
        units={"value": "dimensionless"},
        input_schema_ref="schemas/input.json",
        config_schema_ref="schemas/config.json",
        output_schema_ref="schemas/output.json",
        failure_codes=("MISSING_FIELD", "OUT_OF_RANGE", "WRONG_TYPE"),
        golden_vectors_ref="vectors/demo.json",
        numeric_tolerance=numeric_tolerance,
    )


class SampleThresholdBlock:
    """Minimal test block validating numeric range and required field."""

    def __init__(self, spec: BlockSpec | None = None) -> None:
        self._spec = spec or _make_spec()

    @property
    def spec(self) -> BlockSpec:
        return self._spec

    def validate_input(self, input_data: Any, config: Any) -> tuple[DiagnosticItem, ...]:
        if not isinstance(input_data, dict):
            return (
                DiagnosticItem(
                    code="WRONG_TYPE",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field="input",
                    message=f"Expected dict input, got {type(input_data).__name__}",
                ),
            )
        if "value" not in input_data:
            return (
                DiagnosticItem(
                    code="MISSING_FIELD",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field="input.value",
                    message="Required field 'value' is missing",
                ),
            )
        if not is_finite_number(input_data["value"]):
            return (
                DiagnosticItem(
                    code="WRONG_TYPE",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field="input.value",
                    message=f"Expected finite number (not bool), got {type(input_data['value']).__name__}",
                ),
            )
        return ()

    def compute(self, input_data: Any, config: Any) -> ComputationReport[dict[str, Any]]:
        value = float(input_data["value"])
        max_value = float(config["max_value"])
        warn_value = float(config.get("warn_value", max_value))
        margin = max_value - value

        if value > max_value:
            domain_eval = DomainEvaluation.VIOLATION
            diags = (
                DiagnosticItem(
                    code="OUT_OF_RANGE",
                    category=DiagnosticCategory.DOMAIN,
                    level=DiagnosticLevel.ERROR,
                    field="input.value",
                    message=f"value {value} exceeds max_value {max_value}",
                ),
            )
            passed = False
        elif value > warn_value:
            domain_eval = DomainEvaluation.DEGRADED
            diags = (
                DiagnosticItem(
                    code="OUT_OF_RANGE",
                    category=DiagnosticCategory.DOMAIN,
                    level=DiagnosticLevel.WARNING,
                    field="input.value",
                    message=f"value {value} exceeds warn_value {warn_value}",
                ),
            )
            passed = True
        else:
            domain_eval = DomainEvaluation.VALID
            diags = ()
            passed = True

        status = derive_status(
            ExecutionOutcome.COMPLETED,
            InputValidity.VALID,
            domain_eval,
        )
        return ComputationReport(
            contract_version=CONTRACT_VERSION,
            core_version=CORE_VERSION,
            block_id=self.spec.id,
            block_version=self.spec.block_version,
            execution_outcome=ExecutionOutcome.COMPLETED,
            input_validity=InputValidity.VALID,
            domain_evaluation=domain_eval,
            status=status,
            confidence=None,
            payload={"value": value, "within_limit": passed},
            checks=(
                CheckOutcome(
                    id="upper_bound",
                    passed=passed,
                    severity=CheckSeverity.VIOLATION,
                    observed=value,
                    limit=max_value,
                    margin=margin,
                    unit="dimensionless",
                ),
            ),
            diagnostics=diags,
        )


class TestAcpCore(unittest.TestCase):
    def test_valid_invocation(self) -> None:
        block = SampleThresholdBlock()
        report = safe_invoke(block, {"value": 0.4}, {"max_value": 1.0, "warn_value": 0.8})

        self.assertEqual(report.execution_outcome, ExecutionOutcome.COMPLETED)
        self.assertEqual(report.input_validity, InputValidity.VALID)
        self.assertEqual(report.domain_evaluation, DomainEvaluation.VALID)
        self.assertEqual(report.status, Status.VALID)
        self.assertEqual(report.payload, {"value": 0.4, "within_limit": True})
        self.assertEqual(len(report.checks), 1)
        self.assertEqual(report.checks[0].margin, 0.6)
        self.assertEqual(report.diagnostics, ())

    def test_invalid_input_type_and_bool_rejection(self) -> None:
        block = SampleThresholdBlock()

        for bad_input in ("not-a-dict", 42, None, {"value": True}, {"value": "0.5"}):
            with self.subTest(bad_input=bad_input):
                report = safe_invoke(block, bad_input, {"max_value": 1.0})
                self.assertEqual(report.execution_outcome, ExecutionOutcome.COMPLETED)
                self.assertEqual(report.input_validity, InputValidity.INVALID)
                self.assertEqual(report.domain_evaluation, DomainEvaluation.NOT_EVALUATED)
                self.assertEqual(report.status, Status.INVALID_INPUT)
                self.assertIsNone(report.payload)
                self.assertGreaterEqual(len(report.diagnostics), 1)

    def test_missing_required_field(self) -> None:
        block = SampleThresholdBlock()
        report = safe_invoke(block, {}, {"max_value": 1.0})

        self.assertEqual(report.status, Status.INVALID_INPUT)
        self.assertEqual(report.input_validity, InputValidity.INVALID)
        self.assertEqual(report.diagnostics[0].code, "MISSING_FIELD")
        self.assertEqual(report.diagnostics[0].field, "input.value")
        self.assertIsNone(report.payload)

    def test_nan_input_and_config_rejected(self) -> None:
        block = SampleThresholdBlock()

        report_in = safe_invoke(block, {"value": float("nan")}, {"max_value": 1.0})
        self.assertEqual(report_in.status, Status.INVALID_INPUT)
        self.assertEqual(report_in.input_validity, InputValidity.INVALID)
        self.assertEqual(report_in.domain_evaluation, DomainEvaluation.NOT_EVALUATED)
        self.assertEqual(report_in.diagnostics[0].code, "NAN_INPUT")
        self.assertEqual(report_in.diagnostics[0].field, "input.value")
        self.assertIsNone(report_in.payload)

        report_cfg = safe_invoke(block, {"value": 0.5}, {"max_value": float("nan")})
        self.assertEqual(report_cfg.status, Status.INVALID_INPUT)
        self.assertEqual(report_cfg.diagnostics[0].code, "NAN_INPUT")
        self.assertEqual(report_cfg.diagnostics[0].field, "config.max_value")

    def test_positive_and_negative_infinity_rejected(self) -> None:
        block = SampleThresholdBlock()

        pos_inf = safe_invoke(block, {"value": math.inf}, {"max_value": 1.0})
        self.assertEqual(pos_inf.status, Status.INVALID_INPUT)
        self.assertEqual(pos_inf.diagnostics[0].code, "POS_INF_INPUT")
        self.assertIsNone(pos_inf.payload)

        neg_inf = safe_invoke(block, {"value": -math.inf}, {"max_value": 1.0})
        self.assertEqual(neg_inf.status, Status.INVALID_INPUT)
        self.assertEqual(neg_inf.diagnostics[0].code, "NEG_INF_INPUT")
        self.assertIsNone(neg_inf.payload)

    def test_exception_inside_block_returns_error_report(self) -> None:
        class FailingBlock:
            spec = _make_spec(block_id="demo.failing")

            def compute(self, input_data: Any, config: Any) -> ComputationReport[Any]:
                raise ZeroDivisionError("division by zero in test")

        report = safe_invoke(FailingBlock(), {"value": 1.0}, {"max_value": 2.0})
        self.assertEqual(report.execution_outcome, ExecutionOutcome.FAILED)
        self.assertEqual(report.input_validity, InputValidity.VALID)
        self.assertEqual(report.domain_evaluation, DomainEvaluation.NOT_EVALUATED)
        self.assertEqual(report.status, Status.ERROR)
        self.assertIsNone(report.payload)
        self.assertEqual(report.diagnostics[0].code, "EXECUTION_ERROR")
        self.assertEqual(report.diagnostics[0].category, DiagnosticCategory.EXECUTION)
        self.assertIn("ZeroDivisionError", report.diagnostics[0].message)

    def test_distinguish_invalid_input_error_violation_degraded_valid(self) -> None:
        block = SampleThresholdBlock()
        cfg = {"max_value": 1.0, "warn_value": 0.7}

        r_valid = safe_invoke(block, {"value": 0.5}, cfg)
        r_degraded = safe_invoke(block, {"value": 0.8}, cfg)
        r_violation = safe_invoke(block, {"value": 1.2}, cfg)
        r_invalid = safe_invoke(block, {"value": float("nan")}, cfg)

        class CrashBlock:
            spec = _make_spec(block_id="demo.crash")

            def compute(self, input_data: Any, config: Any) -> ComputationReport[Any]:
                raise RuntimeError("boom")

        r_error = safe_invoke(CrashBlock(), {"value": 0.5}, cfg)

        self.assertEqual(
            (r_valid.status, r_degraded.status, r_violation.status, r_invalid.status, r_error.status),
            (Status.VALID, Status.DEGRADED, Status.VIOLATION, Status.INVALID_INPUT, Status.ERROR),
        )
        # Verify the three orthogonal dimensions are distinct and preserved.
        self.assertEqual(r_violation.execution_outcome, ExecutionOutcome.COMPLETED)
        self.assertEqual(r_violation.input_validity, InputValidity.VALID)
        self.assertEqual(r_violation.domain_evaluation, DomainEvaluation.VIOLATION)

        self.assertEqual(r_invalid.execution_outcome, ExecutionOutcome.COMPLETED)
        self.assertEqual(r_invalid.input_validity, InputValidity.INVALID)
        self.assertEqual(r_invalid.domain_evaluation, DomainEvaluation.NOT_EVALUATED)

        self.assertEqual(r_error.execution_outcome, ExecutionOutcome.FAILED)
        self.assertEqual(r_error.domain_evaluation, DomainEvaluation.NOT_EVALUATED)

    def test_invalid_dimension_combinations_rejected(self) -> None:
        with self.assertRaises(ValueError):
            derive_status(
                ExecutionOutcome.COMPLETED,
                InputValidity.INVALID,
                DomainEvaluation.VALID,
            )
        with self.assertRaises(ValueError):
            derive_status(
                ExecutionOutcome.FAILED,
                InputValidity.VALID,
                DomainEvaluation.VIOLATION,
            )
        with self.assertRaises(ValueError):
            derive_status(
                ExecutionOutcome.COMPLETED,
                InputValidity.NOT_CHECKED,
                DomainEvaluation.VALID,
            )
        with self.assertRaises(ContractViolationError):
            ComputationReport(
                contract_version=CONTRACT_VERSION,
                core_version=CORE_VERSION,
                block_id="demo.check",
                block_version="1.0.0",
                execution_outcome=ExecutionOutcome.COMPLETED,
                input_validity=InputValidity.VALID,
                domain_evaluation=DomainEvaluation.VIOLATION,
                status=Status.VALID,  # mismatch with dimensions
            )

    def test_serialization_and_negative_zero_normalization(self) -> None:
        block = SampleThresholdBlock()
        report = safe_invoke(
            block,
            {"value": -0.0},
            {"max_value": 1.0, "warn_value": 0.8},
            include_config_fingerprint=True,
        )
        raw_json = report.to_json()
        parsed = json.loads(raw_json)

        self.assertEqual(parsed["status"], "VALID")
        self.assertEqual(parsed["execution_outcome"], "COMPLETED")
        self.assertEqual(parsed["input_validity"], "VALID")
        self.assertEqual(parsed["domain_evaluation"], "VALID")
        self.assertEqual(parsed["payload"], {"value": 0.0, "within_limit": True})
        # Ensure -0.0 was normalized to 0.0 (no "-0.0" token).
        self.assertNotIn("-0.0", raw_json)
        self.assertIsNotNone(parsed["config_fingerprint"])
        # Re-serializing produces byte-identical canonical JSON on same runtime.
        self.assertEqual(report.to_json(), raw_json)

    def test_independent_version_preservation_and_compatibility(self) -> None:
        spec = _make_spec(block_version="3.4.5", contract_version="2.0.0")
        block = SampleThresholdBlock(spec=spec)
        report = safe_invoke(block, {"value": 0.2}, {"max_value": 1.0})

        self.assertEqual(report.contract_version, CONTRACT_VERSION)
        self.assertEqual(report.core_version, CORE_VERSION)
        self.assertEqual(report.block_version, "3.4.5")

        self.assertTrue(is_contract_compatible("2.0.0", "2.1.0"))
        self.assertTrue(is_contract_compatible("2.0.5", "2.0.0"))
        self.assertFalse(is_contract_compatible("2.2.0", "2.1.0"))
        self.assertFalse(is_contract_compatible("1.0.0", "2.0.0"))
        self.assertEqual(str(parse_semver("2.0.0")), "2.0.0")

        incompatible_spec = _make_spec(
            block_id="demo.old",
            block_version="1.0.0",
            contract_version="1.0.0",
        )
        incompat_report = safe_invoke(SampleThresholdBlock(incompatible_spec), {"value": 0.1}, {"max_value": 1.0})
        self.assertEqual(incompat_report.status, Status.ERROR)
        self.assertEqual(incompat_report.diagnostics[0].category, DiagnosticCategory.COMPATIBILITY)
        self.assertEqual(incompat_report.diagnostics[0].code, "INCOMPATIBLE_CONTRACT_VERSION")

    def test_reproducibility_identical_inputs(self) -> None:
        block = SampleThresholdBlock()
        cfg = {"max_value": 1.0, "warn_value": 0.7}

        r1 = safe_invoke(block, {"value": 0.75}, cfg, include_config_fingerprint=True)
        r2 = safe_invoke(block, {"value": 0.75}, cfg, include_config_fingerprint=True)
        # Interleave a different call to verify zero memory between calls.
        _ = safe_invoke(block, {"value": 9.0}, cfg, include_config_fingerprint=True)
        r3 = safe_invoke(block, {"value": 0.75}, cfg, include_config_fingerprint=True)

        self.assertEqual(r1.to_json(), r2.to_json())
        self.assertEqual(r1.to_json(), r3.to_json())

    def test_no_unintended_input_or_config_mutation(self) -> None:
        class MutatingBlock:
            spec = _make_spec(block_id="demo.mutator")

            def compute(self, input_data: Any, config: Any) -> ComputationReport[dict[str, Any]]:
                input_data["nested"].append("mutated")
                config["max_value"] = -999
                return ComputationReport(
                    contract_version=CONTRACT_VERSION,
                    core_version=CORE_VERSION,
                    block_id=self.spec.id,
                    block_version=self.spec.block_version,
                    execution_outcome=ExecutionOutcome.COMPLETED,
                    input_validity=InputValidity.VALID,
                    domain_evaluation=DomainEvaluation.VALID,
                    status=Status.VALID,
                    payload={"ok": True},
                )

        original_input = {"value": 0.5, "nested": ["initial"]}
        original_config = {"max_value": 1.0}
        input_copy = copy.deepcopy(original_input)
        config_copy = copy.deepcopy(original_config)

        report = safe_invoke(MutatingBlock(), original_input, original_config)
        self.assertEqual(report.status, Status.VALID)
        self.assertEqual(original_input, input_copy)
        self.assertEqual(original_config, config_copy)

    def test_block_spec_regex_and_enum_validation(self) -> None:
        # Lowercase letters beyond 'a'/'z' must be accepted (regression for [az] typo).
        spec = _make_spec(block_id="math.triangle_analysis", domain="math", kind=BlockKind.EVALUATOR)
        self.assertEqual(spec.kind, BlockKind.EVALUATOR)
        self.assertEqual(spec.to_dict()["kind"], "EVALUATOR")

        with self.assertRaises(ContractViolationError):
            BlockSpec(
                id="Math.Invalid",
                domain="math",
                block_version="1.0.0",
                contract_version=CONTRACT_VERSION,
                kind=BlockKind.EVALUATOR,
                deterministic=True,
                stateless=True,
                units={},
                input_schema_ref="a",
                config_schema_ref="b",
                output_schema_ref="c",
            )

        with self.assertRaises(ContractViolationError):
            BlockSpec(
                id="math.invalid_kind",
                domain="math",
                block_version="1.0.0",
                contract_version=CONTRACT_VERSION,
                kind="EVALUATOR",  # type: ignore[arg-type]
                deterministic=True,
                stateless=True,
                units={},
                input_schema_ref="a",
                config_schema_ref="b",
                output_schema_ref="c",
            )

    def test_explicit_tolerance_and_invalid_input_error_hook(self) -> None:
        tol = ToleranceSpec(abs_tol=1e-9, rel_tol=1e-6)
        self.assertTrue(approx_equal(1.0, 1.0 + 1e-10, abs_tol=tol.abs_tol, rel_tol=tol.rel_tol))
        self.assertFalse(approx_equal(1.0, 1.01, abs_tol=tol.abs_tol, rel_tol=tol.rel_tol))
        with self.assertRaises(ValueError):
            approx_equal(1.0, 1.0, abs_tol=-1.0, rel_tol=0.0)
        with self.assertRaises(ValueError):
            approx_equal(True, 1.0, abs_tol=0.0, rel_tol=0.0)

        class RaisingInvalidInputBlock:
            spec = _make_spec(block_id="demo.explicit_invalid")

            def compute(self, input_data: Any, config: Any) -> ComputationReport[Any]:
                raise InvalidInputError("negative value", code="NEGATIVE_INPUT", field="input.value")

        report = safe_invoke(RaisingInvalidInputBlock(), {"value": -1.0}, {"max_value": 1.0})
        self.assertEqual(report.status, Status.INVALID_INPUT)
        self.assertEqual(report.diagnostics[0].code, "NEGATIVE_INPUT")

    def test_step_record_contract(self) -> None:
        block = SampleThresholdBlock()
        report = safe_invoke(block, {"value": 0.3}, {"max_value": 1.0})

        exec_step = StepRecord(
            index=0,
            block_id=report.block_id,
            block_version=report.block_version,
            contract_version=report.contract_version,
            status=report.status,
            executed=True,
            report=report,
        )
        self.assertEqual(exec_step.to_dict()["executed"], True)

        skipped_step = StepRecord(
            index=1,
            block_id="demo.next",
            block_version="1.0.0",
            contract_version=CONTRACT_VERSION,
            status=Status.INVALID_INPUT,
            executed=False,
            skip_reason="PREVIOUS_STEP_INVALID_INPUT",
        )
        self.assertIsNone(skipped_step.to_dict()["report"])

        with self.assertRaises(ContractViolationError):
            StepRecord(
                index=2,
                block_id="demo.bad",
                block_version="1.0.0",
                contract_version=CONTRACT_VERSION,
                status=Status.VALID,
                executed=True,
                report=None,
            )

    def test_malformed_report_from_block_caught_as_error(self) -> None:
        class BadReturnBlock:
            spec = _make_spec(block_id="demo.bad_return")

            def compute(self, input_data: Any, config: Any) -> Any:
                return {"decision": "MAINTAIN"}  # not a ComputationReport

        report = safe_invoke(BadReturnBlock(), {"value": 0.1}, {"max_value": 1.0})
        self.assertEqual(report.status, Status.ERROR)
        self.assertEqual(report.diagnostics[0].code, "INVALID_REPORT_CONTRACT")

    def test_validator_bad_return_types_never_crash(self) -> None:
        block = SampleThresholdBlock()
        for bad_return in (123, None, "", "oops", {"code": "X"}):
            with self.subTest(bad_return=bad_return):
                report = safe_invoke(
                    block,
                    {"value": 0.5},
                    {"max_value": 1.0},
                    input_validator=lambda _i, _c, v=bad_return: v,
                )
                self.assertEqual(report.status, Status.ERROR)
                self.assertEqual(report.execution_outcome, ExecutionOutcome.FAILED)
                self.assertEqual(report.input_validity, InputValidity.NOT_CHECKED)
                self.assertEqual(report.diagnostics[0].code, "INVALID_VALIDATOR_OUTPUT")

    def test_nan_and_inf_inside_set_and_frozenset_rejected(self) -> None:
        block = SampleThresholdBlock()
        for container in ({float("nan")}, frozenset({math.inf}), frozenset({-math.inf})):
            with self.subTest(container=container):
                report = safe_invoke(block, {"value": 0.5, "tags": container}, {"max_value": 1.0})
                self.assertEqual(report.status, Status.INVALID_INPUT)
                self.assertEqual(report.input_validity, InputValidity.INVALID)
                self.assertIsNone(report.payload)

    def test_validator_mutation_does_not_leak_to_compute_or_caller(self) -> None:
        seen: dict[str, Any] = {}

        class InspectBlock:
            spec = _make_spec(block_id="demo.inspect")

            def validate_input(self, input_data: Any, config: Any) -> tuple[DiagnosticItem, ...]:
                input_data["nested"].append("from_validator")
                config["max_value"] = -123
                return ()

            def compute(self, input_data: Any, config: Any) -> ComputationReport[dict[str, Any]]:
                seen["nested"] = list(input_data["nested"])
                seen["max_value"] = config["max_value"]
                return ComputationReport(
                    contract_version=CONTRACT_VERSION,
                    core_version=CORE_VERSION,
                    block_id=self.spec.id,
                    block_version=self.spec.block_version,
                    execution_outcome=ExecutionOutcome.COMPLETED,
                    input_validity=InputValidity.VALID,
                    domain_evaluation=DomainEvaluation.VALID,
                    status=Status.VALID,
                    payload={"ok": True},
                )

        orig_in = {"nested": ["orig"]}
        orig_cfg = {"max_value": 1.0}
        report = safe_invoke(InspectBlock(), orig_in, orig_cfg, include_config_fingerprint=True)

        self.assertEqual(report.status, Status.VALID)
        self.assertEqual(seen, {"nested": ["orig"], "max_value": 1.0})
        self.assertEqual(orig_in, {"nested": ["orig"]})
        self.assertEqual(orig_cfg, {"max_value": 1.0})

    def test_config_fingerprint_invariant_to_key_order(self) -> None:
        block = SampleThresholdBlock()
        r1 = safe_invoke(block, {"value": 0.4}, {"b": 2, "a": -0.0, "max_value": 1.0}, include_config_fingerprint=True)
        r2 = safe_invoke(block, {"value": 0.4}, {"max_value": 1.0, "a": 0.0, "b": 2}, include_config_fingerprint=True)
        self.assertEqual(r1.config_fingerprint, r2.config_fingerprint)


if __name__ == "__main__":
    unittest.main()
