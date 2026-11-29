"""Reusable calculation packages execute without the boat project."""

from tools.boat_analysis.model.runtime import parse_model


def test_new_calculation_file_executes_without_python_dispatch_edits():
    source = """package IndependentMechanics {
        calc def Scale {
            in force : ScalarValues::Real;
            in factor : ScalarValues::Real;
            return : ScalarValues::Real[1]; force * factor
        }
    }"""
    model = parse_model((("independent-mechanics.sysml", source),), strict=True)
    assert model.calc("IndependentMechanics::Scale", arguments=[5.0, 2.0]).value == 10.0
