"""Check CSV shape, provenance and malformed-record boundaries with native inputs.

SysML owns the synthetic cohort and engineering expectations. Python checks only
record transport and error propagation across the external ingestion boundary.
"""

from copy import deepcopy
import csv
import hashlib
import json

import pytest

from tools.boat_analysis.mission.measurement_native_tool import write_records
from tools.boat_analysis.mission.measurements import ingest
from tools.boat_analysis.mission.native_tool import scenario_values
from tools.boat_analysis.model.install import REVISION

pytestmark = pytest.mark.integration
FIXTURE = "BlueDogRegressionMeasurementFixtures::nominal"


@pytest.fixture(scope="module")
def measurement_records(native_model):
    """Read immutable synthetic records through native configured execution."""
    return scenario_values(native_model, FIXTURE)


@pytest.mark.parametrize(
    "field", ["voltageV", "currentA", "targetPresent", "detected", "decisionSeconds"]
)
def test_record_columns_cannot_truncate(measurement_records, tmp_path, field):
    """A missing field cannot silently drop a power or observation row."""
    values = deepcopy(measurement_records)
    values[field].pop()
    with pytest.raises(ValueError):
        write_records(values, tmp_path)
    assert not list(tmp_path.iterdir())


def test_missing_decisions_round_trip_as_empty_cells(measurement_records, tmp_path):
    """CSV transport preserves the native absence and detection ordering."""
    _, observations, metadata = write_records(measurement_records, tmp_path)
    with observations.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert [bool(row["decision_seconds"]) for row in rows] == measurement_records[
        "detected"
    ]
    assert [
        float(row["decision_seconds"]) for row in rows if row["decision_seconds"]
    ] == measurement_records["decisionSeconds"]
    assert json.loads(metadata.read_text()) == {
        key.removeprefix("meta_"): value
        for key, value in measurement_records.items()
        if key.startswith("meta_")
    }


def test_ingestion_hashes_exact_record_bytes(
    native_model, measurement_records, tmp_path
):
    """Recorded provenance names all three exact input artifacts."""
    paths = write_records(measurement_records, tmp_path)
    result = ingest(*paths, model=native_model)
    assert result["modelHash"] == native_model.hash
    assert result["runtimeRevision"] == REVISION
    assert result["sourceFiles"] == {
        str(path.resolve()): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }
    assert json.loads(json.dumps(result, allow_nan=False)) == result


@pytest.mark.parametrize(
    "field", ["powerSeconds", "voltageV", "currentA", "frameSeconds", "decisionSeconds"]
)
def test_nonfinite_csv_samples_fail(native_model, measurement_records, tmp_path, field):
    """Nonfinite wire values must fail before native accounting receives them."""
    values = deepcopy(measurement_records)
    values[field][0] = float("nan")
    with pytest.raises(ValueError):
        ingest(*write_records(values, tmp_path), model=native_model)


def test_missing_detection_time_fails(native_model, measurement_records, tmp_path):
    """A blank decision cell on a detected row cannot become a zero latency."""
    paths = write_records(measurement_records, tmp_path)
    with paths[1].open(newline="") as stream:
        rows = list(csv.reader(stream))
    rows[1][1] = ""
    with paths[1].open("w", newline="") as stream:
        csv.writer(stream).writerows(rows)
    with pytest.raises(ValueError):
        ingest(*paths, model=native_model)
