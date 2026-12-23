"""Immutable core data contracts for ACP Core 2.0."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Generic, TypeVar

from .statuses import DomainEvaluation, ExecutionOutcome, InputValidity, Status, derive_status
from .validation import (
    ContractViolationError,
    canonical_json,
    is_finite_number,
    normalize_zero,
    validate_block_id,
    validate_check_id,
    validate_code,
    validate_domain,
    validate_json_value,
    validate_non_empty_str,
)
from .versions import parse_semver

TOutput = TypeVar("TOutput")


class BlockKind(str, Enum):
    """Unified machine-readable kind for a computation block."""

    EVALUATOR = "EVALUATOR"
    VALIDATOR = "VALIDATOR"
    TRANSFORMER = "TRANSFORMER"
    CLASSIFIER = "CLASSIFIER"


class CheckSeverity(str, Enum):
    """Severity category of an individual atomic check (not the overall block status)."""

    INFO = "INFO"
    WARNING = "WARNING"
    VIOLATION = "VIOLATION"


class DiagnosticCategory(str, Enum):
    """Category of a diagnostic record."""

    INPUT = "INPUT"
    DOMAIN = "DOMAIN"
    EXECUTION = "EXECUTION"
    COMPATIBILITY = "COMPATIBILITY"


class DiagnosticLevel(str, Enum):
    """Level of a diagnostic record."""

    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


@dataclass(frozen=True, slots=True)
class ToleranceSpec:
    """Explicit non-negative numerical comparison tolerances.

    Applies in the unit of the compared quantity as declared by the block.
    ACP Core does not impose implicit magic defaults.
    """

    abs_tol: float
    rel_tol: float

    def __post_init__(self) -> None:
        if not (is_finite_number(self.abs_tol) and self.abs_tol >= 0):
            raise ContractViolationError(
                f"abs_tol must be a finite non-negative number, got {self.abs_tol!r}"
            )
        if not (is_finite_number(self.rel_tol) and self.rel_tol >= 0):
            raise ContractViolationError(
                f"rel_tol must be a finite non-negative number, got {self.rel_tol!r}"
            )
        object.__setattr__(self, "abs_tol", float(normalize_zero(self.abs_tol)))
        object.__setattr__(self, "rel_tol", float(normalize_zero(self.rel_tol)))

    def to_dict(self) -> dict[str, float]:
        return {"abs_tol": self.abs_tol, "rel_tol": self.rel_tol}


@dataclass(frozen=True, slots=True)
class BlockSpec:
    """Formal passport / metadata contract for a computation block."""

    id: str
    domain: str
    block_version: str
    contract_version: str
    kind: BlockKind
    deterministic: bool
    stateless: bool
    units: Mapping[str, str]
    input_schema_ref: str
    config_schema_ref: str
    output_schema_ref: str
    failure_codes: tuple[str, ...] = ()
    golden_vectors_ref: str | None = None
    numeric_tolerance: ToleranceSpec | None = None

    def __post_init__(self) -> None:
        validate_block_id(self.id, field_name="id")
        validate_domain(self.domain, field_name="domain")
        if self.id.split(".", 1)[0] != self.domain:
            raise ContractViolationError(
                f"BlockSpec.id prefix must match domain {self.domain!r}, got {self.id!r}"
            )

        parse_semver(self.block_version, field_name="block_version")
        parse_semver(self.contract_version, field_name="contract_version")

        if not isinstance(self.kind, BlockKind):
            raise ContractViolationError(
                f"BlockSpec.kind must be a BlockKind enum member, got {self.kind!r}"
            )

        if not isinstance(self.deterministic, bool) or not self.deterministic:
            raise ContractViolationError("BlockSpec.deterministic must be True for ACP blocks")
        if not isinstance(self.stateless, bool) or not self.stateless:
            raise ContractViolationError("BlockSpec.stateless must be True for ACP blocks")

        if not isinstance(self.units, Mapping):
            raise ContractViolationError("BlockSpec.units must be a mapping of field -> unit")
        sorted_units: dict[str, str] = {}
        for k in sorted(self.units.keys(), key=lambda x: str(x)):
            key = validate_non_empty_str(k, field_name="units key")
            val = validate_non_empty_str(self.units[k], field_name=f"units[{key!r}]")
            sorted_units[key] = val
        object.__setattr__(self, "units", MappingProxyType(sorted_units))

        validate_non_empty_str(self.input_schema_ref, field_name="input_schema_ref")
        validate_non_empty_str(self.config_schema_ref, field_name="config_schema_ref")
        validate_non_empty_str(self.output_schema_ref, field_name="output_schema_ref")

        if not isinstance(self.failure_codes, (tuple, list)):
            raise ContractViolationError("failure_codes must be a tuple or list of strings")
        validated_codes = [
            validate_code(code, field_name=f"failure_codes[{idx}]")
            for idx, code in enumerate(self.failure_codes)
        ]
        if len(validated_codes) != len(set(validated_codes)):
            raise ContractViolationError("failure_codes must contain unique codes")
        object.__setattr__(self, "failure_codes", tuple(sorted(validated_codes)))

        if self.golden_vectors_ref is not None:
            validate_non_empty_str(self.golden_vectors_ref, field_name="golden_vectors_ref")

        if self.numeric_tolerance is not None and not isinstance(
            self.numeric_tolerance, ToleranceSpec
        ):
            raise ContractViolationError(
                "numeric_tolerance must be a ToleranceSpec instance or None"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "block_version": self.block_version,
            "config_schema_ref": self.config_schema_ref,
            "contract_version": self.contract_version,
            "deterministic": self.deterministic,
            "domain": self.domain,
            "failure_codes": list(self.failure_codes),
            "golden_vectors_ref": self.golden_vectors_ref,
            "id": self.id,
            "input_schema_ref": self.input_schema_ref,
            "kind": self.kind.value,
            "numeric_tolerance": (
                self.numeric_tolerance.to_dict() if self.numeric_tolerance is not None else None
            ),
            "output_schema_ref": self.output_schema_ref,
            "stateless": self.stateless,
            "units": dict(self.units),
        }


def _validate_scalar_value(value: Any, *, field_name: str) -> Any:
    if value is None or isinstance(value, (bool, str, int)):
        return value
    if isinstance(value, float):
        if not is_finite_number(value):
            raise ContractViolationError(
                f"{field_name} must be a finite number, got {value!r}"
            )
        return normalize_zero(value)
    raise ContractViolationError(
        f"{field_name} must be float | int | str | bool | None, got {type(value).__name__}"
    )


@dataclass(frozen=True, slots=True)
class CheckOutcome:
    """Outcome of a single atomic check executed within a block."""

    id: str
    passed: bool
    severity: CheckSeverity
    observed: float | int | str | bool | None
    limit: float | int | str | bool | None
    margin: float | None = None
    unit: str | None = None

    def __post_init__(self) -> None:
        validate_check_id(self.id, field_name="id")
        if not isinstance(self.passed, bool):
            raise ContractViolationError("CheckOutcome.passed must be a bool")
        if not isinstance(self.severity, CheckSeverity):
            raise ContractViolationError(
                f"CheckOutcome.severity must be CheckSeverity, got {self.severity!r}"
            )
        object.__setattr__(
            self, "observed", _validate_scalar_value(self.observed, field_name="observed")
        )
        object.__setattr__(
            self, "limit", _validate_scalar_value(self.limit, field_name="limit")
        )
        if self.margin is not None:
            if not is_finite_number(self.margin):
                raise ContractViolationError(
                    f"CheckOutcome.margin must be a finite number or None, got {self.margin!r}"
                )
            object.__setattr__(self, "margin", float(normalize_zero(self.margin)))
        if self.unit is not None:
            validate_non_empty_str(self.unit, field_name="unit")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "limit": self.limit,
            "margin": self.margin,
            "observed": self.observed,
            "passed": self.passed,
            "severity": self.severity.value,
            "unit": self.unit,
        }


@dataclass(frozen=True, slots=True)
class DiagnosticItem:
    """Structured diagnostic message emitted during validation or execution."""

    code: str
    category: DiagnosticCategory
    level: DiagnosticLevel
    field: str | None
    message: str

    def __post_init__(self) -> None:
        validate_code(self.code, field_name="code")
        if not isinstance(self.category, DiagnosticCategory):
            raise ContractViolationError(
                f"DiagnosticItem.category must be DiagnosticCategory, got {self.category!r}"
            )
        if not isinstance(self.level, DiagnosticLevel):
            raise ContractViolationError(
                f"DiagnosticItem.level must be DiagnosticLevel, got {self.level!r}"
            )
        if self.field is not None:
            validate_non_empty_str(self.field, field_name="field")
        validate_non_empty_str(self.message, field_name="message")

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category.value,
            "code": self.code,
            "field": self.field,
            "level": self.level.value,
            "message": self.message,
        }


@dataclass(frozen=True, slots=True)
class ComputationReport(Generic[TOutput]):
    """Unified immutable result envelope returned by every computation block."""

    contract_version: str
    core_version: str
    block_id: str
    block_version: str
    execution_outcome: ExecutionOutcome
    input_validity: InputValidity
    domain_evaluation: DomainEvaluation
    status: Status
    confidence: float | None = None
    payload: TOutput | None = None
    checks: tuple[CheckOutcome, ...] = ()
    diagnostics: tuple[DiagnosticItem, ...] = ()
    config_fingerprint: str | None = None

    def __post_init__(self) -> None:
        parse_semver(self.contract_version, field_name="contract_version")
        parse_semver(self.core_version, field_name="core_version")
        validate_block_id(self.block_id, field_name="block_id")
        parse_semver(self.block_version, field_name="block_version")

        try:
            expected_status = derive_status(
                self.execution_outcome,
                self.input_validity,
                self.domain_evaluation,
            )
        except ValueError as exc:
            raise ContractViolationError(str(exc)) from exc

        if not isinstance(self.status, Status):
            raise ContractViolationError(
                f"ComputationReport.status must be Status, got {self.status!r}"
            )
        if self.status is not expected_status:
            raise ContractViolationError(
                f"status {self.status.value!r} does not match derived status "
                f"{expected_status.value!r} for dimensions "
                f"({self.execution_outcome.value}, {self.input_validity.value}, "
                f"{self.domain_evaluation.value})"
            )

        if self.confidence is not None:
            if not is_finite_number(self.confidence):
                raise ContractViolationError(
                    f"confidence must be a finite number in [0.0, 1.0], got {self.confidence!r}"
                )
            conf_val = float(normalize_zero(self.confidence))
            if conf_val < 0.0 or conf_val > 1.0:
                raise ContractViolationError(
                    f"confidence must be in [0.0, 1.0], got {conf_val!r}"
                )
            object.__setattr__(self, "confidence", conf_val)

        if not isinstance(self.checks, (tuple, list)):
            raise ContractViolationError("checks must be a tuple or list of CheckOutcome")
        for idx, chk in enumerate(self.checks):
            if not isinstance(chk, CheckOutcome):
                raise ContractViolationError(f"checks[{idx}] must be CheckOutcome")
        object.__setattr__(self, "checks", tuple(self.checks))

        if not isinstance(self.diagnostics, (tuple, list)):
            raise ContractViolationError("diagnostics must be a tuple or list of DiagnosticItem")
        for idx, item in enumerate(self.diagnostics):
            if not isinstance(item, DiagnosticItem):
                raise ContractViolationError(f"diagnostics[{idx}] must be DiagnosticItem")
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))

        if self.status in (Status.INVALID_INPUT, Status.ERROR):
            if self.payload is not None:
                raise ContractViolationError(
                    f"payload must be None when status is {self.status.value}"
                )
            if len(self.diagnostics) == 0:
                raise ContractViolationError(
                    f"diagnostics must be non-empty when status is {self.status.value}"
                )

        if self.payload is not None:
            validate_json_value(self.payload, path="$.payload")

        if self.config_fingerprint is not None:
            validate_non_empty_str(self.config_fingerprint, field_name="config_fingerprint")

    def to_dict(self) -> dict[str, Any]:
        """Serialize report envelope and payload into strictly JSON-safe dict."""
        return {
            "block_id": self.block_id,
            "block_version": self.block_version,
            "checks": [chk.to_dict() for chk in self.checks],
            "config_fingerprint": self.config_fingerprint,
            "contract_version": self.contract_version,
            "core_version": self.core_version,
            "diagnostics": [item.to_dict() for item in self.diagnostics],
            "domain_evaluation": self.domain_evaluation.value,
            "execution_outcome": self.execution_outcome.value,
            "input_validity": self.input_validity.value,
            "payload": validate_json_value(self.payload, path="$.payload"),
            "status": self.status.value,
            "confidence": self.confidence,
        }

    def to_json(self) -> str:
        """Serialize report as canonical deterministic RFC 8259 JSON."""
        return canonical_json(self.to_dict())


@dataclass(frozen=True, slots=True)
class StepRecord:
    """Immutable trace record for a single step in a future composition pipeline.

    Implemented as a base contract in Stage 4; chain()/aggregate() are deferred.
    """

    index: int
    block_id: str
    block_version: str
    contract_version: str
    status: Status
    executed: bool
    skip_reason: str | None = None
    config_fingerprint: str | None = None
    report: ComputationReport[Any] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.index, int) or isinstance(self.index, bool) or self.index < 0:
            raise ContractViolationError("StepRecord.index must be a non-negative integer")
        validate_block_id(self.block_id, field_name="block_id")
        parse_semver(self.block_version, field_name="block_version")
        parse_semver(self.contract_version, field_name="contract_version")
        if not isinstance(self.status, Status):
            raise ContractViolationError(f"StepRecord.status must be Status, got {self.status!r}")
        if not isinstance(self.executed, bool):
            raise ContractViolationError("StepRecord.executed must be a bool")

        if self.executed:
            if self.report is None or not isinstance(self.report, ComputationReport):
                raise ContractViolationError(
                    "StepRecord.report must be a ComputationReport when executed is True"
                )
            if self.skip_reason is not None:
                raise ContractViolationError(
                    "StepRecord.skip_reason must be None when executed is True"
                )
            if self.report.status is not self.status:
                raise ContractViolationError(
                    "StepRecord.status must match StepRecord.report.status when executed is True"
                )
        else:
            if self.report is not None:
                raise ContractViolationError(
                    "StepRecord.report must be None when executed is False"
                )
            validate_code(self.skip_reason, field_name="skip_reason")

        if self.config_fingerprint is not None:
            validate_non_empty_str(self.config_fingerprint, field_name="config_fingerprint")

    def to_dict(self) -> dict[str, Any]:
        return {
            "block_id": self.block_id,
            "block_version": self.block_version,
            "config_fingerprint": self.config_fingerprint,
            "contract_version": self.contract_version,
            "executed": self.executed,
            "index": self.index,
            "report": self.report.to_dict() if self.report is not None else None,
            "skip_reason": self.skip_reason,
            "status": self.status.value,
        }
