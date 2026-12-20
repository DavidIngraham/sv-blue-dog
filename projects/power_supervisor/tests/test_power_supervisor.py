"""Exercise the proposed PS1 bank controller contracts through native OpenSysML."""

import pytest

from tools.boat_analysis.model.runtime import scalar_calculation

NS = "BlueDogPowerSupervisor::"


def test_vc1_inhibited_profile_matches_bench(native_model):
    """The no-output integration must use the actual PS1 bench profile."""
    from tools.peripherals.ps1 import PROFILE, render

    assert PROFILE.read_text(encoding="utf-8") == render(native_model)


def test_bench_profile_and_bank_assignment(native_model):
    """Check separate installed bank bindings and the actual bench profile."""
    for path, count in [
        ("BlueDogControlDeployment::nr01.primaryPS1", 32),
        ("BlueDogArchitecturePhysical::ic01.primaryPS1", 32),
        ("BlueDogArchitecturePhysical::ic01.recoveryPS1", 4),
    ]:
        assert native_model.eval(path + ".source.parallelCount") == count

    def setting(key):
        return native_model.eval(NS + "bench." + key)

    assert not setting("physicallyQualified")
    assert float(setting("busTripV")) == pytest.approx(11.2185)
    assert setting("cellTripV") < setting("cellReleaseV")
    assert setting("busTripV") < setting("busReleaseV")
    assert setting("pollMs") < setting("maximumAgeMs") < setting("watchdogMinimumMs")
    assert setting("standbyInputW") < native_model.eval(
        "BlueDogConfigurationRecoveryInstallation::support.standbyBusW"
    )


def test_replayed_or_stale_power_request(native_model):
    """At expiry, even an otherwise correct message must fail."""
    limit = native_model.eval(NS + "bench.maximumAgeMs")

    def accepts(flags, age):
        return scalar_calculation(
            native_model, NS + "AcceptRequest", arguments=flags + [age, limit]
        )

    good = [True] * 5
    assert accepts(good, 0)
    assert accepts(good, limit - 1)
    for age in (-1, limit, limit + 1):
        assert not accepts(good, age)
    for n in range(5):
        bits = good.copy()
        bits[n] = False
        assert not accepts(bits, 0)
    assert not accepts([False] * 5, limit)


@pytest.mark.parametrize(
    "gate,good",
    [
        ("GrantSharedFeed", [True] * 6),
        ("DriveEligible", [True] * 9 + [False]),
    ],
)
def test_each_interlock_is_required(native_model, gate, good):
    """Challenge the selector and motion guards one input at a time, then together."""

    def allows(bits):
        return scalar_calculation(native_model, NS + gate, arguments=bits)

    assert allows(good)
    for n in range(len(good)):
        bits = good.copy()
        bits[n] = not bits[n]
        assert not allows(bits)
    assert not allows([not b for b in good])


def test_ps1_loaded_requalification(native_model):
    """Exercise a trip, rebound, reset, dwell and exhausted attempts for the PS1 bank."""

    def param(k):
        return native_model.eval(NS + "bench." + k)

    low = param("busTripV")
    high = param("busReleaseV")
    cell = param("cellReleaseV")
    dwell = param("continuousLoadedS")
    limit = param("attemptLimit")

    def sample(last, bus, age, load=True, reset=False, failed=0):
        return scalar_calculation(
            native_model,
            "BlueDogConfigurationInstalledStorage::SupplyQualified",
            arguments=[
                last,
                True,
                True,
                reset,
                False,
                float(cell),
                float(bus),
                float(param("cellTripV")),
                float(cell),
                float(low),
                float(high),
                float(age),
                float(dwell),
                load,
                failed,
                limit,
            ],
        )

    state = sample(True, low, 0)
    assert not state
    assert not sample(state, high, dwell, load=False)
    assert not sample(state, high, dwell, reset=True)
    assert not sample(state, high, dwell - 1)
    state = sample(state, high, dwell)
    assert state
    assert sample(state, 12.0, 0)
    assert not sample(False, high, dwell, failed=limit)
