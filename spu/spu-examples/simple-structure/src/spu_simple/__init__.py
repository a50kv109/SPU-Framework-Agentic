"""Generic & Digital SPU demonstration primitives for SPU Core 0.2.0."""

from .block import (
    DIGITAL_DOMAIN_DESCRIPTOR,
    GENERIC_DOMAIN_DESCRIPTOR,
    DigitalWorkflowCheckBlock,
    SimpleStructureSummaryBlock,
    register_simple_and_digital_primitives,
)

__all__ = [
    "DIGITAL_DOMAIN_DESCRIPTOR",
    "DigitalWorkflowCheckBlock",
    "GENERIC_DOMAIN_DESCRIPTOR",
    "SimpleStructureSummaryBlock",
    "register_simple_and_digital_primitives",
]
