"""Ensure the sailing CLI and paired study bind the same native navigation profiles."""

import argparse
from collections import Counter
import json

import pytest

from projects.sailing.analysis import mems_navigation as study
from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.model.runtime import analysis_values, load_model

pytestmark = pytest.mark.integration


def args(*flags):
    """Parse the same arguments as the sail subcommand."""
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    return parser.parse_args([str(v) for v in flags])


def test_new_sail_and_strict_repeat(tmp_path):
    """Exercise CLI dispatch, live coefficients, exact replay and stale data rejection."""
    assert not [
        str(d) for d in load_model().diagnostics if "mems-navigation.sysml" in str(d)
    ]
    fresh = tmp_path / "new"
    nav.run(args("rough", "--seed", 324841, "--swell", "--output", fresh))
    (row,) = json.loads((fresh / "results.json").read_text())
    assert row["job"]["navigation"] == "mems"
    assert row["job"]["sensor"] == analysis_values(nav.MEMS)
    profile = analysis_values(nav.FILTER)
    compiled = row["trace"]["filter_profile"]
    assert profile.keys() == compiled.keys()
    for key, value in profile.items():
        assert compiled[key] == pytest.approx(value)
    assert row["metrics"]["navigation"]["comparisons"] > 0
    source = fresh / "batch.json"
    nav.run(args("--repeat", source, "--output", tmp_path / "repeat"))
    with pytest.raises(ValueError, match="Repeats preserve"):
        nav.jobs(
            args("--repeat", source, "--navigation", "legacy"), loop.configuration()
        )
    row["metrics"]["navigation"]["unavailable"] += 1
    (fresh / "results.json").write_text(json.dumps([row]))
    with pytest.raises(ValueError, match="differs from recorded"):
        nav.run(args("--repeat", source, "--output", tmp_path / "corrupt"))
    with pytest.raises(ValueError, match="MEMS profile differs"):
        nav.validate_navigation(
            [row["job"] | dict(sensor=row["job"]["sensor"] | dict(magNoise=0))]
        )


def test_legacy_jobs_and_gap_options(tmp_path):
    """Absence of the navigation key preserves a V1 job byte-for-byte in memory."""
    c = loop.configuration()
    (saved,) = loop.jobs(args("straight"), c)
    assert "navigation" not in saved
    batch = tmp_path / "batch.json"
    batch.write_text(json.dumps(dict(schema=1, config=c, jobs=[saved], workers=1)))
    assert nav.jobs(args("--repeat", batch), c) == [saved]
    assert nav.jobs(args("straight", "--navigation", "legacy"), c) == [
        saved | dict(navigation="legacy")
    ]
    assert nav.jobs(args("--legacy-waves"), c)[0]["navigation"] == "legacy"
    for options in (
        ["--imu-gap-ms", 0, 0],
        ["--imu-gap-ms", -1, 500],
        ["--navigation", "legacy", "--imu-gap-ms", 300, 500],
        ["--repeat", batch, "--imu-gap-ms", 300, 500],
    ):
        with pytest.raises(ValueError):
            nav.jobs(args(*options), c)
    (job,) = nav.jobs(args("straight", "--imu-gap-ms", 8000, 200), c)
    nav.validate_navigation([job])
    (row,) = loop.execute(loop.build(), dict(schema=1, config=c, workers=1, jobs=[job]))
    packets = [p for p in row["trace"]["received"] if p["channel"] == 1]
    assert any(p["capture"] == 7950 for p in packets)
    assert all(not 8000 <= p["capture"] < 8200 for p in packets)
    assert any(p["capture"] == 8200 for p in packets)


def test_matched_schedule():
    """Job pairing must isolate the navigation stack across all trial-105 fixtures."""
    binding, batch, pairs = study.schedule(2, dict.fromkeys(study.DRAWS, 1))
    assert binding["candidate"]["trial"] == 105
    assert Counter(p["block"] for p in pairs) == {
        "ordinary": 24,
        "traffic": 20,
        "fault": 16,
    }
    assert len(batch["jobs"]) == 2 * len(pairs)
    for pair in pairs:
        reference, candidate = (
            batch["jobs"][pair[k]] for k in ("reference", "candidate")
        )
        assert reference["navigation"] == "legacy" and "sensor" not in reference
        assert candidate["navigation"] == "mems"
        assert (
            reference | {"navigation": "mems", "sensor": candidate["sensor"]}
            == candidate
        )
        assert candidate["policy"] == binding["candidate"]["policy"]
        assert (
            candidate["section"]["installation"]["rate"] == binding["candidate"]["rate"]
        )


def test_pool_samples_and_missing_evidence():
    """Check unequal durations, invalid counts and the all-unavailable case."""

    def row(n, rms):
        score = dict(
            grants=n + 1,
            comparisons=n,
            unavailable=1,
            unmatched=0,
            duplicates=0,
            rmse_m=rms,
        )
        return dict(metrics=dict(heave=score), host=dict(ticks=n + 1))

    def pooled(*rows):
        return study.pool(rows, "heave", ("rmse_m",))

    assert pooled(row(0, None))["rmse_m"] is None
    result = pooled(row(0, None), row(1, 2), row(3, 0))
    assert result["rmse_m"] == 1 and result["grants"] == 7
    for broken in (row(0, 0), row(1, None), row(-1, None), row(1, float("nan"))):
        with pytest.raises(ValueError):
            pooled(broken)
