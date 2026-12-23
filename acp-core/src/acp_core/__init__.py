"""ACP Core 2.0 — minimal deterministic computational primitive contracts."""
from .invocation import ComputationBlock, InputValidator, safe_invoke
from .models import (
    BlockKind,
    BlockSpec,
    CheckOutcome,
    CheckSeverity,
    ComputationReport,
    DiagnosticCategory,
    DiagnosticItem,
    DiagnosticLevel,
    StepRecord,
    ToleranceSpec,
)
from .statuses import (
    DomainEvaluation,
    ExecutionOutcome,
    InputValidity,
    Status,
    derive_status,
)
from .validation import (
    ContractViolationError,
    InvalidInputError,
    approx_equal,
    canonical_json,
    compute_config_fingerprint,
    is_finite_number,
    is_number,
    normalize_zero,
    scan_non_finite_numbers,
    validate_json_value,
)
from .versions import (
    CONTRACT_VERSION,
    CORE_VERSION,
    SemVer,
    is_contract_compatible,
    parse_semver,
)

__version__ = CORE_VERSION

__all__ = [
    "CONTRACT_VERSION",
    "CORE_VERSION",
    "BlockKind",
    "BlockSpec",
    "CheckOutcome",
    "CheckSeverity",
    "ComputationBlock",
    "ComputationReport",
    "ContractViolationError",
    "DiagnosticCategory",
    "DiagnosticItem",
    "DiagnosticLevel",
    "DomainEvaluation",
    "ExecutionOutcome",
    "InputValidator",
    "InputValidity",
    "InvalidInputError",
    "SemVer",
    "Status",
    "StepRecord",
    "ToleranceSpec",
    "__version__",
    "approx_equal",
    "canonical_json",
    "compute_config_fingerprint",
    "derive_status",
    "is_contract_compatible",
    "is_finite_number",
    "is_number",
    "normalize_zero",
    "parse_semver",
    "safe_invoke",
    "scan_non_finite_numbers",
    "validate_json_value",
]
