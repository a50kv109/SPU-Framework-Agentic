"""Deterministic validation, numerical hygiene, and canonical JSON helpers."""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
import math
import re
from collections.abc import Mapping
from typing import Any

# Corrected ASCII character classes ([a-z], not [az]).
BLOCK_ID_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$")
DOMAIN_RE = re.compile(r"^[a-z][a-z0-9_]*$")
CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
CHECK_ID_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)*$")


class ContractViolationError(ValueError):
    """Raised when an ACP Core contract invariant or BlockSpec is invalid."""


class InvalidInputError(ValueError):
    """Raised by a block or validator to signal an INVALID_INPUT condition."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "INVALID_INPUT",
        field: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = validate_code(code, field_name="code")
        self.field = field
        self.message = message


def is_number(value: Any) -> bool:
    """Return True if value is int or float, explicitly excluding bool."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_finite_number(value: Any) -> bool:
    """Return True if value is a finite int or float (bool, NaN, ±inf excluded)."""
    if not is_number(value):
        return False
    return math.isfinite(value)


def normalize_zero(value: int | float) -> int | float:
    """Normalize negative floating-point zero (-0.0) to 0.0."""
    if isinstance(value, float) and value == 0.0:
        return 0.0
    return value


def approx_equal(
    a: int | float,
    b: int | float,
    *,
    abs_tol: int | float,
    rel_tol: int | float,
) -> bool:
    """Compare two finite numbers with explicit non-negative tolerances.

    Formula per ACP_DETERMINISM_SPEC:
      |a - b| <= max(abs_tol, rel_tol * max(|a|, |b|))

    No implicit default tolerance is assumed by ACP Core.
    """
    if not (is_finite_number(a) and is_finite_number(b)):
        raise ValueError("approx_equal requires finite numeric operands (bool excluded)")
    if not (is_finite_number(abs_tol) and abs_tol >= 0):
        raise ValueError("abs_tol must be a finite non-negative number (bool excluded)")
    if not (is_finite_number(rel_tol) and rel_tol >= 0):
        raise ValueError("rel_tol must be a finite non-negative number (bool excluded)")
    return math.isclose(float(a), float(b), rel_tol=float(rel_tol), abs_tol=float(abs_tol))


def validate_non_empty_str(value: Any, *, field_name: str) -> str:
    """Validate that value is a non-empty string without leading/trailing whitespace."""
    if not isinstance(value, str) or not value or value != value.strip():
        raise ContractViolationError(
            f"{field_name} must be a non-empty string without surrounding whitespace, got {value!r}"
        )
    return value


def validate_ascii_token(
    value: Any,
    pattern: re.Pattern[str],
    *,
    field_name: str,
) -> str:
    """Validate a string token against an ASCII regex pattern."""
    token = validate_non_empty_str(value, field_name=field_name)
    if pattern.fullmatch(token) is None:
        raise ContractViolationError(
            f"{field_name} must match {pattern.pattern!r}, got {token!r}"
        )
    return token


def validate_block_id(value: Any, *, field_name: str = "id") -> str:
    """Validate BlockSpec.id (dot-separated lowercase ASCII identifier)."""
    return validate_ascii_token(value, BLOCK_ID_RE, field_name=field_name)


def validate_domain(value: Any, *, field_name: str = "domain") -> str:
    """Validate BlockSpec.domain (lowercase ASCII identifier)."""
    return validate_ascii_token(value, DOMAIN_RE, field_name=field_name)


def validate_code(value: Any, *, field_name: str = "code") -> str:
    """Validate machine-readable UPPER_SNAKE_CASE code."""
    return validate_ascii_token(value, CODE_RE, field_name=field_name)


def validate_check_id(value: Any, *, field_name: str = "id") -> str:
    """Validate CheckOutcome.id (lowercase ASCII identifier with optional dots)."""
    return validate_ascii_token(value, CHECK_ID_RE, field_name=field_name)


def scan_non_finite_numbers(value: Any, *, path: str = "$") -> list[tuple[str, str, str]]:
    """Recursively scan data structures for NaN, +Infinity, or -Infinity.

    Returns a deterministic list of (field_path, code, message).
    """
    issues: list[tuple[str, str, str]] = []
    seen: set[int] = set()

    def _walk(node: Any, current_path: str) -> None:
        if isinstance(node, float):
            if math.isnan(node):
                issues.append((current_path, "NAN_INPUT", f"NaN value at {current_path}"))
            elif math.isinf(node):
                code = "POS_INF_INPUT" if node > 0 else "NEG_INF_INPUT"
                sign = "+Infinity" if node > 0 else "-Infinity"
                issues.append((current_path, code, f"{sign} value at {current_path}"))
            return

        if node is None or isinstance(node, (bool, int, str, bytes)):
            return

        node_id = id(node)
        if node_id in seen:
            return

        if isinstance(node, Mapping):
            seen.add(node_id)
            try:
                keys = sorted(node.keys(), key=lambda k: str(k))
            except TypeError:
                keys = list(node.keys())
            for key in keys:
                key_path = f"{current_path}.{key}"
                _walk(node[key], key_path)
            seen.remove(node_id)
            return

        if isinstance(node, (list, tuple)):
            seen.add(node_id)
            for idx, item in enumerate(node):
                _walk(item, f"{current_path}[{idx}]")
            seen.remove(node_id)
            return

        if isinstance(node, (set, frozenset)):
            seen.add(node_id)
            # Deterministic iteration order for stable diagnostics.
            ordered = sorted(node, key=lambda item: (type(item).__name__, repr(item)))
            for item in ordered:
                _walk(item, f"{current_path}[*]")
            seen.remove(node_id)
            return

        if dataclasses.is_dataclass(node) and not isinstance(node, type):
            seen.add(node_id)
            for field in dataclasses.fields(node):
                _walk(getattr(node, field.name), f"{current_path}.{field.name}")
            seen.remove(node_id)

    _walk(value, path)
    return issues


def validate_json_value(value: Any, *, path: str = "$") -> Any:
    """Validate and normalize a value for strict RFC 8259 JSON serialization.

    - Rejects NaN, +Infinity, -Infinity.
    - Normalizes -0.0 to 0.0.
    - Converts tuples to lists and dataclasses with to_dict() / fields to plain dicts.
    - Sorts dict keys deterministically by string key.
    - Rejects non-JSON-serializable objects (sets, functions, arbitrary objects).
    """
    if value is None or isinstance(value, (bool, int, str)):
        return value

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ContractViolationError(
                f"Non-finite float {value!r} is not allowed in JSON value at {path}"
            )
        return normalize_zero(value)

    if isinstance(value, Mapping):
        result: dict[str, Any] = {}
        for key in sorted(value.keys(), key=lambda k: (type(k).__name__, str(k))):
            if not isinstance(key, str):
                raise ContractViolationError(
                    f"JSON object keys must be strings at {path}, got {type(key).__name__}"
                )
            result[key] = validate_json_value(value[key], path=f"{path}.{key}")
        return result

    if isinstance(value, (list, tuple)):
        return [
            validate_json_value(item, path=f"{path}[{idx}]")
            for idx, item in enumerate(value)
        ]

    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        if hasattr(value, "to_dict") and callable(value.to_dict):
            return validate_json_value(value.to_dict(), path=path)
        data = {
            field.name: getattr(value, field.name)
            for field in dataclasses.fields(value)
        }
        return validate_json_value(data, path=path)

    raise ContractViolationError(
        f"Value of type {type(value).__name__} at {path} is not strictly JSON-serializable"
    )


def canonical_json(value: Any) -> str:
    """Serialize a validated value as canonical deterministic RFC 8259 JSON."""
    normalized = validate_json_value(value)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def compute_config_fingerprint(config: Any) -> str | None:
    """Compute SHA-256 hex digest of canonical JSON config, or None if config is None."""
    if config is None:
        return None
    digest = hashlib.sha256(canonical_json(config).encode("utf-8")).hexdigest()
    return digest


def snapshot_value(value: Any) -> Any:
    """Create a defensive copy so block execution cannot mutate caller inputs."""
    if value is None or isinstance(value, (bool, int, float, str, bytes)):
        return value
    try:
        return copy.deepcopy(value)
    except Exception:
        return value
