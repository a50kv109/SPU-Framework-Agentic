# ACP-SPU 0.1.0 Specification

## ACP Block Contract

- `id`: `spu.cpm_schedule`
- `domain`: `spu`
- `block_version`: `0.1.0`
- `contract_version`: `2.0.0`
- `kind`: `BlockKind.EVALUATOR`
- `deterministic`: `True`
- `stateless`: `True`

## Status Mapping

| Condition | `execution_outcome` | `input_validity` | `domain_evaluation` | `status` | `cpm_executed` |
| --- | --- | --- | --- | --- | --- |
| Schema/type violation, duplicate ID, negative/non-finite duration, empty network | `COMPLETED` | `INVALID` | `NOT_EVALUATED` | `INVALID_INPUT` | `false` (`payload=None`) |
| Missing predecessor, self-dependency, cycle, or strict disconnected network | `COMPLETED` | `VALID` | `VIOLATION` | `VIOLATION` | `false` |
| Disconnected valid DAG with `allow_disconnected=true` | `COMPLETED` | `VALID` | `DEGRADED` | `DEGRADED` | `true` |
| Connected valid DAG | `COMPLETED` | `VALID` | `VALID` | `VALID` | `true` |
| Binary64 overflow during CPM passes | `FAILED` | `VALID` | `NOT_EVALUATED` | `ERROR` | `false` (`payload=None`) |
