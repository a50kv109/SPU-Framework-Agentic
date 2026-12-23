"""Independent versioning primitives for ACP Core."""
from __future__ import annotations

import re
from dataclasses import dataclass

CORE_VERSION = "2.0.0"
CONTRACT_VERSION = "2.0.0"

_SEMVER_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")


@dataclass(frozen=True, slots=True)
class SemVer:
    """Strict MAJOR.MINOR.PATCH semantic version."""

    major: int
    minor: int
    patch: int

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


def parse_semver(version: str, *, field_name: str = "version") -> SemVer:
    """Parse and validate a strict MAJOR.MINOR.PATCH version string."""
    if not isinstance(version, str):
        raise ValueError(f"{field_name} must be a string, got {type(version).__name__}")
    match = _SEMVER_RE.fullmatch(version)
    if match is None:
        raise ValueError(
            f"{field_name} must match strict SemVer MAJOR.MINOR.PATCH, got {version!r}"
        )
    major, minor, patch = (int(part) for part in match.groups())
    return SemVer(major=major, minor=minor, patch=patch)


def is_contract_compatible(
    block_contract_version: str,
    core_contract_version: str = CONTRACT_VERSION,
) -> bool:
    """Return True when block contract is compatible with the core contract.

    Per ACP_VERSIONING_POLICY:
      block.MAJOR == core.MAJOR and block.MINOR <= core.MINOR
    """
    block_ver = parse_semver(block_contract_version, field_name="block_contract_version")
    core_ver = parse_semver(core_contract_version, field_name="core_contract_version")
    return block_ver.major == core_ver.major and block_ver.minor <= core_ver.minor
