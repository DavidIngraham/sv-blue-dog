"""Native installation admission for sizing searches and their result records.

This module transports budget inputs and native verdicts; SysML owns admission,
configuration matching and result eligibility. No geometry solve occurs here.
"""

from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.evidence.records import digest
from pathlib import Path
from tools.boat_analysis.model.runtime import (
    load_model,
    numerical_value,
    scalar_outputs,
)


def assess_installation(
    context="Reference",
    *,
    allocation_study=False,
    numerical_pass=False,
    parameters=None,
):
    """Return the current native assessment and provenance without hiding failures.

    context names a configured Gate case. parameters optionally maps the actual
    solver's fixedEquipmentKg and electronicsW inputs (kg and bus W). Omission
    uses the case's native inputs for early preflight. No verdict is cached across
    source revisions or changed solver inputs. This is fixed-equipment screening,
    not acceptance of an installed vessel or all operating modes.
    """
    model = load_model()
    name = (
        context if "::" in context else "BlueDogAnalysisSearchInstallation::" + context
    )
    arguments = dict(
        allocationStudy=allocation_study, numericalScreensPass=bool(numerical_pass)
    )
    if parameters is not None:
        arguments.update(
            actualFixedEquipmentKg=float(parameters["fixedEquipmentKg"]),
            actualElectronicsW=float(parameters["electronicsW"]),
        )
    result = model.run_analysis(name, named_arguments=arguments)
    if (
        result.diagnostics
        or not result.verdicts
        or not all(verdict.evaluated for verdict in result.verdicts)
    ):
        raise ValueError(f"Installation assessment did not evaluate: {result}")
    return dict(
        analysis=name,
        modelHash=model.hash,
        runtimeRevision=REVISION,
        adapterSha256=digest(Path(__file__)),
        satisfied=result.satisfied,
        verdicts=[verdict.explain() for verdict in result.verdicts],
        **numerical_value(scalar_outputs(model, name, result.outputs)),
    )


def require_installation(
    context="Reference", *, allocation_study=False, parameters=None
):
    """Stop before numerical search unless the native admission objective holds."""
    assessment = assess_installation(
        context, allocation_study=allocation_study, parameters=parameters
    )
    if not assessment["satisfied"]:
        raise ValueError(
            f"Search blocked for {assessment['configurationId']}: "
            f"{assessment['status']}. Complete the fixed-equipment installation "
            "or explicitly use --allocation-study for conditional sizing. "
            "Configuration mismatches must be corrected in either mode."
        )
    return assessment
