"""The digital N1 replay requires the model, never private analog fixtures."""

import json
import runpy

import pytest

from projects.vessel.sensors.ais.analysis import prepare, simulate

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def configuration(tmp_path_factory):
    """Exercise the pinned exporter without touching any local RF study."""
    folder = tmp_path_factory.mktemp("digital-n1")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(prepare, "OUT", folder)
        prepare.main()
    return (folder / "configuration.json").read_text()


@pytest.fixture
def export(configuration, monkeypatch, tmp_path):
    """Keep all negative tests in an empty RF folder with no schematic."""
    monkeypatch.setattr(simulate, "OUT", tmp_path)
    monkeypatch.setattr(simulate, "BOARD", tmp_path / "absent.kicad_sch")
    path = tmp_path / "configuration.json"
    path.write_text(configuration)
    return path


def test_digital_without_analog(export):
    """Execute the decoder module fresh even if already imported elsewhere."""
    assert {p.name for p in export.parent.iterdir()} == {"configuration.json"}
    module = runpy.run_module("projects.vessel.sensors.ais.analysis.single")
    assert module["CFG"] == json.loads(export.read_text())["values"]
    assert module["OFF"].tolist() == [-25000, 25000]
    assert (module["RATE"], module["FS"]) == (9600, 125000)
    with pytest.raises(FileNotFoundError):
        simulate.load()


@pytest.mark.parametrize("damage", ["subject", "revision", "omit", "extra", "changed"])
def test_digital_rejects_stale_or_partial_export(export, damage):
    """Reject wrong identity, omitted dependencies and stale fingerprints."""
    cfg = json.loads(export.read_text())
    sources = cfg["sources"]
    key = str((prepare.HERE / "screen.sysml").relative_to(prepare.ROOT))
    if damage in {"subject", "revision"}:
        cfg[damage] = "unknown"
    elif damage == "omit":
        del sources[key]
    elif damage == "extra":
        sources["unexpected.sysml"] = sources[key]
    else:
        sources[key] = "0" * 64
    export.write_text(json.dumps(cfg))
    for read in (simulate.model_inputs, simulate.load):
        with pytest.raises(ValueError, match="OpenSysML"):
            read()


def test_analog_still_requires_its_own_sources(export, monkeypatch):
    """Challenge each guard in order, without copying the private splitter.

    The test doubles stand in only for earlier guards to reach later negative
    cases. No synthetic analog combination is accepted as a valid front end.
    """
    simulate.BOARD.write_bytes(b"edited")
    with pytest.raises(ValueError, match="schematic"):
        simulate.load()
    archive = export.parent / "splitter.zip"
    assumed = {
        simulate.BOARD: "ca50fcde49f6ee4dcb6a0b6879b396452b42ee1296d6f10d8ada94a32d56755e"
    }
    monkeypatch.setattr(
        simulate, "digest", lambda p: assumed[p] if p in assumed else prepare.digest(p)
    )
    with pytest.raises(FileNotFoundError):
        simulate.load()
    archive.write_bytes(b"edited")
    with pytest.raises(ValueError, match="splitter"):
        simulate.load()
    assumed[archive] = simulate.ARCHIVE
    with pytest.raises(FileNotFoundError):
        simulate.load()
    (export.parent / "current.xml").write_text("<export><nets/></export>")
    with pytest.raises(ValueError, match="J1"):
        simulate.load()
