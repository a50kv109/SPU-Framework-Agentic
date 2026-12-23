"""Industrial SPU Demonstration Package: CPM Scheduling (spu.cpm_schedule)."""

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
from .spu_integration import (
    INDUSTRIAL_DOMAIN_DESCRIPTOR,
    register_cpm_primitive,
    structure_to_cpm_input,
)

__version__ = SPU_BLOCK_VERSION

__all__ = [
    "ActivityInput",
    "ActivityScheduleRecord",
    "DEFAULT_SPU_SPEC",
    "INDUSTRIAL_DOMAIN_DESCRIPTOR",
    "SPU_BLOCK_ID",
    "SPU_BLOCK_VERSION",
    "SPU_DOMAIN",
    "SpuConfig",
    "SpuCpmScheduleBlock",
    "SpuNetworkInput",
    "__version__",
    "register_cpm_primitive",
    "structure_to_cpm_input",
]
