"""Module A (Input Adapter) and immutable domain data models for ACP-SPU."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from acp_core import (
    DiagnosticCategory,
    DiagnosticItem,
    DiagnosticLevel,
    is_finite_number,
    normalize_zero,
)

_ALLOWED_UNITS = ("minute", "hour", "day", "week", "month", "unit")


@dataclass(frozen=True, slots=True)
class ActivityInput:
    """Immutable specification of a single engineering activity."""

    id: str
    name: str
    duration: float
    predecessors: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "duration": float(normalize_zero(self.duration)),
            "id": self.id,
            "name": self.name,
            "predecessors": list(self.predecessors),
        }


@dataclass(frozen=True, slots=True)
class SpuNetworkInput:
    """Immutable normalized structural planning network input."""

    project_id: str
    unit: str
    activities: tuple[ActivityInput, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "activities": [act.to_dict() for act in self.activities],
            "project_id": self.project_id,
            "unit": self.unit,
        }


@dataclass(frozen=True, slots=True)
class SpuConfig:
    """Explicit deterministic configuration for spu.cpm_schedule."""

    allow_disconnected: bool = True
    float_tol: float = 1e-9
    max_critical_paths: int = 64

    def to_dict(self) -> dict[str, Any]:
        return {
            "allow_disconnected": self.allow_disconnected,
            "float_tol": float(normalize_zero(self.float_tol))
            if is_finite_number(self.float_tol)
            else self.float_tol,
            "max_critical_paths": self.max_critical_paths,
        }


@dataclass(frozen=True, slots=True)
class ActivityScheduleRecord:
    """Computed CPM timing record for one activity."""

    id: str
    name: str
    duration: float
    predecessors: tuple[str, ...]
    successors: tuple[str, ...]
    es: float
    ef: float
    ls: float
    lf: float
    tf: float
    ff: float
    critical: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "critical": self.critical,
            "duration": float(normalize_zero(self.duration)),
            "ef": float(normalize_zero(self.ef)),
            "es": float(normalize_zero(self.es)),
            "ff": float(normalize_zero(self.ff)),
            "id": self.id,
            "lf": float(normalize_zero(self.lf)),
            "ls": float(normalize_zero(self.ls)),
            "name": self.name,
            "predecessors": list(self.predecessors),
            "successors": list(self.successors),
            "tf": float(normalize_zero(self.tf)),
        }


def parse_spu_config(config: Any) -> tuple[SpuConfig | None, list[DiagnosticItem]]:
    """Parse and validate SpuConfig from None, SpuConfig, or Mapping."""
    if config is None:
        return SpuConfig(), []
    if isinstance(config, SpuConfig):
        raw: Mapping[str, Any] = config.to_dict()
    elif isinstance(config, Mapping):
        raw = config
    else:
        return None, [
            DiagnosticItem(
                code="INVALID_CONFIG",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="config",
                message=f"Expected mapping or SpuConfig, got {type(config).__name__}",
            )
        ]

    diags: list[DiagnosticItem] = []

    allow_disconnected = raw.get("allow_disconnected", True)
    if not isinstance(allow_disconnected, bool):
        diags.append(
            DiagnosticItem(
                code="INVALID_CONFIG",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="config.allow_disconnected",
                message="allow_disconnected must be a boolean",
            )
        )

    float_tol = raw.get("float_tol", 1e-9)
    if not is_finite_number(float_tol) or float_tol < 0:
        diags.append(
            DiagnosticItem(
                code="INVALID_CONFIG",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="config.float_tol",
                message="float_tol must be a finite non-negative number (bool excluded)",
            )
        )

    max_critical_paths = raw.get("max_critical_paths", 64)
    if (
        not isinstance(max_critical_paths, int)
        or isinstance(max_critical_paths, bool)
        or max_critical_paths < 1
        or max_critical_paths > 1024
    ):
        diags.append(
            DiagnosticItem(
                code="INVALID_CONFIG",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="config.max_critical_paths",
                message="max_critical_paths must be an integer between 1 and 1024",
            )
        )

    if diags:
        return None, diags

    return (
        SpuConfig(
            allow_disconnected=bool(allow_disconnected),
            float_tol=float(normalize_zero(float(float_tol))),
            max_critical_paths=int(max_critical_paths),
        ),
        [],
    )


def parse_network_input(
    input_data: Any,
) -> tuple[SpuNetworkInput | None, list[DiagnosticItem]]:
    """Module A — Input Adapter: parse and validate structural planning JSON/mapping."""
    if isinstance(input_data, SpuNetworkInput):
        raw: Mapping[str, Any] = input_data.to_dict()
    elif isinstance(input_data, Mapping):
        raw = input_data
    else:
        return None, [
            DiagnosticItem(
                code="INVALID_TYPE",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="input",
                message=f"Expected mapping or SpuNetworkInput, got {type(input_data).__name__}",
            )
        ]

    diags: list[DiagnosticItem] = []

    if "project_id" not in raw:
        diags.append(
            DiagnosticItem(
                code="MISSING_FIELD",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="input.project_id",
                message="Missing required field 'project_id'",
            )
        )
        project_id = ""
    else:
        raw_pid = raw["project_id"]
        if not isinstance(raw_pid, str) or not raw_pid.strip():
            diags.append(
                DiagnosticItem(
                    code="INVALID_FIELD",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field="input.project_id",
                    message="project_id must be a non-empty string",
                )
            )
            project_id = ""
        else:
            project_id = raw_pid.strip()

    raw_unit = raw.get("unit", "day")
    if not isinstance(raw_unit, str) or not raw_unit.strip():
        diags.append(
            DiagnosticItem(
                code="INVALID_FIELD",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="input.unit",
                message="unit must be a non-empty string",
            )
        )
        unit = "day"
    else:
        unit = raw_unit.strip()
        if unit not in _ALLOWED_UNITS:
            diags.append(
                DiagnosticItem(
                    code="INVALID_UNIT",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field="input.unit",
                    message=f"Unsupported time unit {unit!r}; expected one of {_ALLOWED_UNITS}",
                )
            )

    if "activities" not in raw:
        diags.append(
            DiagnosticItem(
                code="MISSING_FIELD",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="input.activities",
                message="Missing required field 'activities'",
            )
        )
        return None, diags

    raw_activities = raw["activities"]
    if not isinstance(raw_activities, Sequence) or isinstance(
        raw_activities, (str, bytes, bytearray)
    ):
        diags.append(
            DiagnosticItem(
                code="INVALID_TYPE",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="input.activities",
                message="activities must be a list of activity objects",
            )
        )
        return None, diags

    if len(raw_activities) == 0:
        diags.append(
            DiagnosticItem(
                code="EMPTY_NETWORK",
                category=DiagnosticCategory.INPUT,
                level=DiagnosticLevel.ERROR,
                field="input.activities",
                message="Network must contain at least one activity",
            )
        )
        return None, diags

    parsed_activities: list[ActivityInput] = []
    seen_ids: set[str] = set()

    for idx, item in enumerate(raw_activities):
        prefix = f"input.activities[{idx}]"
        if isinstance(item, ActivityInput):
            act_map: Mapping[str, Any] = item.to_dict()
        elif isinstance(item, Mapping):
            act_map = item
        else:
            diags.append(
                DiagnosticItem(
                    code="INVALID_TYPE",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=prefix,
                    message=f"Activity entry must be an object, got {type(item).__name__}",
                )
            )
            continue

        # id
        raw_id = act_map.get("id")
        if "id" not in act_map:
            diags.append(
                DiagnosticItem(
                    code="MISSING_FIELD",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"{prefix}.id",
                    message="Missing required field 'id'",
                )
            )
            act_id = ""
        elif not isinstance(raw_id, str) or not raw_id.strip():
            diags.append(
                DiagnosticItem(
                    code="INVALID_FIELD",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"{prefix}.id",
                    message="Activity id must be a non-empty string",
                )
            )
            act_id = ""
        else:
            act_id = raw_id.strip()
            if act_id in seen_ids:
                diags.append(
                    DiagnosticItem(
                        code="DUPLICATE_ACTIVITY_ID",
                        category=DiagnosticCategory.INPUT,
                        level=DiagnosticLevel.ERROR,
                        field=f"{prefix}.id",
                        message=f"Duplicate activity id {act_id!r}",
                    )
                )
            else:
                seen_ids.add(act_id)

        # name
        if "name" not in act_map:
            diags.append(
                DiagnosticItem(
                    code="MISSING_FIELD",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"{prefix}.name",
                    message="Missing required field 'name'",
                )
            )
            act_name = ""
        else:
            raw_name = act_map["name"]
            if not isinstance(raw_name, str) or not raw_name.strip():
                diags.append(
                    DiagnosticItem(
                        code="INVALID_FIELD",
                        category=DiagnosticCategory.INPUT,
                        level=DiagnosticLevel.ERROR,
                        field=f"{prefix}.name",
                        message="Activity name must be a non-empty string",
                    )
                )
                act_name = ""
            else:
                act_name = raw_name.strip()

        # duration
        if "duration" not in act_map:
            diags.append(
                DiagnosticItem(
                    code="MISSING_FIELD",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"{prefix}.duration",
                    message="Missing required field 'duration'",
                )
            )
            duration_val = 0.0
        else:
            raw_dur = act_map["duration"]
            if not is_finite_number(raw_dur):
                diags.append(
                    DiagnosticItem(
                        code="NON_FINITE_DURATION",
                        category=DiagnosticCategory.INPUT,
                        level=DiagnosticLevel.ERROR,
                        field=f"{prefix}.duration",
                        message=f"Duration must be a finite number (bool excluded), got {raw_dur!r}",
                    )
                )
                duration_val = 0.0
            elif float(raw_dur) < 0.0:
                diags.append(
                    DiagnosticItem(
                        code="NEGATIVE_DURATION",
                        category=DiagnosticCategory.INPUT,
                        level=DiagnosticLevel.ERROR,
                        field=f"{prefix}.duration",
                        message=f"Duration must be non-negative (>= 0), got {raw_dur!r}",
                    )
                )
                duration_val = 0.0
            else:
                duration_val = float(normalize_zero(float(raw_dur)))

        # predecessors
        raw_preds = act_map.get("predecessors", [])
        if raw_preds is None:
            raw_preds = []
        preds_clean: list[str] = []
        if not isinstance(raw_preds, Sequence) or isinstance(
            raw_preds, (str, bytes, bytearray)
        ):
            diags.append(
                DiagnosticItem(
                    code="INVALID_TYPE",
                    category=DiagnosticCategory.INPUT,
                    level=DiagnosticLevel.ERROR,
                    field=f"{prefix}.predecessors",
                    message="predecessors must be a sequence of activity id strings",
                )
            )
        else:
            seen_preds: set[str] = set()
            for p_idx, p_val in enumerate(raw_preds):
                if not isinstance(p_val, str) or not p_val.strip():
                    diags.append(
                        DiagnosticItem(
                            code="INVALID_FIELD",
                            category=DiagnosticCategory.INPUT,
                            level=DiagnosticLevel.ERROR,
                            field=f"{prefix}.predecessors[{p_idx}]",
                            message="Predecessor id must be a non-empty string",
                        )
                    )
                else:
                    p_str = p_val.strip()
                    if p_str not in seen_preds:
                        seen_preds.add(p_str)
                        preds_clean.append(p_str)

        parsed_activities.append(
            ActivityInput(
                id=act_id,
                name=act_name,
                duration=duration_val,
                predecessors=tuple(preds_clean),
            )
        )

    if diags:
        return None, diags

    return (
        SpuNetworkInput(
            project_id=project_id,
            unit=unit,
            activities=tuple(parsed_activities),
        ),
        [],
    )
