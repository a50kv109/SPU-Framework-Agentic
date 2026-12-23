"""SPU Core 0.2.0 — Domain-neutral structural task environment and primitive execution framework."""

from .contracts.descriptors import (
    DomainDescriptor,
    PrimitiveDescriptor,
    PrimitiveRegistration,
    StructuralModelAdapter,
    StructuralModelDescriptor,
)
from .execution.executor import SpuExecutor
from .models.constraints import ConstraintSpec, validate_constraint_spec
from .models.parameters import ParameterRegistry, ParameterSpec
from .models.structure import StructureElement, StructureModel, StructureRelationship
from .registry.registries import DomainRegistry, PrimitiveRegistry, StructuralModelRegistry
from .reporting.report_adapter import SpuExecutionResult
from .validation.validator import (
    CompatibilityCheckResult,
    StructureValidationResult,
    validate_compatibility,
    validate_generic_structure,
)

__version__ = "0.2.0"

__all__ = [
    "CompatibilityCheckResult",
    "ConstraintSpec",
    "DomainDescriptor",
    "DomainRegistry",
    "ParameterRegistry",
    "ParameterSpec",
    "PrimitiveDescriptor",
    "PrimitiveRegistration",
    "PrimitiveRegistry",
    "SpuExecutionResult",
    "SpuExecutor",
    "StructuralModelAdapter",
    "StructuralModelDescriptor",
    "StructuralModelRegistry",
    "StructureElement",
    "StructureModel",
    "StructureRelationship",
    "StructureValidationResult",
    "__version__",
    "validate_compatibility",
    "validate_constraint_spec",
    "validate_generic_structure",
]
