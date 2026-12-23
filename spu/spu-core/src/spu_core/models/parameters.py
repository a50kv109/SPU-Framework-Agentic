"""Generic Parameter Registry for SPU Core 0.2.0."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from acp_core import validate_json_value

_ALLOWED_DATA_TYPES = ("string", "number", "integer", "boolean", "object", "array")


@dataclass(frozen=True, slots=True)
class ParameterSpec:
    """Typed named parameter without domain-specific interpretation."""

    name: str
    value: Any
    data_type: str
    unit: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("ParameterSpec.name must be a non-empty string")
        if self.data_type not in _ALLOWED_DATA_TYPES:
            raise ValueError(
                f"ParameterSpec.data_type must be one of {_ALLOWED_DATA_TYPES}, got {self.data_type!r}"
            )
        object.__setattr__(self, "name", self.name.strip())
        object.__setattr__(self, "value", validate_json_value(self.value, path=f"$.params.{self.name}"))
        if self.unit is not None:
            if not isinstance(self.unit, str) or not self.unit.strip():
                raise ValueError("ParameterSpec.unit must be a non-empty string or None")
            object.__setattr__(self, "unit", self.unit.strip())
        meta = validate_json_value(dict(self.metadata or {}), path=f"$.params.{self.name}.metadata")
        object.__setattr__(self, "metadata", MappingProxyType(meta))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ParameterSpec:
        return cls(
            name=str(data.get("name", "")),
            value=data.get("value"),
            data_type=str(data.get("data_type", "string")),
            unit=data.get("unit"),
            metadata=data.get("metadata") or {},
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "data_type": self.data_type,
            "metadata": dict(self.metadata),
            "name": self.name,
            "unit": self.unit,
            "value": self.value,
        }


class ParameterRegistry:
    """Deterministic registry of named ParameterSpec entries."""

    def __init__(self, params: Sequence[ParameterSpec] = ()) -> None:
        self._params: dict[str, ParameterSpec] = {}
        for p in params:
            self.register(p)

    def register(self, param: ParameterSpec) -> None:
        if param.name in self._params:
            raise ValueError(f"Duplicate parameter {param.name!r}")
        self._params[param.name] = param

    def get(self, name: str) -> ParameterSpec | None:
        return self._params.get(name)

    def list_all(self) -> tuple[ParameterSpec, ...]:
        return tuple(self._params[k] for k in sorted(self._params.keys()))

    def to_dict(self) -> dict[str, Any]:
        return {p.name: p.to_dict() for p in self.list_all()}
