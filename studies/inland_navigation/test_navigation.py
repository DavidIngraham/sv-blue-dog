import pytest
import run as experiment

MODEL = experiment.load()
FIXTURE = experiment.native_fixture(MODEL, "InlandNavigationExperiment::Assess")


@pytest.fixture(scope="module")
def model():
    return experiment.load()


def test_missing_input_is_not_defaulted(model):
    inputs = dict(FIXTURE["base"])
    del inputs["inSight"]
    with pytest.raises(ValueError, match="every declared input"):
        experiment.assess(model, inputs)


def test_native_interface_matches_transport_schema(model):
    assert set(experiment.input_types(model)) == set(FIXTURE["base"])


def test_reusable_rule_sources_are_loaded_once():
    from tools.boat_analysis.model.runtime import model_files

    assert set(experiment.SOURCES) <= set(model_files())
    assert not (experiment.HERE / "navigation.sysml").exists()


EXTENDED = [
    fixture
    for fixture in experiment.native_fixtures(MODEL)
    if fixture["analysis"] != FIXTURE["analysis"]
]


@pytest.mark.parametrize("suite", EXTENDED, ids=[s["analysis"] for s in EXTENDED])
def test_extended_interface_and_missing_input(model, suite):
    assert set(experiment.input_types(model, suite["analysis"])) == set(suite["base"])
    inputs = dict(suite["base"])
    inputs.pop(next(iter(inputs)))
    with pytest.raises(ValueError, match="every declared input"):
        experiment.assess(model, inputs, suite["analysis"])


def test_native_required_input_is_not_defaulted(model):
    from opensysml import EnumLiteral

    inputs = dict(FIXTURE["base"])
    del inputs["inSight"]
    kinds = experiment.input_types(model)
    args = {
        k: EnumLiteral(kinds[k].resolved_id + "::" + v, kinds[k].resolved_id)
        if kinds[k].resolved_kind == "enumDef"
        else v
        for k, v in inputs.items()
    }
    with pytest.raises(Exception, match="unbound parameter"):
        model.run_analysis(
            "InlandNavigationExperiment::Assess",
            subject="InlandNavigationExperiment::context",
            named_arguments=args,
        )
