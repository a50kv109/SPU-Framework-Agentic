# acp-spu

Independent deterministic Structural Planning Unit domain package for **ACP 2.0**, implemented solely on top of the public API of `acp-core` without modifying `acp-core`.

## Usage

```python
from acp_core import safe_invoke
from acp_spu import SpuConfig, SpuCpmScheduleBlock

block = SpuCpmScheduleBlock()
report = safe_invoke(
    block,
    {
        "project_id": "SPU-001",
        "unit": "day",
        "activities": [
            {"id": "A", "name": "Preparation", "duration": 3, "predecessors": []},
            {"id": "B", "name": "Shaft machining", "duration": 5, "predecessors": ["A"]},
            {"id": "C", "name": "Blade manufacturing", "duration": 4, "predecessors": ["A"]},
            {"id": "D", "name": "Assembly", "duration": 2, "predecessors": ["B", "C"]},
            {"id": "E", "name": "Inspection", "duration": 1, "predecessors": ["D"]},
        ],
    },
    SpuConfig(),
)
print(report.to_json())
```
