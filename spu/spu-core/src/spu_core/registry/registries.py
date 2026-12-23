"""Deterministic registries for SPU Core 0.2.0."""

from __future__ import annotations

from ..contracts.descriptors import (
    DomainDescriptor,
    PrimitiveRegistration,
    StructuralModelAdapter,
)


class StructuralModelRegistry:
    """Registry of pluggable structural model adapters."""

    def __init__(self) -> None:
        self._adapters: dict[str, StructuralModelAdapter] = {}

    def register(self, adapter: StructuralModelAdapter) -> None:
        mid = adapter.descriptor.model_id
        if mid in self._adapters:
            raise ValueError(f"Structural model {mid!r} is already registered")
        self._adapters[mid] = adapter

    def get(self, model_id: str) -> StructuralModelAdapter | None:
        return self._adapters.get(model_id)

    def find_for_structure_type(self, structure_type: str) -> tuple[StructuralModelAdapter, ...]:
        return tuple(
            self._adapters[k]
            for k in sorted(self._adapters.keys())
            if structure_type in self._adapters[k].descriptor.supported_structure_types
        )

    def list_all(self) -> tuple[StructuralModelAdapter, ...]:
        return tuple(self._adapters[k] for k in sorted(self._adapters.keys()))


class PrimitiveRegistry:
    """Registry of external computational primitives connected to SPU."""

    def __init__(self) -> None:
        self._primitives: dict[str, PrimitiveRegistration] = {}

    def register(self, registration: PrimitiveRegistration) -> None:
        pid = registration.descriptor.primitive_id
        if pid in self._primitives:
            raise ValueError(f"Primitive {pid!r} is already registered")
        self._primitives[pid] = registration

    def get(self, primitive_id: str) -> PrimitiveRegistration | None:
        return self._primitives.get(primitive_id)

    def list_all(self) -> tuple[PrimitiveRegistration, ...]:
        return tuple(self._primitives[k] for k in sorted(self._primitives.keys()))


class DomainRegistry:
    """Registry of SPU Domain Frameworks."""

    def __init__(self) -> None:
        self._domains: dict[str, DomainDescriptor] = {}

    def register(self, domain: DomainDescriptor) -> None:
        did = domain.domain_id
        if did in self._domains:
            raise ValueError(f"Domain {did!r} is already registered")
        self._domains[did] = domain

    def get(self, domain_id: str) -> DomainDescriptor | None:
        return self._domains.get(domain_id)

    def list_all(self) -> tuple[DomainDescriptor, ...]:
        return tuple(self._domains[k] for k in sorted(self._domains.keys()))
