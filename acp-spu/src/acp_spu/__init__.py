"""ACP-SPU 0.1.0 — Deterministic Structural Planning Computational Primitive."""

from .block import (
    DEFAULT_SPU_SPEC,
    SPU_BLOCK_ID,
    SPU_BLOCK_VERSION,
    SPU_DOMAIN,
    SpuCpmScheduleBlock,
)
from .models import (
    ActivityInput,
    ActivityScheduleRecord,
    SpuConfig,
    SpuNetworkInput,
)

__version__ = SPU_BLOCK_VERSION

__all__ = [
    "ActivityInput",
    "ActivityScheduleRecord",
    "DEFAULT_SPU_SPEC",
    "SPU_BLOCK_ID",
    "SPU_BLOCK_VERSION",
    "SPU_DOMAIN",
    "SpuConfig",
    "SpuCpmScheduleBlock",
    "SpuNetworkInput",
    "__version__",
]
