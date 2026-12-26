"""Project native execution reports to JSON while retaining verdicts and units."""

from dataclasses import asdict, is_dataclass
from fractions import Fraction
from typing import Any


def _native_json(value: Any) -> Any:
    """JSON projection of native values; no objective or equation is recomputed."""
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, Fraction):
        return float(value)
    if isinstance(value, dict):
        return {str(key): _native_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_native_json(item) for item in value]
    from opensysml.verdict import CaseEvaluation

    if isinstance(value, CaseEvaluation):
        return {
            name: _native_json(getattr(value, name))
            for name in (
                "function_id",
                "arguments",
                "result",
                "error",
                "selected",
                "tied",
            )
        }
    if is_dataclass(value):
        return _native_json(asdict(value))
    if hasattr(value, "_pb"):
        from google.protobuf.json_format import MessageToDict

        return MessageToDict(
            value._pb,
            preserving_proto_field_name=True,
            always_print_fields_with_no_presence=True,
        )
    # Quantity and Unit are native client types, whose units must survive export.
    from opensysml.values import Quantity

    if isinstance(value, Quantity):
        return {
            "magnitude": _native_json(value.magnitude),
            "unit": _native_json(value.unit),
        }
    if isinstance(value, Exception):
        return {"error": type(value).__name__, "message": str(value)}
    raise TypeError(f"Unsupported native JSON value {type(value).__name__}")


def native_report(result: Any) -> dict[str, Any]:
    """Return the native assessment fields for a recorded experiment."""
    return {
        "outputs": _native_json(result.outputs),
        "verdicts": [_native_json(item) for item in result.verdicts],
        "instances": [_native_json(item) for item in result.instances],
        "diagnostics": [_native_json(item) for item in result.diagnostics],
        "verifications": [_native_json(item) for item in result.verifications],
        "evaluations": [_native_json(item) for item in result.evaluations],
        "standing": _native_json(result.standing),
    }
