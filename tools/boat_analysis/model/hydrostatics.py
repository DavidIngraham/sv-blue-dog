"""Independent interpreter reference experiments for hydrostatics and actuation."""

from tools.boat_analysis.evidence.records import output_path


def prepare():
    """Write native hydrostatics and actuation example outputs for inspection."""
    from tools.boat_analysis.model.runtime import native

    audit = native(
        "-analysis",
        "BlueDogAnalysisHydrostatics::analyticExample",
        "-json",
    )
    output_path("hydrostatics-audit.json").write_text(audit, encoding="utf-8")
    actuator = native(
        "-analysis",
        "BlueDogAnalysisWingActuator::accountingExample",
        "-json",
    )
    output_path("wing-actuator-audit.json").write_text(actuator, encoding="utf-8")


if __name__ == "__main__":
    prepare()
