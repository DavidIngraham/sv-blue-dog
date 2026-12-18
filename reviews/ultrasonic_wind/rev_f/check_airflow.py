"""Validate the pressure balance, sampled planes and comparison page."""

import json

import numpy as np
from playwright.sync_api import sync_playwright
from .air_field import CAD, OUT
from .airflow import point, GEM
from .bypass import split, screen


def main():
    """Require convergence and test the offline worksheet at both viewport sizes."""
    fields = json.loads((OUT / "fields.json").read_text())
    for mm in (-1, 121, float("nan")):
        try:
            split(6000, mm, 0.6762)
        except ValueError:
            continue
        raise AssertionError("invalid opening accepted")
    for rpm in (4000, 6000, 8000):
        rows = [split(rpm, mm, 0.6762) for mm in (0, 30, 60, 90, 120)]
        assert rows[0]["bypass_lps"] == 0
        assert all(
            a["mps"] > b["mps"] and a["total_lps"] < b["total_lps"]
            for a, b in zip(rows, rows[1:])
        )
    uniform = np.zeros((3, 3, 3))
    uniform[:, :, 0] = 1
    assert screen(uniform, 1, 0, 0) == {"peak_pct": 0, "max_angle_deg": 0}
    for n in (1, 4):
        for name, f in fields[f"5mm-{n}"].items():
            low = fields[f"10mm-{n}"][name]
            assert f["residual"] < 1e-8
            assert abs(low["peak_pct"] - f["peak_pct"]) < 0.002
            assert abs(low["max_angle_deg"] - f["max_angle_deg"]) < 0.01
            if name == "centred":
                a = np.array(f["grid"])
                assert np.max(abs(a[:, :, 0] - a[::-1, :, 0])) < 1e-7
                assert np.max(abs(a[:, :, 0] - a[:, ::-1, 0])) < 1e-7
                assert np.linalg.norm(a[1, 1, 1:]) < 1e-7
        for rpm in (4000, 10000, 18000):
            r = [
                point(GEM, rpm, n, key, 0.6762)
                for key in ("lossy", "middle", "favourable")
            ]
            assert r[0]["mps"] < r[1]["mps"] < r[2]["mps"]
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        p = browser.new_page(viewport={"width": 980, "height": 980})
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto((CAD / "Airflow.html").as_uri())
        assert "2.71" in p.inner_text("#one") and "6.54" in p.inner_text("#four")
        p.screenshot(path=OUT / "report.png", full_page=True)
        assert "0.35 m/s" in p.inner_text("#low") and "meets" in p.inner_text("#low")
        p.select_option("#slot", "120")
        assert "0.24 m/s" in p.inner_text("#low") and "below" in p.inner_text("#low")
        p.select_option("#shaft", "8000")
        p.select_option("#defect", "bow")
        p.select_option("#drift", "0.01")
        assert "1.46 m/s" in p.inner_text("#low")
        p.select_option("#mode", "power")
        assert "6.02" in p.inner_text("#four")
        for shape in (
            "1-centred",
            "4-centred",
            "1-uneven",
            "4-uneven",
            "1-leak",
            "1-bow",
        ):
            p.select_option("#shape", shape)
            for k in ("0", "0.25", "0.75"):
                p.select_option("#k", k)
                assert "NaN" not in p.inner_text("#uniform")
        for inp in p.locator("#grid input").all():
            inp.fill("3")
        assert "Inside" in p.inner_text("#check")
        p.locator("#grid input").first.fill("3.2")
        assert "Outside" in p.inner_text("#check")
        p.set_viewport_size({"width": 390, "height": 844})
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()
    print(
        "Field convergence, symmetry, pressure ordering and interactive page checks passed"
    )


if __name__ == "__main__":
    main()
