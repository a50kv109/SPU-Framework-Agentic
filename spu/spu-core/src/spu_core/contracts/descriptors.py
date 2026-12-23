"""Contracts and descriptors for structural models, domains, and computational primitives."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

from acp_core import BlockSpec, ComputationBlock, DiagnosticItem

from ..models.constraints import ConstraintSpec
from ..models.parameters import ParameterSpec
from ..models.structure import StructureModel


@dataclass(frozen=True, slots=True)
class StructuralModelDescriptor:
    """Metadata describing a pluggable structural model adapter."""

    model_id: str
    model_version: str
    description: str
    supported_structure_types: tuple[str, ...]
    capabilities: tuple[str, ...] = ()
    supports_validation: bool = True
    supports_conversion: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "capabilities": list(self.capabilities),
            "description": self.description,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "supported_structure_types": list(self.supported_structure_types),
            "supports_conversion": self.supports_conversion,
            "supports_validation": self.supports_validation,
        }


@runtime_checkable
class StructuralModelAdapter(Protocol):
    """Protocol implemented by pluggable structural model adapters."""

    @property
    def descriptor(self) -> StructuralModelDescriptor: ...

    def validate_structure(
        self,
        structure: StructureModel,
        parameters: Sequence[ParameterSpec],
        constraints: Sequence[ConstraintSpec],
    ) -> list[DiagnosticItem]: ...


@dataclass(frozen=True, slots=True)
class PrimitiveDescriptor:
    """Discovery and compatibility metadata for a registered computational primitive."""

    primitive_id: str
    primitive_version: str
    domain_id: str
    description: str
    supported_structure_types: tuple[str, ...]
    required_capabilities: tuple[str, ...] = ()
    acp_contract_version: str = "2.0.0"
    uses_acp_safe_invoke: bool = True
    visualization_kind: str = "generic_summary"

    def to_dict(self) -> dict[str, Any]:
        return {
            "acp_contract_version": self.acp_contract_version,
            "description": self.description,
            "domain_id": self.domain_id,
            "primitive_id": self.primitive_id,
            "primitive_version": self.primitive_version,
            "required_capabilities": list(self.required_capabilities),
            "supported_structure_types": list(self.supported_structure_types),
            "uses_acp_safe_invoke": self.uses_acp_safe_invoke,
            "visualization_kind": self.visualization_kind,
        }


InputAdapterFn = Callable[
    [StructureModel, Sequence[ParameterSpec], Sequence[ConstraintSpec]],
    Any,
]


@dataclass(frozen=True, slots=True)
class PrimitiveRegistration:
    """Complete binding between SPU Core descriptor, ACP ComputationBlock, and input adapter."""

    descriptor: PrimitiveDescriptor
    block: ComputationBlock
    input_adapter: InputAdapterFn
    block_spec: BlockSpec = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "block_spec", self.block.spec)

    def to_dict(self) -> dict[str, Any]:
        data = self.descriptor.to_dict()
        data["block_spec"] = self.block_spec.to_dict()
        return data


@dataclass(frozen=True, slots=True)
class DomainDescriptor:
    """Descriptor for an SPU Domain Framework (e.g., industrial, digital, custom)."""

    domain_id: str
    domain_name: str
    version: str
    description: str
    primary_structure_types: tuple[str, ...]
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "description": self.description,
            "domain_id": self.domain_id,
            "domain_name": self.domain_name,
            "metadata": dict(self.metadata),
            "primary_structure_types": list(self.primary_structure_types),
            "version": self.version,
        }
