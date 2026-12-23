# Limitations — ACP-SPU 0.1.0

Version `0.1.0` intentionally restricts scope to deterministic Finish-to-Start (FS) CPM networks:
- No PERT three-point duration variance.
- No resource-constrained scheduling or leveling.
- No lag/lead offsets or SS/FF/SF dependency types.
- Critical path enumeration caps at `config.max_critical_paths` (default 64) to guard against combinatorial explosion on highly symmetric synthetic DAGs.
