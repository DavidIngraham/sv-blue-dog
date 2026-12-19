"""Backend gauge adapter. Only an explicitly reviewed gauge-to-chart transfer may be used.

Run with a reviewed JSON mapping and archive stdout at the server. Send only
the level object over the existing telemetry link. Never restamp cached data.
"""

from datetime import datetime, timezone
import json
import math
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def timestamp(value):
    """Require a timezone for agency timestamps, return whole UTC seconds."""
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("missing timezone")
    return int(dt.timestamp())


def normalize(mapping, payload, now):
    """Select the latest matching observation, rejecting suspect data and stale transfers.

    Offset is the local water surface above the chart zero in metres at gauge
    zero. Error must bound both gauge error and spatial transfer uncertainty.
    A reference ID identifies one reviewed station, epoch and transformation.
    """
    m = mapping
    if not all(
        m.get(k)
        for k in (
            "reach",
            "reference",
            "source_datum",
            "chart_datum",
            "station",
            "series",
            "revision",
            "ttl_s",
        )
    ):
        raise ValueError("incomplete transfer")
    if (
        not m["valid_from"] <= now < m["valid_to"]
        or m["error_m"] < 0
        or not math.isfinite(m["error_m"])
    ):
        raise ValueError("invalid transfer")
    rows = []
    if m["agency"] == "USGS":
        for f in payload["features"]:
            p = f["properties"]
            if (
                p["monitoring_location_id"],
                p["parameter_code"],
                p["time_series_id"],
            ) != (m["station"], "00065", m["series"]):
                continue
            rows.append(
                (
                    timestamp(p["time"]),
                    p["value"],
                    p["unit_of_measure"],
                    p["approval_status"] in m["allowed_status"]
                    and not p.get("qualifier"),
                )
            )
    elif m["agency"] == "USACE":
        if (
            payload["office-id"] != m["office"]
            or payload["name"] != m["series"]
            or m["series"].split(".")[0] != m["station"]
            or m["series"].split(".")[1] not in ("Elev", "Stage")
        ):
            raise ValueError("wrong series")
        rows = [
            (int(t) // 1000, v, payload["units"], q in m["allowed_quality"])
            for t, v, q in payload["values"]
        ]
    else:
        raise ValueError("unsupported agency")
    if not rows:
        raise ValueError("no matching observation")
    t, v, unit, ok = max(rows, key=lambda row: row[0])
    expires = min(t + m["ttl_s"], m["valid_to"])
    if (
        not ok
        or v is None
        or unit not in ("ft", "m")
        or not m["valid_from"] <= t <= now < expires
        or sum(r[0] == t for r in rows) != 1
    ):
        raise ValueError("invalid quality, time, unit or duplicate")
    stage = float(v) * (0.3048 if unit == "ft" else 1) + m["offset_m"]
    if not m["min_stage_m"] <= stage <= m["max_stage_m"]:
        raise ValueError("stage outside reviewed range")
    return dict(
        agency=m["agency"],
        station=m["station"],
        series=m["series"],
        revision=m["revision"],
        source_value=v,
        unit=unit,
        level=dict(
            reach=m["reach"],
            reference=m["reference"],
            observed=t,
            expires=expires,
            stage=stage,
            error=m["error_m"],
        ),
    )


def fetch(mapping, now):
    """Read an agency time window. Network or validation errors produce no update."""
    m = mapping
    begin, end = [
        datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for t in (now - m["ttl_s"], now)
    ]
    if m["agency"] == "USGS":
        base = "https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items"
        params = dict(
            monitoring_location_id=m["station"],
            time_series_id=m["series"],
            parameter_code="00065",
            datetime=begin + "/" + end,
            limit=10000,
            f="json",
        )
        accept = "application/geo+json"
    elif m["agency"] == "USACE":
        base = "https://cwms-data.usace.army.mil/cwms-data/timeseries"
        params = dict(name=m["series"], office=m["office"], begin=begin, end=end)
        accept = "application/json;version=2"
    else:
        raise ValueError("unsupported agency")
    request = Request(base + "?" + urlencode(params), headers={"Accept": accept})
    with urlopen(request, timeout=15) as response:
        payload = json.load(response)
    if any(link["rel"] == "next" for link in payload.get("links", [])) or payload.get(
        "next-page"
    ):
        raise ValueError("incomplete observation window")
    return normalize(mapping, payload, now)


if __name__ == "__main__":
    import sys, time
    from pathlib import Path

    print(
        json.dumps(
            fetch(json.loads(Path(sys.argv[1]).read_text()), int(time.time())),
            allow_nan=False,
        )
    )
