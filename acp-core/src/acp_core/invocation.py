"""ComputationBlock contract protocol and safe_invoke() execution boundary."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any, Protocol, runtime_checkable

from .models import (
    BlockSpec,
    ComputationReport,
    DiagnosticCategory,
    DiagnosticItem,
    DiagnosticLevel,
)
from .statuses import DomainEvaluation, ExecutionOutcome, InputValidity, Status
from .validation import (
    ContractViolationError,
    InvalidInputError,
    compute_config_fingerprint,
    scan_non_finite_numbers,
    snapshot_value,
)
from .versions import CONTRACT_VERSION, CORE_VERSION, is_contract_compatible

InputValidator = Callable[[Any, Any], Sequence[DiagnosticItem]]


@runtime_checkable
class ComputationBlock(Protocol):
    """Minimal contract every deterministic ACP computation block implements."""

    @property
    def spec(self) -> BlockSpec: ...

    def compute(self, input_data: Any, config: Any) -> ComputationReport[Any]: ...


def _make_error_report(
    spec: BlockSpec,
    *,
    code: str,
    category: DiagnosticCategory,
    message: str,
    field: str | None = None,
    input_validity: InputValidity = InputValidity.NOT_CHECKED,
    config_fingerprint: str | None = None,
) -> ComputationReport[Any]:
    return ComputationReport(
        contract_version=CONTRACT_VERSION,
        core_version=CORE_VERSION,
        block_id=spec.id,
        block_version=spec.block_version,
        execution_outcome=ExecutionOutcome.FAILED,
        input_validity=input_validity,
        domain_evaluation=DomainEvaluation.NOT_EVALUATED,
        status=Status.ERROR,
        confidence=None,
        payload=None,
        checks=(),
        diagnostics=(
            DiagnosticItem(
                code=code,
                category=category,
                level=DiagnosticLevel.ERROR,
                field=field,
                message=message,
            ),
        ),
        config_fingerprint=config_fingerprint,
    )


def _make_invalid_input_report(
    spec: BlockSpec,
    diagnostics: Sequence[DiagnosticItem],
    *,
    config_fingerprint: str | None = None,
) -> ComputationReport[Any]:
    return ComputationReport(
        contract_version=CONTRACT_VERSION,
        core_version=CORE_VERSION,
        block_id=spec.id,
        block_version=spec.block_version,
        execution_outcome=ExecutionOutcome.COMPLETED,
        input_validity=InputValidity.INVALID,
        domain_evaluation=DomainEvaluation.NOT_EVALUATED,
        status=Status.INVALID_INPUT,
        confidence=None,
        payload=None,
        checks=(),
        diagnostics=tuple(diagnostics),
        config_fingerprint=config_fingerprint,
    )


def _normalize_optional_field_path(path: str) -> str:
    return path[2:] if path.startswith("$.") else path


def safe_invoke(
    block: ComputationBlock,
    input_data: Any,
    config: Any = None,
    *,
    input_validator: InputValidator | None = None,
    include_config_fingerprint: bool = False,
) -> ComputationReport[Any]:
    """Safely invoke a ComputationBlock under ACP Core 2.0 contracts.

    Responsibilities:
      1. Validate block implements spec (BlockSpec) and callable compute().
      2. Enforce contract_version compatibility before execution.
      3. Snapshot input_data and config to prevent accidental caller mutation.
      4. Reject non-finite floating-point values (NaN, +Infinity, -Infinity)
         in input_data and config as INVALID_INPUT.
      5. Run optional external input_validator and/or block.validate_input hook.
      6. Execute block.compute() inside a controlled boundary converting:
           - InvalidInputError -> INVALID_INPUT
           - unexpected Exception -> ERROR (preserving exception type + message)
           - malformed/mismatched ComputationReport -> ERROR (INVALID_REPORT_CONTRACT)
    """
    spec = getattr(block, "spec", None)
    compute_fn = getattr(block, "compute", None)
    if not isinstance(spec, BlockSpec):
        raise ContractViolationError("block.spec must be a valid BlockSpec instance")
    if not callable(compute_fn):
        raise ContractViolationError("block.compute must be callable")

    # 1. Check contract compatibility.
    if not is_contract_compatible(spec.contract_version, CONTRACT_VERSION):
        return _make_error_report(
            spec,
            code="INCOMPATIBLE_CONTRACT_VERSION",
            category=DiagnosticCategory.COMPATIBILITY,
            field="spec.contract_version",
            message=(
                f"Block contract_version {spec.contract_version!r} is incompatible "
                f"with core contract_version {CONTRACT_VERSION!r}"
            ),
        )

    # 2. Defensive snapshots prevent blocks from mutating caller data.
    safe_input = snapshot_value(input_data)
    safe_config = snapshot_value(config)

    # 3. Scan input_data and config for non-finite floats (NaN, +inf, -inf).
    input_issues = scan_non_finite_numbers(safe_input, path="$.input")
    config_issues = scan_non_finite_numbers(safe_config, path="$.config")
    non_finite_diags = [
        DiagnosticItem(
            code=code,
            category=DiagnosticCategory.INPUT,
            level=DiagnosticLevel.ERROR,
            field=_normalize_optional_field_path(path),
            message=message,
        )
        for path, code, message in (input_issues + config_issues)
    ]
    if non_finite_diags:
        return _make_invalid_input_report(spec, non_finite_diags)

    # 4. Optional deterministic config fingerprint (after finite check).
    fingerprint: str | None = None
    if include_config_fingerprint:
        try:
            fingerprint = compute_config_fingerprint(safe_config)
        except Exception as exc:
            return _make_error_report(
                spec,
                code="CONFIG_SERIALIZATION_ERROR",
                category=DiagnosticCategory.INPUT,
                field="config",
                input_validity=InputValidity.INVALID,
                message=f"{type(exc).__name__}: {exc}",
            )

    # 5. Optional input validators (caller-provided and/or block hook).
    validators: list[Callable[[Any, Any], Sequence[DiagnosticItem]]] = []
    if input_validator is not None:
        if not callable(input_validator):
            raise ContractViolationError("input_validator must be callable or None")
        validators.append(input_validator)
    block_validator = getattr(block, "validate_input", None)
    if block_validator is not None:
        if not callable(block_validator):
            raise ContractViolationError("block.validate_input must be callable if defined")
        validators.append(block_validator)

    collected_diags: list[DiagnosticItem] = []
    for validator in validators:
        try:
            result = validator(snapshot_value(safe_input), snapshot_value(safe_config))
        except InvalidInputError as exc:
            return _make_invalid_input_report(
                spec,
                [
                    DiagnosticItem(
                        code=exc.code,
                        category=DiagnosticCategory.INPUT,
                        level=DiagnosticLevel.ERROR,
                        field=exc.field,
                        message=exc.message,
                    )
                ],
                config_fingerprint=fingerprint,
            )
        except Exception as exc:
            return _make_error_report(
                spec,
                code="INPUT_VALIDATOR_ERROR",
                category=DiagnosticCategory.EXECUTION,
                field="input",
                input_validity=InputValidity.NOT_CHECKED,
                message=f"{type(exc).__name__}: {exc}",
                config_fingerprint=fingerprint,
            )

        if not isinstance(result, Sequence) or isinstance(result, (str, bytes, bytearray)):
            return _make_error_report(
                spec,
                code="INVALID_VALIDATOR_OUTPUT",
                category=DiagnosticCategory.EXECUTION,
                field="input",
                input_validity=InputValidity.NOT_CHECKED,
                message=(
                    f"input validator must return a sequence of DiagnosticItem instances, "
                    f"got {type(result).__name__}"
                ),
                config_fingerprint=fingerprint,
            )

        for item in result:
            if not isinstance(item, DiagnosticItem):
                return _make_error_report(
                    spec,
                    code="INVALID_VALIDATOR_OUTPUT",
                    category=DiagnosticCategory.EXECUTION,
                    field="input",
                    input_validity=InputValidity.NOT_CHECKED,
                    message=(
                        "input validator must return a sequence of DiagnosticItem instances"
                    ),
                    config_fingerprint=fingerprint,
                )
            collected_diags.append(item)

    if collected_diags:
        return _make_invalid_input_report(
            spec,
            collected_diags,
            config_fingerprint=fingerprint,
        )

    # 6. Controlled block execution.
    try:
        report = compute_fn(safe_input, safe_config)
    except InvalidInputError as exc:
        return _make_invalid_input_report(
            spec,
            [
                DiagnosticItem(
                    code=exc.code,
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=exc.field,
                    message=exc.message,
                )
            ],
            config_fingerprint=fingerprint,
        )
    except Exception as exc:
        return _make_error_report(
            spec,
            code="EXECUTION_ERROR",
            category=DiagnosticCategory.EXECUTION,
            field=None,
            input_validity=InputValidity.VALID,
            message=f"{type(exc).__name__}: {exc}",
            config_fingerprint=fingerprint,
        )

    # 7. Verify returned report conforms to block spec and contract.
    if not isinstance(report, ComputationReport):
        return _make_error_report(
            spec,
            code="INVALID_REPORT_CONTRACT",
            category=DiagnosticCategory.EXECUTION,
            field="report",
            input_validity=InputValidity.VALID,
            message=(
                f"Block returned {type(report).__name__}, expected ComputationReport"
            ),
            config_fingerprint=fingerprint,
        )

    if report.block_id != spec.id:
        return _make_error_report(
            spec,
            code="REPORT_IDENTITY_MISMATCH",
            category=DiagnosticCategory.EXECUTION,
            field="report.block_id",
            input_validity=InputValidity.VALID,
            message=(
                f"Report block_id {report.block_id!r} does not match spec.id {spec.id!r}"
            ),
            config_fingerprint=fingerprint,
        )

    if report.block_version != spec.block_version:
        return _make_error_report(
            spec,
            code="REPORT_VERSION_MISMATCH",
            category=DiagnosticCategory.EXECUTION,
            field="report.block_version",
            input_validity=InputValidity.VALID,
            message=(
                f"Report block_version {report.block_version!r} does not match "
                f"spec.block_version {spec.block_version!r}"
            ),
            config_fingerprint=fingerprint,
        )

    if not is_contract_compatible(report.contract_version, CONTRACT_VERSION):
        return _make_error_report(
            spec,
            code="INCOMPATIBLE_CONTRACT_VERSION",
            category=DiagnosticCategory.COMPATIBILITY,
            field="report.contract_version",
            input_validity=InputValidity.VALID,
            message=(
                f"Report contract_version {report.contract_version!r} is incompatible "
                f"with core contract_version {CONTRACT_VERSION!r}"
            ),
            config_fingerprint=fingerprint,
        )

    if include_config_fingerprint and report.config_fingerprint != fingerprint:
        report = replace(report, config_fingerprint=fingerprint)

    return report
