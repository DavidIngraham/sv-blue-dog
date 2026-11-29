"""Explicit application scalar boundaries over native collection-valued replies."""

from types import SimpleNamespace
import pytest
from tools.boat_analysis.model.runtime import scalar_outputs, scalar_calculation


class Model:
    def __getitem__(self, name):
        return SimpleNamespace(
            members=lambda **kwargs: [
                SimpleNamespace(name="input", metadata={"direction": "in"}),
                SimpleNamespace(name="flag", metadata={"direction": "out"}),
                SimpleNamespace(
                    name="vector", metadata={"direction": "out", "multiplicity": "[1]"}
                ),
                SimpleNamespace(name="unmaterialized", metadata={"direction": "out"}),
            ]
        )


def test_scalar_boundary_preserves_explicit_single_element_vectors_and_native_reply():
    reply = {"input": [9], "flag": [False], "vector": [4]}
    assert scalar_outputs(Model(), "P::action", reply) == {
        "input": 9,
        "flag": False,
        "vector": [4],
    }
    assert reply == {"input": [9], "flag": [False], "vector": [4]}


@pytest.mark.parametrize("values", [[], [False, True]])
def test_scalar_boundary_rejects_zero_and_multiple_values(values):
    with pytest.raises(ValueError, match="requires one value"):
        scalar_outputs(Model(), "P::action", {"flag": values, "vector": [4]})


@pytest.mark.parametrize("value, expected", [(False, False), ([False], False)])
def test_scalar_calculation_keeps_false(value, expected):
    model = SimpleNamespace(calc=lambda *args, **kwargs: SimpleNamespace(value=value))
    assert scalar_calculation(model, "P::decision") is expected


@pytest.mark.parametrize("value", [[], [1, 2]])
def test_scalar_calculation_rejects_non_scalar_cardinality(value):
    model = SimpleNamespace(calc=lambda *args, **kwargs: SimpleNamespace(value=value))
    with pytest.raises(ValueError, match="requires one result"):
        scalar_calculation(model, "P::decision")
