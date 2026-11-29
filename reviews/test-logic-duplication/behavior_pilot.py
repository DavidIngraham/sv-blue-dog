"""Bounded native recovery-gate pilot with an independent requirement and mutation.

Run from the project root with the pinned client/service. This is software
capability evidence, not physical acceptance or a proof across simulator calls.
The fixture binds the production requirement; it copies no acceptance predicate.
"""

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from probe_api import encode
from tools.boat_analysis.model.runtime import parse_model, source_files
from tests.native_edits import replace_unique

WRAPPER = """package NativeBehaviorPilot {
    action def RecoveryGate :> BlueDog::Behavior::Contracts::RecoveryActuationGate {
        requirement policy : BlueDog::Requirements::MotorQualificationInvariant {
            attribute :>> qualificationStateKnown = RecoveryGate::qualificationStateKnown;
            attribute :>> qualifying = RecoveryGate::qualifying;
            attribute :>> motorEnabled = RecoveryGate::motorEnable;
        }
    }
}"""


def main():
    """Record successful checks or exact upstream failures for both model variants."""
    from opensysml.errors import OpenSysMLError
    from tools.boat_analysis.model.install import REVISION

    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in source_files())
    acceptance = ROOT / "tests/fixtures/shared-acceptance.sysml"
    sources += (
        (str(acceptance), acceptance.read_text(encoding="utf-8")),
        ("native-behavior-pilot.sysml", WRAPPER),
    )
    mutant = replace_unique(
        sources,
        "and qualificationStateKnown and not qualifying and disqualificationStored\n",
        "and not qualifying and disqualificationStored\n",
    )
    inputs = dict(
        recoveryRequested=True,
        commandApplicable=True,
        recoveryAuthorized=True,
        qualificationStateKnown=False,
        qualifying=False,
        disqualificationStored=True,
        recoveryPathAvailable=True,
        inhibitActive=False,
    )
    report = dict(
        runtimeRevision=REVISION,
        bounds=dict(depth=8, states=32, timeout=5),
        results={},
        sourceHashes={
            name: hashlib.sha256(text.encode()).hexdigest() for name, text in sources
        },
        driverSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    )
    for label, documents in (
        ("production", sources),
        ("missing_qualification_guard", mutant),
    ):
        try:
            model = parse_model(documents, strict=True)
            bounded = model.check_action(
                "NativeBehaviorPilot::RecoveryGate",
                inputs=inputs,
                properties=["NativeBehaviorPilot::RecoveryGate::policy"],
                diverge=["motorEnable"],
                witness=True,
                **report["bounds"],
            )
            output_values = model.execute_action(
                "BlueDog::Behavior::Contracts::RecoveryActuationGate", inputs=inputs
            )
            verdict = model.verify_requirement(
                "SharedAcceptanceTests::MotorQualificationInvariant",
                named_arguments=dict(
                    qualificationStateKnown=False,
                    qualifying=False,
                    motorEnabled=output_values["motorEnable"],
                ),
            )
            assert verdict.evaluated
            assert verdict.holds is (label == "production")
            report["results"][label] = dict(
                modelHash=model.hash,
                bounded=bounded,
                motorEnable=output_values["motorEnable"],
                requirement=verdict,
            )
        except OpenSysMLError as error:
            report["results"][label] = dict(
                errorType=type(error).__name__, error=str(error)
            )
    report["adoption"] = (
        "Retain execution and persistence tests: the bounded property is evaluated before motorEnable exists; no bounded safety proof is claimed."
    )
    output = ROOT / "build/analysis/test-logic-duplication/behavior-pilot.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, default=encode, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, default=encode, indent=2))


if __name__ == "__main__":
    main()
