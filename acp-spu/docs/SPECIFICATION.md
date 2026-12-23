# Specification — spu.cpm_schedule

JSON contracts are defined in `src/acp_spu/schemas/input.json`, `config.json`, and `output.json`.
All numeric outputs normalize `-0.0` to `0.0` and reject non-finite numbers via `acp-core`.
