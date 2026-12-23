"""Constraint Interface for SPU Core 0.2.0."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from acp_core import DiagnosticCategory, DiagnosticItem, DiagnosticLevel, validate_json_value


@dataclass(frozen=True, slots=True)
class ConstraintSpec:
    """Domain-neutral structural constraint declaration.

    SPU Core validates structural well-formedness; domain primitives evaluate
    whether the constraint is satisfied.
    """

    constraint_id: str
    kind: str
    target_ids: tuple[str, ...] = ()
    expression: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))
    severity: str = "ERROR"
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not isinstance(self.constraint_id, str) or not self.constraint_id.strip():
            raise ValueError("ConstraintSpec.constraint_id must be a non-empty string")
        if not isinstance(self.kind, str) or not self.kind.strip():
            raise ValueError("ConstraintSpec.kind must be a non-empty string")
        if self.severity not in ("INFO", "WARNING", "ERROR"):
            raise ValueError("ConstraintSpec.severity must be INFO, WARNING, or ERROR")
        object.__setattr__(self, "constraint_id", self.constraint_id.strip())
        object.__setattr__(self, "kind", self.kind.strip())
        object.__setattr__(self, "target_ids", tuple(str(t).strip() for t in self.target_ids if str(t).strip()))
        object.__setattr__(
            self,
            "expression",
            MappingProxyType(validate_json_value(dict(self.expression or {}), path="$.constraint.expression")),
        )
        object.__setattr__(
            self,
            "metadata",
            MappingProxyType(validate_json_value(dict(self.metadata or {}), path="$.constraint.metadata")),
        )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConstraintSpec:
        return cls(
            constraint_id=str(data.get("constraint_id", "")),
            kind=str(data.get("kind", "constraint")),
            target_ids=tuple(data.get("target_ids") or ()),
            expression=data.get("expression") or {},
            severity=str(data.get("severity", "ERROR")),
            metadata=data.get("metadata") or {},
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "constraint_id": self.constraint_id,
            "expression": dict(self.expression),
            "kind": self.kind,
            "metadata": dict(self.metadata),
            "severity": self.severity,
            "target_ids": list(self.target_ids),
        }


def validate_constraint_spec(
    constraint: ConstraintSpec,
    known_element_ids: set[str],
) -> list[DiagnosticItem]:
    """Validate structural well-formedness of a ConstraintSpec without domain semantics."""
    diags: list[DiagnosticItem] = []
    for target in constraint.target_ids:
        if target not in known_element_ids:
            diags.append(
                DiagnosticItem(
                    code="UNKNOWN_CONSTRAINT_TARGET",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"constraints.{constraint.constraint_id}.target_ids",
                    message=(
                        f"Constraint {constraint.constraint_id!r} references unknown target element {target!r}"
                    ),
                )
            )
    return diags
