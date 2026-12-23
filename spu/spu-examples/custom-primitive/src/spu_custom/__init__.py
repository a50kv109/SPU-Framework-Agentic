"""Example B: Minimal Custom Primitive extension for SPU Core 0.2.0."""

from .block import (
    CUSTOM_DOMAIN_DESCRIPTOR,
    CustomAttributeAuditBlock,
    register_custom_primitive,
)

__all__ = [
    "CUSTOM_DOMAIN_DESCRIPTOR",
    "CustomAttributeAuditBlock",
    "register_custom_primitive",
]
