import pytest
from tools.publishing.risk_cube import (
    coordinate,
    render,
    render_all,
    read_rows,
    LIKELIHOOD,
    CONSEQUENCE,
)


def test_ordinal_classes_do_not_accept_numeric_probabilities():
    assert coordinate("", LIKELIHOOD) is None
    assert coordinate("Remote", LIKELIHOOD) == 0
    assert coordinate("Demonstrated", LIKELIHOOD) == 4
    assert coordinate("Critical", CONSEQUENCE) == 4
    for value in ("0", "0.8", "NaN", "Very likely"):
        with pytest.raises(ValueError):
            coordinate(value, LIKELIHOOD)


def test_risk_export_preserves_native_columns(native_documents):
    """Check the Markdown export adapter against the complete native query rows."""
    table = native_documents.run_document_query("BlueDogRiskPlot::Rows")
    fields = (
        "identifier",
        "kind",
        "area",
        "likelihood",
        "consequence",
        *table.columns[5:],
    )
    assert table.rows
    expected = []
    for row in table:
        assert all(len(cell) == 1 for cell in row.cells)
        expected.append(
            dict(
                zip(
                    fields,
                    (
                        getattr(cell[0], "id", cell[0]).rsplit("::", 1)[-1]
                        if hasattr(cell[0], "id")
                        else cell[0]
                        for cell in row.cells
                    ),
                    strict=True,
                )
            )
        )
    actual = [
        {key: value.replace("\\_", "_") for key, value in row.items()}
        for row in read_rows()
    ]
    assert actual == expected


def test_render_places_assessed_and_retains_unknown(tmp_path):
    rows = [
        dict(
            kind="technical",
            identifier="TEST-A",
            area="Test",
            likelihood="Likely",
            consequence="Critical",
        ),
        dict(
            kind="technical",
            identifier="TEST-B",
            area="Unknown",
            likelihood="",
            consequence="Major",
        ),
    ]
    text = render(tmp_path, rows).read_text(encoding="utf-8")
    assert "TEST-A" in text and "TEST-B" in text
    assert "1 assessed" in text and "Unassessed: TEST-B" in text
    assert "Not probabilities of accidents." in text
    assert "0–.2" not in text


def test_risk_kinds_have_separate_cubes(tmp_path):
    rows = [
        dict(
            kind="technical",
            identifier="TECH",
            area="Design",
            likelihood="Likely",
            consequence="Critical",
        ),
        dict(
            kind="schedule",
            identifier="SCHED",
            area="Lead time",
            likelihood="Possible",
            consequence="Minor",
        ),
    ]
    paths = render_all(tmp_path, rows)
    assert set(paths) == {"technical", "schedule"}
    assert (
        "TECH" in paths["technical"].read_text()
        and "SCHED" not in paths["technical"].read_text()
    )
    assert (
        "SCHED" in paths["schedule"].read_text()
        and "TECH" not in paths["schedule"].read_text()
    )
    assert "SCHED" not in (tmp_path / "cube.svg").read_text()
