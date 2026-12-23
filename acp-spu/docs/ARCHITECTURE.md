# Architecture — acp-spu

See root `ARCHITECTURE.md` for system layering. Within `acp_spu`, execution proceeds strictly through:
`parse_network_input` -> `build_graph` -> `validate_network` -> `topological_sort` -> `compute_cpm` -> `build_computation_report`.
Invalid networks fail validation cleanly and never enter CPM calculation.
