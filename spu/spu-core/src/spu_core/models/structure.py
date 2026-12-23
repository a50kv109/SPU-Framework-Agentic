"""Domain-neutral Structure Model for SPU Core 0.2.0."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from acp_core import validate_json_value


def _freeze_mapping(raw: Mapping[str, Any] | None) -> Mapping[str, Any]:
    if raw is None:
        return MappingProxyType({})
    normalized = validate_json_value(dict(raw), path="$.attributes")
    return MappingProxyType(normalized)


@dataclass(frozen=True, slots=True)
class StructureElement:
    """Generic structural element independent of any domain semantics."""

    id: str
    kind: str = "element"
    label: str = ""
    attributes: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("StructureElement.id must be a non-empty string")
        if not isinstance(self.kind, str) or not self.kind.strip():
            raise ValueError("StructureElement.kind must be a non-empty string")
        if not isinstance(self.label, str):
            raise ValueError("StructureElement.label must be a string")
        object.__setattr__(self, "id", self.id.strip())
        object.__setattr__(self, "kind", self.kind.strip())
        object.__setattr__(self, "attributes", _freeze_mapping(self.attributes))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> StructureElement:
        return cls(
            id=str(data.get("id", "")),
            kind=str(data.get("kind", "element")),
            label=str(data.get("label", "")),
            attributes=data.get("attributes") or {},
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "attributes": dict(self.attributes),
            "id": self.id,
            "kind": self.kind,
            "label": self.label,
        }


@dataclass(frozen=True, slots=True)
class StructureRelationship:
    """Generic relationship connecting two structural elements."""

    id: str
    kind: str
    source_id: str
    target_id: str
    attributes: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        for attr in ("id", "kind", "source_id", "target_id"):
            val = getattr(self, attr)
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"StructureRelationship.{attr} must be a non-empty string")
            object.__setattr__(self, attr, val.strip())
        object.__setattr__(self, "attributes", _freeze_mapping(self.attributes))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> StructureRelationship:
        return cls(
            id=str(data.get("id", "")),
            kind=str(data.get("kind", "relation")),
            source_id=str(data.get("source_id", "")),
            target_id=str(data.get("target_id", "")),
            attributes=data.get("attributes") or {},
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "attributes": dict(self.attributes),
            "id": self.id,
            "kind": self.kind,
            "source_id": self.source_id,
            "target_id": self.target_id,
        }


@dataclass(frozen=True, slots=True)
class StructureModel:
    """Domain-neutral container describing a task's elements, relationships, and metadata."""

    structure_id: str
    structure_type: str
    schema_version: str = "0.2.0"
    elements: tuple[StructureElement, ...] = ()
    relationships: tuple[StructureRelationship, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not isinstance(self.structure_id, str) or not self.structure_id.strip():
            raise ValueError("StructureModel.structure_id must be a non-empty string")
        if not isinstance(self.structure_type, str) or not self.structure_type.strip():
            raise ValueError("StructureModel.structure_type must be a non-empty string")
        if not isinstance(self.schema_version, str) or not self.schema_version.strip():
            raise ValueError("StructureModel.schema_version must be a non-empty string")
        object.__setattr__(self, "structure_id", self.structure_id.strip())
        object.__setattr__(self, "structure_type", self.structure_type.strip())
        object.__setattr__(self, "schema_version", self.schema_version.strip())
        object.__setattr__(self, "elements", tuple(self.elements))
        object.__setattr__(self, "relationships", tuple(self.relationships))
        object.__setattr__(self, "metadata", _freeze_mapping(self.metadata))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> StructureModel:
        raw_elements: Sequence[Mapping[str, Any]] = data.get("elements") or ()
        raw_rels: Sequence[Mapping[str, Any]] = data.get("relationships") or ()
        return cls(
            structure_id=str(data.get("structure_id", "")),
            structure_type=str(data.get("structure_type", "")),
            schema_version=str(data.get("schema_version", "0.2.0")),
            elements=tuple(StructureElement.from_dict(el) for el in raw_elements),
            relationships=tuple(StructureRelationship.from_dict(rel) for rel in raw_rels),
            metadata=data.get("metadata") or {},
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "elements": [el.to_dict() for el in self.elements],
            "metadata": dict(self.metadata),
            "relationships": [rel.to_dict() for rel in self.relationships],
            "schema_version": self.schema_version,
            "structure_id": self.structure_id,
            "structure_type": self.structure_type,
        }
