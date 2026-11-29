"""Weather evidence integrity, missing data and non-concealment of failed routes."""

from datetime import datetime, timedelta
import hashlib
import json

import pytest

from tools.boat_analysis.environment.climatology import (
    DIRECTORY,
    aggregate,
    classify,
    observations,
    policy,
)


@pytest.fixture(scope="module")
def weather_policy():
    return policy()


def test_archive_unit_conversion_and_native_classification_parity(
    tmp_path, weather_policy
):
    """ISD ingestion and the batch adapter preserve model-owned observations."""
    import gzip
    from tools.boat_analysis.model.runtime import analysis_values

    fixture = analysis_values("BlueDogRegressionWeatherObservations::Inputs")
    start = datetime(2024, 6, 1)
    lines, expected = [], {}
    for i, (direction, speed) in enumerate(
        zip(
            fixture["directionDegrees"],
            fixture["speedTenthsMps"],
            strict=True,
        )
    ):
        date = start + timedelta(hours=i)
        fields = [date.year, date.month, date.day, date.hour, *([-9999] * 8)]
        fields[7:9] = [int(direction), int(speed)]
        lines.append(" ".join(map(str, fields)))
        expected[date] = classify(direction, speed, weather_policy)
    path = tmp_path / "observations.gz"
    path.write_bytes(gzip.compress("\n".join(lines).encode("ascii")))
    assert observations(path, weather_policy) == expected


def test_window_selection_does_not_peek_and_gaps_are_not_success(weather_policy):
    p = dict(weather_policy, firstYear=2024, lastYear=2024)
    start = datetime(2024, 6, 1)
    records = {start + timedelta(hours=i): "west" for i in range(100)}
    records[start + timedelta(hours=60)] = "east"
    rows = aggregate(records, p)
    row = next(r for r in rows if r["season"] == "warm")
    assert row["incompleteWindows"] > 0
    assert (
        sum(row[k + "Hours"] for k in ("west", "east", "light", "other", "unknown"))
        == row["expectedHours"]
    )


def test_frozen_archive_matches_native_projection(weather_policy, native_model):
    from tools.boat_analysis.environment.climatology import STATIONS

    manifest = json.loads((DIRECTORY / "manifest.json").read_text())
    assert manifest["sources"]
    for item in manifest["sources"]:
        assert (
            hashlib.sha256((DIRECTORY / item["file"]).read_bytes()).hexdigest()
            == item["sha256"]
        )
    for name, station in STATIONS.items():
        records = {}
        for year in range(weather_policy["firstYear"], weather_policy["lastYear"] + 1):
            records.update(
                observations(DIRECTORY / f"{station}-{year}.gz", weather_policy)
            )
        for row in aggregate(records, weather_policy):
            instance = native_model.instantiate(
                f"BlueDogEvidenceWindObservations::{name}_{row['season']}"
            )
            for key, value in row.items():
                assert getattr(instance, key) == value
