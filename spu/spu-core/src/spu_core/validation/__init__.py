"""Validation layer for SPU Core 0.2.0."""

from .validator import (
    CompatibilityCheckResult,
    StructureValidationResult,
    validate_compatibility,
    validate_generic_structure,
)

__all__ = [
    "CompatibilityCheckResult",
    "StructureValidationResult",
    "validate_compatibility",
    "validate_generic_structure",
]
