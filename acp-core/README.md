# acp-core

Minimal, domain-independent, zero-dependency Python core for **ACP 2.0** (deterministic computational primitive).

- **Core version (`CORE_VERSION`):** `2.0.0`
- **Contract version (`CONTRACT_VERSION`):** `2.0.0`
- **Runtime dependencies:** none (Python standard library only, `>=3.10`)
- **Legacy baseline:** ACP v1.0.0 (`src/core/reflex.py` at repository root) is preserved untouched.

## Installation

From the repository root:

```bash
pip install ./acp-core
```

For development (editable install):

```bash
pip install -e ./acp-core
```

## Minimal Usage

```python
from acp_core import (
    BlockKind,
    BlockSpec,
    CONTRACT_VERSION,
    CORE_VERSION,
    CheckOutcome,
    CheckSeverity,
    ComputationReport,
    DomainEvaluation,
    ExecutionOutcome,
    InputValidity,
    Status,
    safe_invoke,
)

class ThresholdBlock:
    spec = BlockSpec(
        id="demo.range_check",
        domain="demo",
        block_version="1.0.0",
        contract_version=CONTRACT_VERSION,
        kind=BlockKind.VALIDATOR,
        deterministic=True,
        stateless=True,
        units={"value": "dimensionless"},
        input_schema_ref="schemas/input.json",
        config_schema_ref="schemas/config.json",
        output_schema_ref="schemas/output.json",
        failure_codes=("OUT_OF_RANGE",),
    )

    def compute(self, input_data, config):
        value = input_data["value"]
        limit = config["max_value"]
        passed = value <= limit
        return ComputationReport(
            contract_version=CONTRACT_VERSION,
            core_version=CORE_VERSION,
            block_id=self.spec.id,
            block_version=self.spec.block_version,
            execution_outcome=ExecutionOutcome.COMPLETED,
            input_validity=InputValidity.VALID,
            domain_evaluation=(
                DomainEvaluation.VALID if passed else DomainEvaluation.VIOLATION
            ),
            status=Status.VALID if passed else Status.VIOLATION,
            confidence=None,
            payload={"value": value, "within_limit": passed},
            checks=(
                CheckOutcome(
                    id="upper_bound",
                    passed=passed,
                    severity=CheckSeverity.VIOLATION,
                    observed=value,
                    limit=limit,
                    margin=limit - value,
                    unit="dimensionless",
                ),
            ),
        )

report = safe_invoke(ThresholdBlock(), {"value": 0.5}, {"max_value": 1.0})
print(report.to_json())
```

## Package Components

- `versions.py` — independent `CORE_VERSION`, `CONTRACT_VERSION`, strict `SemVer`, `is_contract_compatible()`.
- `statuses.py` — orthogonal `ExecutionOutcome`, `InputValidity`, `DomainEvaluation`, derived `Status`.
- `models.py` — immutable `BlockKind`, `BlockSpec`, `ToleranceSpec`, `CheckOutcome`, `DiagnosticItem`, `ComputationReport`, `StepRecord`.
- `validation.py` — strict finite-number checks (rejects `bool`, `NaN`, `±Infinity`), explicit `approx_equal()`, ASCII identifier regexes (`[a-z]`), canonical JSON serialization, `config_fingerprint`.
- `invocation.py` — `ComputationBlock` protocol and `safe_invoke()` controlled execution boundary.

## Running Tests

From inside `acp-core/`:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Status & Connecting Independent Domains

- **Current status:** Stage 4 accepted (`acp-core` `2.0.0`, contract `2.0.0`).
- **Attaching a domain:** external packages depend on `acp-core>=2.0.0,<3.0.0`, define a `BlockSpec` with `contract_version=CONTRACT_VERSION`, implement `compute(input_data, config) -> ComputationReport` (and optional `validate_input(input_data, config)`), and execute via `safe_invoke()`. No modifications to `acp-core` are required.
- **Pilot domain reference:** see [`../acp-math/`](../acp-math/) (`triangle.heron_area`).
- **Not yet implemented in `acp-core`:** composition helpers (`chain()`, `aggregate()`), dynamic plugins, or other domains (`ACP Engineering`, `ACP Creative`, `ACP Robotics`).

