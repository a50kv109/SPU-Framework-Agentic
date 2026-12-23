"""Domain-neutral execution result wrapper preserving ACP Core ComputationReport."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from acp_core import ComputationReport, DiagnosticItem, canonical_json


@dataclass(frozen=True, slots=True)
class SpuExecutionResult:
    """Normalized execution output pairing SPU task metadata with ACP ComputationReport."""

    structure_id: str
    structure_type: str
    structural_model_id: str
    primitive_id: str
    primitive_version: str
    domain_id: str
    visualization_kind: str
    spu_validation_passed: bool
    spu_diagnostics: tuple[DiagnosticItem, ...]
    report: ComputationReport[Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "report": self.report.to_dict(),
            "spu": {
                "domain_id": self.domain_id,
                "primitive_id": self.primitive_id,
                "primitive_version": self.primitive_version,
                "spu_diagnostics": [d.to_dict() for d in self.spu_diagnostics],
                "spu_validation_passed": self.spu_validation_passed,
                "structural_model_id": self.structural_model_id,
                "structure_id": self.structure_id,
                "structure_type": self.structure_type,
                "visualization_kind": self.visualization_kind,
            },
        }

    def to_json(self) -> str:
        return canonical_json(self.to_dict())
