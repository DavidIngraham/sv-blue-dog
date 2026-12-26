"""Current PV2-960 dry controller assumptions and reserved U575ZI memory."""


def test_checked_external_media_inputs(native_model):
    """Match installed draft, planning watts, datum, trial horizon and reserve."""
    from tools.peripherals.route import PROFILE, render

    assert PROFILE.read_text(encoding="utf8") == render(native_model)
