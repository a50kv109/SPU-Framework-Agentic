"""CLI JSON bridge for invoking ACP-SPU through ACP Core safe_invoke()."""

from __future__ import annotations

import io
import json
import sys
import unittest
from pathlib import Path
from typing import Any

from acp_core import CONTRACT_VERSION, CORE_VERSION, safe_invoke

from .block import SpuCpmScheduleBlock

_PKG_ROOT = Path(__file__).resolve().parents[2]


def _load_schemas() -> dict[str, Any]:
    schemas_dir = Path(__file__).resolve().parent / "schemas"
    result: dict[str, Any] = {}
    for name in ("input", "config", "output"):
        p = schemas_dir / f"{name}.json"
        if p.exists():
            result[name] = json.loads(p.read_text(encoding="utf-8"))
    return result


def cmd_evaluate() -> int:
    raw_text = sys.stdin.read()
    try:
        req = json.loads(raw_text) if raw_text.strip() else {}
    except json.JSONDecodeError as exc:
        print(json.dumps({"error": f"Invalid JSON payload: {exc}"}))
        return 1

    if isinstance(req, dict) and "input" in req:
        input_data = req["input"]
        config = req.get("config", None)
    else:
        input_data = req
        config = None

    block = SpuCpmScheduleBlock()
    report = safe_invoke(
        block,
        input_data,
        config,
        include_config_fingerprint=True,
    )
    print(report.to_json())
    return 0


def cmd_passport() -> int:
    block = SpuCpmScheduleBlock()
    out = {
        "core_version": CORE_VERSION,
        "contract_version": CONTRACT_VERSION,
        "spec": block.spec.to_dict(),
        "schemas": _load_schemas(),
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0


def cmd_test() -> int:
    tests_dir = _PKG_ROOT / "tests"
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(tests_dir))
    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=2)
    result = runner.run(suite)

    failures = [
        {"test": str(test), "trace": trace} for test, trace in result.failures
    ]
    errors = [
        {"test": str(test), "trace": trace} for test, trace in result.errors
    ]

    summary = {
        "passed": result.wasSuccessful(),
        "tests_run": result.testsRun,
        "failures": failures,
        "errors": errors,
        "output": stream.getvalue(),
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "evaluate"
    if mode == "evaluate":
        return cmd_evaluate()
    if mode == "passport":
        return cmd_passport()
    if mode == "test":
        return cmd_test()
    print(json.dumps({"error": f"Unknown command: {mode}"}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
