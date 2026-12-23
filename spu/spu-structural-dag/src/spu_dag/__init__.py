"""Pluggable structural model adapters for SPU Core 0.2.0."""

from .adapters import DirectedGraphAdapter, EntityRelationAdapter, register_standard_structural_models

__all__ = [
    "DirectedGraphAdapter",
    "EntityRelationAdapter",
    "register_standard_structural_models",
]
