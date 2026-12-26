"""Exercise SC-01 command scope, directed channels and fail-closed decisions in OpenSysML."""

from pathlib import Path

import pytest

from tests.native_edits import replace_unique
from tools.boat_analysis.model.runtime import (
    ROOT,
    model_snapshot,
    parse_model,
    scalar_calculation,
)
from tools.boat_analysis.science import implementation_map, science_model, verification_plan

BOUNDARY = "BlueDogCommandBoundary::"
SCIENCE = "BlueDogScience::"
STATION = SCIENCE + "operations::shoreReview::station"
VC1 = SCIENCE + "Core::vc1"

# The acceptance fixture is intentionally independent of the repository's path
# metadata. An existing adapter can be just as wrong as a missing test.
# Clause -> parent short ID, scoped check, owner, implementation and exercise.
EXPECTED = {
    "dispatchAuthority": (
        "SC-030",
        "reviewDispatch",
        STATION + "::accessService",
        "shore/station/src/application.rs",
        "shore/backend/tests/fleet.py",
    ),
    "localAcceptance": (
        "SC-030",
        "rejectReplay",
        VC1,
        "shore/gateway/src/lib.rs",
        "shore/gateway/tests/edge.rs",
    ),
    "operatorFeedback": (
        "SC-030",
        "explainDecision",
        STATION,
        "shore/web/ops/fleet.js",
        "shore/web/tests/pages.mjs",
    ),
    "virtualReadiness": (
        "SC-030",
        "isolateDemo",
        BOUNDARY + "SimulatedPath::craft",
        "shore/station/src/demo.rs",
        "shore/backend/tests/fleet.py",
    ),
    "retainInhibit": (
        "SC-026",
        "restartInhibited",
        VC1,
        "vessel/avionics/controller/firmware/src/bridge.rs",
        "vessel/avionics/controller/firmware/tests/signed.rs",
    ),
    "activationSeparation": (
        "SC-011",
        "challengeActivation",
        SCIENCE + "vessel::core",
        "shore/gateway/src/journal.rs",
        "shore/web/tests/station.mjs",
    ),
    "chartSeparation": (
        "SC-031",
        "challengeChart",
        STATION + "::chartPreparation",
        "shore/gateway/src/journal.rs",
        "shore/web/tests/station.mjs",
    ),
    "projectionOnly": (
        "SC-032",
        "challengeProjection",
        STATION + "::publication",
        "shore/station/src/public.rs",
        "shore/backend/tests/smoke.py",
    ),
}


@pytest.fixture(scope="module")
def model():
    """Share one immutable SC-01 model. Mutations use isolated native snapshots."""
    return science_model()


def assert_scope(model, requirement, scope, row):
    """Follow both parent identities and require the intended implementation and test."""
    clause = scope.removeprefix(BOUNDARY)
    identity, check, owner, implementation, exercise = EXPECTED[clause]
    definition = model.get(requirement).type_facts.resolved_id
    assert model.get(definition).property("shortName").values == [identity]
    assert model.get(row["procedure"]).property("shortName").values == ["V-" + identity]
    assert row["check"] == BOUNDARY + check
    assert row["allocation"] == owner
    for key, target in (("implementation", implementation), ("exercise", exercise)):
        assert (ROOT / row[key]).is_file(), f"Missing {key} for {clause}"
        assert Path(row[key]) == Path("projects", target), f"Wrong {key} for {clause}"


def test_scoped_coverage(model):
    """Every narrower obligation retains the approved SC and V-SC identities."""
    seen = set()
    for parent, plan in verification_plan(model).items():
        for scope, row in plan.get("scopes", {}).items():
            assert_scope(model, parent, scope, row)
            assert scope not in seen
            seen.add(scope)
    assert seen == {BOUNDARY + key for key in EXPECTED}


@pytest.mark.parametrize(
    "field,wrong,reason",
    [
        ("exercise", "projects/shore/backend/tests/station.mjs", "Wrong exercise"),
        ("implementation", "projects/shore/gateway/src/lib.rs", "Wrong implementation"),
        ("exercise", "projects/shore/web/tests/absent.mjs", "Missing exercise"),
    ],
)
def test_reject_misbound_activation_evidence(model, field, wrong, reason):
    """The identically named WASM framing helper is no activation procedure."""
    bindings = implementation_map()["commands"]
    bindings[BOUNDARY + "challengeActivation"][field] = wrong
    parent = "BlueDogScienceRequirements::firmwareService"
    scope = BOUNDARY + "activationSeparation"
    if reason.startswith("Missing"):
        with pytest.raises(ValueError, match=reason):
            verification_plan(model, bindings)
        return
    row = verification_plan(model, bindings)[parent]["scopes"][scope]
    with pytest.raises(AssertionError, match=reason):
        assert_scope(model, parent, scope, row)


def test_different_existing_procedure_is_not_coverage(model):
    """A valid test definition for recovery cannot verify access control."""
    changed = replace_unique(
        model_snapshot(model),
        "verification explainDecision : VerifyShoreAccess",
        "verification explainDecision : VerifyGeographicRecovery",
    )
    with pytest.raises(ValueError, match="Misbound command scope .*operatorFeedback"):
        verification_plan(parse_model(changed, strict=True))


def owners(model):
    """Read action allocations in their declaration context, including inherited parts."""
    return {
        name[0]: tuple(part.id for part in assigned)
        for name, assigned in (
            row.cells for row in model.run_document_query(BOUNDARY + "Responsibilities")
        )
    }


def test_controller_owns_acceptance_even_when_a_simulator_is_present(model):
    """Divert acceptance to the simulator in a private snapshot and detect the change."""
    expected = {
        "requestTask": (SCIENCE + "operations::dutyOperator",),
        "reviewAndSign": (STATION + "::accessService",),
        "receiveCommand": (VC1,),
        "prioritizeStop": (STATION + "::accessService",),
        "cancelPassage": (VC1,),
        "reportOutcome": (STATION,),
        "retainDecision": (VC1,),
        "applyFault": (BOUNDARY + "SimulatedPath::simulator",),
    }
    assert owners(model) == expected
    diverted = replace_unique(
        model_snapshot(model),
        "allocate receiveCommand to BlueDogScience::vessel.core.vc1;",
        "allocate receiveCommand to hostedDemo.simulator;",
    )
    wrong = owners(parse_model(diverted, strict=True))
    assert wrong == dict(expected, receiveCommand=expected["applyFault"])
    assert wrong != expected


def test_deployment_and_channel_isolation(model):
    """The public, upload, control and trial paths have different native port types."""
    for name, kind in (
        ("field", "ControlPath"),
        ("hostedDemo", "SimulatedPath"),
        ("browserDemo", "SimulatedPath"),
    ):
        endpoint = model.get(BOUNDARY + name)
        assert endpoint.type_facts.resolved_id == BOUNDARY + kind
        local = {p.name for p in endpoint.children() if p.kind == "partUsage"}
        assert local == (set() if name == "browserDemo" else {"maintenance"})
    connections = {}
    for row in model.run_document_query(BOUNDARY + "Channels"):
        _, contract, peer = row.cells
        if not peer:
            continue
        assert len(peer) == len(contract) == 1
        source = model.get(contract[0].id)
        assert (
            model.get(peer[0].id).type_facts.resolved_id
            == source.id + "::~" + source.name
        )
        connections[row.element.id.removeprefix(BOUNDARY)] = (
            contract[0].id.removeprefix(BOUNDARY),
            peer[0].id.removeprefix(BOUNDARY),
        )
    assert connections == {
        "ControlPath::desk::client": ("OperatorClient", "Station::desk"),
        "Station::dispatch": ("CommandService", "Endpoint::commands"),
        "Endpoint::observations": ("Producer", "Station::telemetry"),
        "Station::publicFeed": ("Publication", "ControlPath::reader::feed"),
        "SimulatedPath::plugin::experiment": (
            "Experiment",
            "SimulatedPath::simulator::controls",
        ),
        "SimulationStation::radio": (
            "RadioEndpoint",
            "SimulatedPath::simulator::shoreRadio",
        ),
        "VirtualEndpoint::radio": (
            "RadioEndpoint",
            "SimulatedPath::simulator::vesselRadio",
        ),
        "VirtualEndpoint::vesselHal": (
            "DeviceHal",
            "SimulatedPath::simulator::vesselIo",
        ),
        "SimulatedPath::windHead::hal": (
            "DeviceHal",
            "SimulatedPath::simulator::windIo",
        ),
        "VirtualEndpoint::windBus": ("WindClient", "SimulatedPath::windHead::uart"),
        "Maintenance::manager::release": (
            "BlueDogScienceUpdates::UpdateClient",
            "Maintenance::installedDevice::intake",
        ),
        "Maintenance::manager::chart": (
            "ChartPublisher",
            "Maintenance::installedDevice::map",
        ),
    }


def test_information_direction_and_payloads(model):
    """A new grant field on an upload, observation or truth port changes the contract."""
    for port, expected in {
        "Publication": {"projection": ("out", "PublicObservation")},
        "Producer": {"observation": ("out", "BlueDogScienceUpdates::StationRecord")},
        "CommandService": {
            "task": ("out", "SignedTask"),
            "receipt": ("in", "Disposition"),
        },
        "RadioEndpoint": {
            "tx": ("out", "DatalinkFrame"),
            "rx": ("in", "DatalinkFrame"),
        },
        "WindClient": {"request": ("out", "HeadRequest"), "reply": ("in", "HeadReply")},
        "DeviceHal": {
            "inputs": ("in", "DeviceInputs"),
            "outputs": ("out", "DeviceOutputs"),
        },
        "Experiment": {
            "conditions": ("out", "Disturbance"),
            "truth": ("in", "TruthFrame"),
        },
        "OperatorClient": {
            "request": ("out", "Intent"),
            "report": ("in", "BlueDogScienceUpdates::StationRecord"),
            "result": ("in", "Disposition"),
        },
    }.items():
        assert {
            p.name: (
                p.property("direction").values[0],
                p.type_facts.resolved_id.removeprefix(BOUNDARY),
            )
            for p in model.get(BOUNDARY + port).children()
            if p.kind == "itemUsage"
        } == expected
    assert model.eval(BOUNDARY + "ControllerStatus::schema") == "blue.status.v1"
    ended = model.get(BOUNDARY + "ControllerStatus::trial_ended")
    assert ended.type_facts.resolved_id == "ScalarValues::Boolean"
    assert (ended.multiplicity.lower, ended.multiplicity.upper) == ("0", "1")


def test_expiry_is_exclusive_even_for_queued_orders(model):
    """Bracket both ends of validity and the maximum accepted lifetime in UTC seconds."""
    maximum = model.eval("BlueDogScienceUpdates::stationTrial.commandAgeS")
    assert maximum == 30

    def current(now, lifetime=maximum, clock=True):
        return scalar_calculation(
            model, BOUNDARY + "TaskCurrent", arguments=[100, 100 + lifetime, now, clock]
        )

    assert current(100) and current(129)
    assert current(124, 25) and not current(125, 25)
    assert not current(99) and not current(130) and not current(131)
    assert not current(100, maximum + 1) and not current(100, clock=False)


def test_stops_retain_authentication_and_protected_return_retains_safety(model):
    """Remove each condition separately, then present a stop under combined faults."""
    common = dict(
        signedForRecipient=True,
        currentBootAndConfiguration=True,
        soleOwner=True,
        clockAndLifetimeValid=True,
        sequenceUnused=True,
    )
    motion = dict(
        bindingMatches=True,
        sortieReportedOpen=True,
        healthyAndCurrent=True,
        reviewedManeuver=True,
        inhibitClear=True,
    )
    defaults = dict(
        **common, holdOrAbort=False, **motion, lowEnergy=False, protectedReturn=False
    )
    calc = BOUNDARY + "AcceptDelivery"
    assert [p.name for p in model.get(calc).children() if p.name in defaults] == list(
        defaults
    )

    def accepted(**changes):
        return scalar_calculation(
            model, calc, arguments=list((defaults | changes).values())
        )

    assert accepted()
    assert not accepted(lowEnergy=True)
    assert accepted(lowEnergy=True, protectedReturn=True)
    for check in common | motion:
        failed = {check: False}
        assert not accepted(**failed)
        assert not accepted(lowEnergy=True, protectedReturn=True, **failed)
        assert accepted(holdOrAbort=True, **failed) is (check in motion)
    assert accepted(holdOrAbort=True, lowEnergy=True, **dict.fromkeys(motion, False))


def test_interruption_traces_across_the_same_signed_control_path(model):
    """Check the delivered branch and the three existing V-SC-030 procedures."""
    scenario = BOUNDARY + "PassageInterruption"
    peers = [
        (step[0], source[0].id, target[0].id)
        for step, source, target in (
            row.cells for row in model.run_document_query(BOUNDARY + "PriorityExchange")
        )
    ]
    desk, station, controller = (
        scenario + "::" + name for name in ("operatorDesk", "station", "controller")
    )
    assert peers == [
        ("selectStop", desk, station),
        ("confirmTarget", desk, station),
        ("supersedePending", station, station),
        ("deliverFirst", station, controller),
        ("checkAndCancel", controller, controller),
        ("reportApplication", controller, station),
        ("showReceipt", station, desk),
    ]
    links = {
        (client[0].id, supplier[0].id)
        for client, supplier in (
            row.cells for row in model.run_document_query(BOUNDARY + "Trace")
        )
    }
    assert (scenario, "BlueDogScienceRequirements::reachAdmission") in links
    for procedure in ("reviewDispatch", "rejectReplay", "explainDecision"):
        assert (BOUNDARY + procedure, scenario) in links
    for step, endpoint in (
        ("confirmTarget", "dispatchAuthority"),
        ("deliverFirst", "Delivery::offerTask"),
        ("checkAndCancel", "cancelPassage"),
        ("reportApplication", "Delivery::acknowledge"),
        ("showReceipt", "operatorFeedback"),
    ):
        assert (scenario + "::" + step, BOUNDARY + endpoint) in links
    assert (BOUNDARY + "cancelPassage", BOUNDARY + "retainInhibit") in links


def test_live_stop_needs_consistent_identity_even_with_tied_status(model):
    """Only an authenticated common stop identity can survive navigation ambiguity."""
    bindings = dict(
        sessionAuthorized=True,
        vesselAssigned=True,
        live=True,
        intentCurrent=True,
        latestCount=2,
        everyIdentityValid=True,
        sameVesselConfigBoot=True,
        nextSequenceBound=True,
        abortPending=False,
        abortRequested=False,
    )
    calc = BOUNDARY + "MayIssueStop"
    assert [p.name for p in model.get(calc).children() if p.name in bindings] == list(
        bindings
    )

    def eligible(**changes):
        return scalar_calculation(
            model, calc, arguments=list((bindings | changes).values())
        )

    assert eligible(latestCount=1)
    for abort in (False, True):
        assert eligible(abortRequested=abort)
        assert not eligible(abortRequested=abort, latestCount=0)
        for name, current in bindings.items():
            if current is True:
                assert not eligible(abortRequested=abort, **{name: False})
    assert not eligible(abortPending=True)
    assert eligible(abortPending=True, abortRequested=True)


def test_order_cancellation_and_restart_are_independent(model):
    """Only pending work on the interrupted recipient can be superseded by issuance."""

    def superseded(
        *, issued=True, same=True, pending=True, motion=True, hold=False, abort=False
    ):
        return scalar_calculation(
            model,
            BOUNDARY + "SupersedePending",
            arguments=[issued, same, pending, motion, hold, abort],
        )

    assert superseded() and superseded(abort=True)
    assert not superseded(issued=False)
    assert not superseded(same=False)
    assert not superseded(pending=False)
    assert not superseded(motion=False)
    assert not superseded(motion=False, hold=True)
    assert superseded(motion=False, hold=True, abort=True)

    def blocked(*, pending=False, abort=False, inhibited=False, reviewed=False):
        return scalar_calculation(
            model,
            BOUNDARY + "MovementBlocked",
            arguments=[pending, abort, inhibited, reviewed],
        )

    assert blocked()  # A disposed Hold never resumes the interrupted order.
    assert not blocked(reviewed=True)
    assert blocked(reviewed=True, pending=True)
    assert blocked(reviewed=True, abort=True)
    assert blocked(reviewed=True, inhibited=True)
