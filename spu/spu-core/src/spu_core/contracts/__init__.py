"""Extension point contracts and descriptors for SPU Core 0.2.0."""

from .descriptors import (
    DomainDescriptor,
    PrimitiveDescriptor,
    PrimitiveRegistration,
    StructuralModelAdapter,
    StructuralModelDescriptor,
)

__all__ = [
    "DomainDescriptor",
    "PrimitiveDescriptor",
    "PrimitiveRegistration",
    "StructuralModelAdapter",
    "StructuralModelDescriptor",
]
