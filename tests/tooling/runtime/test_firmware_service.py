"""Check native OTA and power service contracts without claiming hardware qualification."""

import pytest

from tools.boat_analysis.model.runtime import scalar_calculation

NS = "BlueDogFirmwareService::"
UPDATES = "BlueDogScienceUpdates::"
PACK = "BlueDogConfigurationInstalledStorage::"


def test_only_documented_unsupported_vendor_images_are_exempt(native_model):
    """A missing integration route cannot turn a supported device into an exemption."""
    from itertools import product

    for case in product((False, True), repeat=3):
        assert scalar_calculation(
            native_model, UPDATES + "VendorException", arguments=list(case)
        ) == (case == (True, True, False))


@pytest.mark.parametrize(
    "gate,width", [("ExchangePermitted", 6), ("OperationPermitted", 5)]
)
def test_service_interlocks(native_model, gate, width):
    """Neither operating nor exchanging a pack may bypass an individual guard."""
    for missing in range(width + 1):
        inputs = [i != missing for i in range(width)]
        assert scalar_calculation(native_model, PACK + gate, arguments=inputs) == (
            missing == width
        )


def test_independent_bank_restarts(native_model):
    """Exercise synthetic boundary inputs in V and s, never proposed pack settings."""

    def step(
        previous,
        *,
        valid=True,
        healthy=True,
        reset=False,
        failure=False,
        cell=3.4,
        rail=12.0,
        cell_release=3.4,
        rail_release=12.0,
        elapsed=5.0,
        dwell=5.0,
        loaded=True,
        failed=0,
        limit=2,
    ):
        return scalar_calculation(
            native_model,
            PACK + "SupplyQualified",
            arguments=[
                previous,
                valid,
                healthy,
                reset,
                failure,
                cell,
                rail,
                3.1,
                cell_release,
                11.0,
                rail_release,
                elapsed,
                dwell,
                loaded,
                failed,
                limit,
            ],
        )

    main = step(False)
    reserve = step(False)
    assert main and reserve
    assert step(main, cell=3.2, rail=11.5, elapsed=0.0)
    assert not step(main, cell=3.1)
    main = step(main, rail=11.0)
    assert not main and step(reserve)
    for change in (
        dict(loaded=False),
        dict(elapsed=4.99),
        dict(rail=11.99),
        dict(cell=3.39),
    ):
        assert not step(main, **change)
    assert step(main, failed=1)
    for fault in (
        dict(valid=False),
        dict(healthy=False),
        dict(reset=True),
        dict(failure=True),
        dict(failed=2),
        dict(failed=-1),
        dict(dwell=0.0),
        dict(cell_release=3.1),
        dict(rail_release=10.0),
        dict(reset=True, valid=False, failed=2),
    ):
        assert not step(True, **fault)
        assert not step(False, **fault)
    assert not step(False, failed=2, rail=14.0)
    assert step(False, failed=0)


@pytest.mark.parametrize(
    "gate, width", [("PermitActivation", 11), ("ConfirmRunning", 6)]
)
def test_each_guard_is_required(native_model, gate, width):
    """Remove each positive observation, then exercise concurrent faults and a fresh retry."""

    def decide(evidence):
        return scalar_calculation(native_model, UPDATES + gate, arguments=evidence)

    good = [True] * width
    assert decide(good)
    for i in range(width):
        values = good.copy()
        values[i] = False
        assert not decide(values), (gate, i)
    assert not decide([False] * width)
    assert decide(good)


@pytest.mark.parametrize(
    "reconciled,total,verified,exempt,unknown,expected",
    [
        (True, 0, 0, 0, 0, False),
        (True, 2, 1, 1, 0, True),
        (True, 2, 2, 1, 0, False),
        (True, 2, 1, 1, 1, False),
        (True, 2, 3, -1, 0, False),
        (True, 2, 0, 2, 0, False),
        (True, 2, 1, 0, 0, False),
        (True, 2, 3, 0, 0, False),
        (True, 2, 2, 0, 1, False),
        (False, 2, 2, 0, 0, False),
        (True, 2, 2, 0, 0, True),
    ],
)
def test_inventory_requires_exact_reconciliation(
    native_model, reconciled, total, verified, exempt, unknown, expected
):
    """Neither an empty register nor matching counts alone can close coverage."""
    assert (
        scalar_calculation(
            native_model,
            UPDATES + "AllImagesCovered",
            arguments=[reconciled, total, verified, exempt, unknown],
        )
        == expected
    )


def test_each_group_has_an_update_interface(native_model):
    """Require a declared route and matching session for every modeled equipment group."""
    scopes = {
        "InstalledServices": ("nr01", {"shore", "primary", "board"}),
        "RecoveryServices": ("ic01", {"standby", "selector"}),
        "Options": ("fittedOptions", set()),
    }
    inventory = set()
    for scope, (instance, roles) in scopes.items():
        owner = native_model[NS + scope]
        groups = {p.name for p in owner.parts(inherited=False)} - roles
        assert groups
        for name in groups:
            target = NS + instance + "." + name
            assert native_model.eval(target + ".equipment")
            assert native_model.eval(target + ".route")
            assert native_model[owner.id + "::" + name + "Session"]
        inventory.update(groups)
    assert inventory >= {
        "primaryControl",
        "primaryVision",
        "primaryCameras",
        "primaryNavigation",
        "mastGateway",
        "cellular",
        "subscriber",
        "aisNode",
        "windHead",
        "wingDrive",
        "rudderDrive",
        "signaling",
        "powerAndSafety",
        "storage",
        "recoveryControl",
        "recoveryVision",
        "recoveryCameras",
        "recoveryNavigation",
        "recoveryDrives",
        "recoveryPower",
        "windPrototype",
        "windRevB",
        "tuningReceiver",
        "optionalEquipment",
    }
    assert "SARA-R510S-01B" in native_model.eval(
        "BlueDogConfigurationSharedInstallation::telemetry.identifier"
    )


def test_update_traceability(native_model):
    """Verify that the service obligation and each detailed condition retain their objectives."""
    items = {
        "overAirFirmwareUpdate",
        "firmwareInventory",
        "firmwareAdmission",
        "interruptedStaging",
        "activationAuthority",
        "autonomousFirmwareRecovery",
        "runningFirmwareEvidence",
        "coordinatedRelease",
    }
    rows = {
        r.element.id: r.cells
        for r in native_model.run_document_query("BlueDogAudit::Coverage")
    }
    for requirement, objective in (
        (
            "BlueDogRequirementsHandling::batteryServiceIsolation",
            "ServiceabilityVerification",
        ),
        (
            "BlueDogRequirementsOperation::brownoutRecovery",
            "LowEnergyRecoveryVerification",
        ),
    ):
        cells = rows[requirement]
        assert "BlueDogVerificationRequirements::" + objective in {
            v.id for v in cells[2]
        }
        assert cells[3]
    for name in items:
        cells = rows["BlueDogRequirementsOperation::" + name]
        assert "BlueDogVerificationRequirements::InstalledFirmwareVerification" in {
            v.id for v in cells[2]
        }
        assert cells[3]


@pytest.mark.parametrize(
    "view,order",
    [
        (
            "RoutineAndBatch",
            ["sendBatchChunk", "preemptForLiveStatus", "returnToLowPower"],
        ),
        (
            "InventoryAndStage",
            [
                "reconcileWithBuild",
                "authorizeRelease",
                "stageBlock",
                "reportDurableOffset",
            ],
        ),
        (
            "TrialAndCommit",
            [
                "grantActivation",
                "confirmMaintenancePermission",
                "activateOnce",
                "confirmHealth",
                "confirmRunningRelease",
            ],
        ),
        (
            "InterruptedAndRejected",
            [
                "signalLinkLoss",
                "sendCurrentFirst",
                "resumeSameManifest",
                "rejectWithoutActivation",
            ],
        ),
        (
            "FailedTrial",
            [
                "detectMissingConfirmation",
                "restoreKnownGoodLocally",
                "reportRollbackAfterReconnect",
            ],
        ),
        (
            "UpdateTransport",
            [
                "verifyLocalRecovery",
                "isolateAndActivateOneHop",
                "verifyRestoredRoute",
                "confirmTrial",
            ],
        ),
        (
            "RecoveryHandover",
            [
                "isolatePreviousOwner",
                "grantExclusiveOwnership",
                "reconcilePendingState",
                "activateIndependentTarget",
            ],
        ),
    ],
)
def test_native_sequence_order(native_model, view, order):
    """Check the actual rendered interactions, independently of page layout."""
    text = native_model.render_view(
        (NS if view == "RecoveryHandover" else UPDATES) + view + "View", form="mermaid"
    ).text
    assert "sequenceDiagram" in text
    indices = [text.index(": " + label) for label in order]
    assert indices == sorted(indices)
