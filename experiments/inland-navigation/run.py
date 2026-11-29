"""Transport fixtures to native SysML; no navigation decisions are implemented here."""

from pathlib import Path
import sys
from fractions import Fraction
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from opensysml import EnumLiteral
from tools.boat_analysis.model.runtime import (
    load_model,
    analysis_input_types,
    scalar_outputs,
)

HERE = Path(__file__).resolve().parent
RULES = ROOT / "models/libraries/navigation"
SOURCES = [RULES / "inland-pair.sysml", RULES / "inland-obligations.sysml"]


@lru_cache(maxsize=16)
def input_types(model, analysis="InlandNavigationExperiment::Assess"):
    return analysis_input_types(model, analysis)


def load():
    """Load the pinned project, including model-owned synthetic observations."""
    return load_model()


def native_fixture(model, analysis):
    """Read the typed synthetic fixture; production inputs remain required."""
    fixture = "BlueDogRegressionNavigationFixtures::" + analysis.rsplit("::", 1)[-1]
    if model.eval(fixture + "::productionAnalysis") != analysis:
        raise ValueError("Fixture does not identify the requested assessment")
    return {
        "analysis": analysis,
        "base": {
            name: decode(model.eval(fixture + "::" + name))
            for name in input_types(model, analysis)
        },
    }


def native_fixtures(model):
    """Discover fixture definitions with the upstream metamodel API."""
    package = model.find("BlueDogRegressionNavigationFixtures")
    return [
        native_fixture(
            model, model.eval(element.qualified_name + "::productionAnalysis")
        )
        for element in package.property("ownedMember").elements
        if element.metaclass == "AnalysisCaseDefinition"
    ]


def decode(value):
    if isinstance(value, EnumLiteral):
        return value.literal_id.rsplit("::", 1)[-1]
    if isinstance(value, Fraction):
        return float(value)
    if isinstance(value, dict):
        return {k: decode(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [decode(v) for v in value]
    return value


def assess(model, inputs, analysis="InlandNavigationExperiment::Assess"):
    interface = input_types(model, analysis)
    if set(inputs) != set(interface):
        raise ValueError("Provide every declared input exactly once")
    args = {}
    for name, kind in interface.items():
        value = inputs[name]
        if kind.resolved_kind == "enumDef":
            enum = kind.resolved_id
            value = EnumLiteral(enum + "::" + value, enum)
        args[name] = value
    result = model.run_analysis(
        analysis,
        subject=analysis.rsplit("::", 1)[0] + "::context",
        named_arguments=args,
    )
    if not result:
        raise RuntimeError(str(result))
    return decode(scalar_outputs(model, analysis, result.outputs))


def main():
    """Run the native navigation objectives using the shared pytest reporting path.

    Historical results.json retains its original model and source identities.
    Current receipts are generated under build/analysis and contain per-case
    native identities, source fingerprints and the pinned runtime revision.
    """
    import subprocess

    destination = ROOT / "build/analysis/navigation-regression.xml"
    destination.parent.mkdir(parents=True, exist_ok=True)
    raise SystemExit(
        subprocess.call(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "tests/model/test_execution.py",
                "-k",
                "BlueDogRegressionNavigation",
                "--junitxml=" + str(destination),
            ],
            cwd=ROOT,
        )
    )


if __name__ == "__main__":
    main()
