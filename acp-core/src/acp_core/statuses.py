"""Orthogonal status dimensions and summary status derivation for ACP Core."""
from __future__ import annotations

from enum import Enum


class ExecutionOutcome(str, Enum):
    """Technical outcome of invoking a computation block."""

    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class InputValidity(str, Enum):
    """Validity of input data supplied to a computation block."""

    VALID = "VALID"
    INVALID = "INVALID"
    NOT_CHECKED = "NOT_CHECKED"


class DomainEvaluation(str, Enum):
    """Outcome of domain-level checks when execution completed on valid input."""

    VALID = "VALID"
    DEGRADED = "DEGRADED"
    VIOLATION = "VIOLATION"
    NOT_EVALUATED = "NOT_EVALUATED"


class Status(str, Enum):
    """Five neutral summary statuses derived strictly from the three dimensions."""

    VALID = "VALID"
    DEGRADED = "DEGRADED"
    VIOLATION = "VIOLATION"
    INVALID_INPUT = "INVALID_INPUT"
    ERROR = "ERROR"


def derive_status(
    execution_outcome: ExecutionOutcome,
    input_validity: InputValidity,
    domain_evaluation: DomainEvaluation,
) -> Status:
    """Derive summary Status from the three orthogonal dimensions.

    Allowed combinations per ACP_STATUS_SEMANTICS:
      - FAILED + any InputValidity + NOT_EVALUATED -> ERROR
      - COMPLETED + INVALID + NOT_EVALUATED -> INVALID_INPUT
      - COMPLETED + VALID + VIOLATION -> VIOLATION
      - COMPLETED + VALID + DEGRADED -> DEGRADED
      - COMPLETED + VALID + VALID -> VALID

    All other combinations raise ValueError.
    """
    if not isinstance(execution_outcome, ExecutionOutcome):
        raise ValueError(f"execution_outcome must be ExecutionOutcome, got {execution_outcome!r}")
    if not isinstance(input_validity, InputValidity):
        raise ValueError(f"input_validity must be InputValidity, got {input_validity!r}")
    if not isinstance(domain_evaluation, DomainEvaluation):
        raise ValueError(f"domain_evaluation must be DomainEvaluation, got {domain_evaluation!r}")

    if execution_outcome is ExecutionOutcome.FAILED:
        if domain_evaluation is not DomainEvaluation.NOT_EVALUATED:
            raise ValueError(
                "When execution_outcome is FAILED, domain_evaluation must be NOT_EVALUATED"
            )
        return Status.ERROR

    # execution_outcome is COMPLETED
    if input_validity is InputValidity.INVALID:
        if domain_evaluation is not DomainEvaluation.NOT_EVALUATED:
            raise ValueError(
                "When input_validity is INVALID, domain_evaluation must be NOT_EVALUATED"
            )
        return Status.INVALID_INPUT

    if input_validity is InputValidity.NOT_CHECKED:
        raise ValueError(
            "When execution_outcome is COMPLETED, input_validity cannot be NOT_CHECKED"
        )

    # execution_outcome is COMPLETED and input_validity is VALID
    if domain_evaluation is DomainEvaluation.VALID:
        return Status.VALID
    if domain_evaluation is DomainEvaluation.DEGRADED:
        return Status.DEGRADED
    if domain_evaluation is DomainEvaluation.VIOLATION:
        return Status.VIOLATION

    raise ValueError(
        "When execution_outcome is COMPLETED and input_validity is VALID, "
        "domain_evaluation cannot be NOT_EVALUATED"
    )
