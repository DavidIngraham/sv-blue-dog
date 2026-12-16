"""Apply the planning decomposition through the pinned native model editor.

Run once from the repository root with ``python -m
reviews.hierarchical_planning.apply_architecture``. Existing top-level guidance
and exchange identities are preserved. Refuses an already applied decomposition
or concurrently changed source; writes only native-returned edited documents.
New package declarations must already be present before this integration step.
"""

from pathlib import Path
from types import SimpleNamespace

from tools.boat_analysis.model.runtime import connection, source_files


class DocumentEdits:
    """Group native operations by owning document; the pinned editor targets its first source."""

    def __init__(self, model, snapshots):
        self.snapshots = snapshots
        self.owners = {
            element.id: document
            for document, root in zip(model.documents, model.roots, strict=True)
            for element in root.children()
            if element.kind == "package"
        }
        self.groups = {}

    def __getattr__(self, method):
        def record(owner, *args, **kwargs):
            paths = [
                path
                for package, path in self.owners.items()
                if owner == package or owner.startswith(package + "::")
            ]
            if len(paths) != 1:
                raise ValueError(owner)
            self.groups.setdefault(paths[0], []).append((method, owner, args, kwargs))

        return record

    def apply(self):
        """Stage native edits and return documents only after complete resolution."""
        current = dict(self.snapshots)
        changed = {}
        for document, operations in self.groups.items():
            print("Editing", document, flush=True)
            ordered = [(document, current[document])] + [
                (p, s) for p, s in current.items() if p != document
            ]
            editor = connection().parse_sources(ordered, strict=False).edit()
            for method, owner, args, kwargs in operations:
                getattr(editor, method)(owner, *args, **kwargs)
            for result in editor.apply().documents:
                current[result.name] = result.content
                changed[result.name] = result
        # No source is written unless the complete integrated model resolves.
        connection().parse_sources(tuple(current.items()), strict=True)
        return SimpleNamespace(documents=list(changed.values()))


def main():
    """Add typed responsibilities, flows and scoped MCU allocations atomically per file."""
    snapshots = {str(path): path.read_text(encoding="utf-8") for path in source_files()}
    model = connection().parse_sources(tuple(snapshots.items()), strict=False)
    logical = "BlueDogArchitectureLogical"
    guidance = logical + "::Guidance"
    if model.get(guidance + "::reachPlanner") is not None:
        raise RuntimeError("Planning decomposition already exists")
    editor = DocumentEdits(model, snapshots)
    planning = "BlueDogPlanningArchitecture::"
    parts = {
        "situation": "SituationEstimation",
        "reachPlanner": "ReachPlanner",
        "tacticalPlanner": "TacticalPlanner",
        "control": "FeedbackControl",
    }
    for name, kind in parts.items():
        editor.add_part(guidance, name, type=planning + kind)
    for name, kind in {
        "observations": planning + "ObservationInput",
        "intent": planning + "IntentInput",
        "tracks": logical + "::TracksInput",
        "reserve": logical + "::ReserveInput",
        "feedback": planning + "FeedbackOutput",
    }.items():
        editor.add_port(guidance, name, type=kind)
    editor.add_port(
        logical + "::NavigationEstimation",
        "planning",
        type=planning + "ObservationOutput",
    )
    editor.add_port(
        logical + "::MissionSupervision", "intent", type=planning + "IntentOutput"
    )
    editor.add_port(
        logical + "::MissionSupervision",
        "planningFeedback",
        type=planning + "FeedbackInput",
    )
    editor.add_documentation(
        guidance,
        "Primary sailing hierarchy: situation estimation, moving-horizon reach planning, "
        "tactical maneuver planning and feedback control. Internal exchanges are MCU "
        "software contracts, not a task schedule. Candidate algorithms are unselected; "
        "the existing supervisor and actuator consumer retain permission authority.",
    )
    editor.add_documentation(
        logical + "::NavigationEstimation",
        "Estimate position, attitude and heave from navigation/inertial observations "
        "in the shared Rust application. The planning output carries full INS motion and optional onboard wave-encounter "
        "estimates with uncertainty. It does not expose simulator truth. Sensor/estimator "
        "selection, convergence and incoming-wave observability require evidence; "
        "this is not an implemented or qualified estimator.",
        replace=True,
    )
    editor.add_documentation(
        logical + "::MissionSupervision",
        "Supply current mission/gate/domain intent from the configured course and "
        "retained progress. Consume planner rejection/failure without treating success "
        "as permission or clearing restrictions. Tactical urgency cannot delay "
        "existing avoidance/abort response.",
    )
    flows = {
        "navigationBelief": ("navigation.estimate", "situation.navigation.estimate"),
        "windBelief": ("wind.estimate", "situation.wind.estimate"),
        "motionBelief": (
            "observations.observation",
            "situation.observations.observation",
        ),
        "reachBelief": ("situation.belief.belief", "reachPlanner.belief.belief"),
        "tacticalBelief": ("situation.belief.belief", "tacticalPlanner.belief.belief"),
        "controlBelief": ("situation.belief.belief", "control.belief.belief"),
        "missionIntent": ("intent.intent", "reachPlanner.intent.intent"),
        "reachProposal": ("reachPlanner.plans.plan", "tacticalPlanner.plans.plan"),
        "maneuverDirective": (
            "tacticalPlanner.directives.directive",
            "control.directives.directive",
        ),
        "achievedMotion": (
            "control.achieved.feedback",
            "tacticalPlanner.achieved.feedback",
        ),
        "replanFeedback": (
            "tacticalPlanner.feedback.feedback",
            "reachPlanner.feedback.feedback",
        ),
        "supervisorFeedback": (
            "tacticalPlanner.feedback.feedback",
            "feedback.feedback",
        ),
        "controlCommands": ("control.commands.command", "commands.command"),
    }
    for target in ("reachPlanner", "tacticalPlanner"):
        for port, payload in (
            ("tracks", "observation"),
            ("boundary", "assessment"),
            ("reserve", "assessment"),
        ):
            flows[target + port.title()] = (
                f"{port}.{payload}",
                f"{target}.{port}.{payload}",
            )
    for target in ("reachPlanner", "tacticalPlanner", "control"):
        flows[target + "Permissions"] = (
            "permissions.permission",
            f"{target}.permissions.permission",
        )
    for name, (source, target) in flows.items():
        editor.add_flow(guidance, source, target, name=name)
    vessel_flows = {
        "planningObservations": (
            "navigation.planning.observation",
            "guidance.observations.observation",
        ),
        "planningIntent": ("supervision.intent.intent", "guidance.intent.intent"),
        "planningTracks": (
            "trafficObservation.tracks.observation",
            "guidance.tracks.observation",
        ),
        "planningReserve": ("energy.reserve.assessment", "guidance.reserve.assessment"),
        "planningFeedback": (
            "guidance.feedback.feedback",
            "supervision.planningFeedback.feedback",
        ),
    }
    for name, (source, target) in vessel_flows.items():
        editor.add_flow(logical + "::LogicalVessel", source, target, name=name)
    correspondence = "BlueDogArchitectureCorrespondence"
    for name in vessel_flows:
        mapping = name + "Internal"
        editor.add_allocation(
            correspondence,
            "vessel." + name,
            "ic01.primaryController",
            name=mapping,
            type="BlueDogArchitectureContracts::IC01InternalExchange",
        )
        editor.add_attribute(
            correspondence + "::" + mapping,
            "path",
            redefines=["path"],
            value="BlueDogArchitectureContracts::ImplementationPath::primary",
        )
        editor.add_attribute(
            correspondence + "::" + mapping,
            "scope",
            redefines=["scope"],
            value='"Primary MCU planning interaction; payload, ordering and deadlines require firmware integration evidence"',
        )
    deployment = "BlueDogControlDeployment"
    for name in parts:
        for suffix, target in {
            "IC01": "BlueDogArchitecturePhysical::ic01.primaryController",
            "NR01": "nr01.controller",
            "Concept": "futureOcean.controller",
        }.items():
            editor.add_allocation(
                deployment,
                "applications.control.guidance." + name,
                target,
                name=name + suffix,
            )
    editor.add_documentation(
        "BlueDogFirmwareArchitecture::VesselControlRust",
        "MCU-resident Rust owns navigation including heave, collision assessment "
        "subject to memory/deadline fit, and final output authority. An absent "
        "optional companion never removes navigation/control code; loss of required "
        "traffic observations invokes existing mission policy. "
        "Guidance decomposes into shared Rust situation, reach-planning, tactical "
        "and feedback-control responsibilities. One primary MCU is the baseline; "
        "INS and planner timing/memory must be measured together. No dual-core "
        "processor or RTOS is selected. These are modules, not one task per box.",
        replace=True,
    )
    editor.add_documentation(
        "BlueDogMethod::Scenarios::SelectNavigationGuidance",
        "Invalid navigation cannot authorize sailing; separate supervisor "
        "permission inhibits actuation. Refined by BlueDogPlanningBehavior: update an ordered reach plan, assess "
        "tactical initiation and execute feedback control with achieved feedback. "
        "These asynchronous responsibilities do not imply a full optimizer solve "
        "on every navigation update. Descriptive actions are not running firmware.",
        replace=True,
    )
    result = editor.apply()
    for document in result.documents:
        path = Path(document.name)
        if path.read_text(encoding="utf-8") != snapshots[document.name]:
            raise RuntimeError("Concurrent source change: " + document.name)
    for document in result.documents:
        Path(document.name).write_text(document.content, encoding="utf-8", newline="")
        print(document.name)


if __name__ == "__main__":
    main()
