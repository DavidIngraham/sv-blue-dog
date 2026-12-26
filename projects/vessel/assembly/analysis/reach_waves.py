"""Precompute ordinary two-band wind waves for the six SC-01 river trials.

Use the whole retained ENC, including water west of the visual crop. A straight
wind ray stops at the first unsupported point. Separately, incoming wave energy
may pass between successive water sections with a directional overlap loss.
This is a *channel transmission sensitivity*, not a traced ray or a navigation
route. It cannot resolve diffraction, reflection, breaking, local currents or
wind acceleration. No local wave measurements validate the incoming boundary.
"""

from datetime import datetime, timedelta, timezone
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad
import shapely as sh

from tools.boat_analysis import science
from tools.boat_analysis.evidence.records import digest
from tools.boat_analysis.model.runtime import ROOT, REVISION, model_snapshot
from . import gorge

# The empirical growth equations use USACE's nominal 9.81 m/s². For wave
# travel use the actual SC-01 gravity from the configured native model.
CEM_G = 9.81
CEM = "https://www.publications.usace.army.mil/Portals/76/Users/182/86/2486/EM_1110-2-1420.pdf#page=214"
SWAN = "https://swanmodel.sourceforge.io/online_doc/swantech/node11.html"
BINDING = "BlueDogGorgeWaves::regionalForcing"
SOURCE = ROOT / "models/configurations/gorge-waves.sysml"


def configuration(model):
    """Evaluate the SC-01 regional controls through the pinned native runtime."""

    def option(name):
        return model.eval(f"{BINDING}.{name}")

    def value(name):
        return float(option(name))

    breeze, blow = option("breezeHistory"), option("blowHistory")
    marginal, classic = option("breezeReference"), option("blowReference")
    light = value("lightWindMps")
    return dict(
        manifest=option("manifest"),
        candidate=option("configurationId"),
        hours=option("stationHours"),
        flow=value("eastCurrentMps"),
        gravity=value("gravity"),
        source=[value("sourceLongitudeDeg"), value("sourceLatitudeDeg")],
        # Each row selects a history and reference. Optional overrides are
        # present-hour east wind, local Hs and incoming Hs (metres).
        presets={
            "Gorge breeze": (breeze, marginal, None, None, None),
            "Gorge blow": (blow, classic, None, None, None),
            "Dry calm": (
                breeze,
                marginal,
                light,
                value("dryLocalM"),
                value("dryIncomingM"),
            ),
            "Light": (
                breeze,
                marginal,
                light,
                value("lightLocalM"),
                value("lightIncomingM"),
            ),
            "Gorge": (
                breeze,
                marginal,
                None,
                value("gorgeLocalM"),
                value("gorgeExposedM"),
            ),
            "Swell": (
                blow,
                classic,
                value("swellWindMps"),
                None,
                None,
            ),
        },
    )


def sources():
    """Additional compiler and policy inputs beyond the full ENC and Gorge sources."""
    return [
        Path(__file__).resolve(),
        SOURCE,
        science.MANIFEST,
        ROOT / "models/science/mission.sysml",
        ROOT / "models/science/hull.sysml",
    ]


def provenance(model, config, histories):
    """Identify the native snapshot, calculation, observations and external control."""
    model_sources = {Path(p): s for p, s in model_snapshot(model)}
    paths = sources() + list(gorge.sources()) + [ROOT / config["manifest"]]
    hashes = {}
    for path in paths:
        if path in model_sources:
            fingerprint = sha256(model_sources[path].encode()).hexdigest()
        elif path.suffix == ".gz":
            fingerprint = sha256(path.read_bytes()).hexdigest()
        else:
            fingerprint = digest(path)
        hashes[path.relative_to(ROOT).as_posix()] = fingerprint
    return dict(
        use="SC-01 offline wave sensitivity only. No measured spectrum, stage or mission release.",
        method="USACE EM 1110-2-1420 C-4..7, C-12, lagged spectrum and channel overlap",
        binding=BINDING,
        runtime=REVISION,
        configuration=config,
        sha256=hashes,
        reference=gorge.REFERENCE.copy(),
        growth=CEM,
        kinematics=SWAN,
        histories={
            case: dict(endUtc=t, windENMpsNewestFirst=w.tolist())
            for case, (t, w) in histories.items()
        },
    )


def history(case, hours):
    """Read consecutive ISD-Lite UTC hours, newest first, as east/north m/s.

    Treat each reported wind as a proxy over the preceding hour. A missing or
    ambiguous sample invalidates the scenario, including across midnight.
    """
    end = datetime(*gorge.DATES[case], tzinfo=timezone.utc)
    times = [end - timedelta(hours=i) for i in range(hours)]
    rows = {}
    for year in sorted({t.year for t in times}):
        for line in gzip.decompress(gorge.station(year).read_bytes()).splitlines():
            r = line.split()
            key = tuple(int(v) for v in r[:4])
            if key in rows:
                raise ValueError("Duplicate wind observation")
            rows[key] = int(r[7]), int(r[8])
    wind = []
    for t in times:
        bearing, speed = rows.get((t.year, t.month, t.day, t.hour), (-1, -1))
        if speed < 0 or not 0 <= bearing <= 360 or (not bearing and speed):
            raise ValueError(f"Missing station wind at {t}")
        angle = math.radians(270 - bearing)
        wind.append([speed / 10 * math.cos(angle), speed / 10 * math.sin(angle)])
    if max(math.hypot(*v) for v in wind) > max(q[0] for q in gorge.STRESS.values()):
        raise ValueError("Station wind beyond reference domain")
    return end.isoformat(), np.round(wind, 10)


def growth(wind, fetch, lag=0):
    """Return the strongest contiguous supporting duration behind an arrival.

    Wind is hourly along-ray speed, newest first. Fetch in metres, lag in
    seconds. A reversal terminates growth. Evaluate each duration using its
    time-mean positive projected speed as the over-water U10 proxy. USACE
    EM 1110-2-1420 (2018), C-4..7 and C-12. The maximum is a growth envelope,
    not a reconstructed spectrum. No residual forecast from missing hours.
    """
    if not math.isfinite(lag) or lag < 0 or lag >= len(wind) * 3600:
        raise ValueError("Wind history does not cover travel")
    if not math.isfinite(fetch) or fetch <= 0 or not np.isfinite(wind).all():
        raise ValueError("Expected positive open-water fetch and finite wind")
    best = dict(hsM=0.0, periodS=0.0, windMps=0.0, durationS=0.0, fetchM=0.0)
    integrated = 0.0
    for i in range(int(lag // 3600), len(wind)):
        if wind[i] <= 0:
            break
        duration = (i + 1) * 3600 - lag
        integrated += wind[i] * min(duration, 3600)
        u = integrated / duration
        friction = u * math.sqrt(0.001 * (1.1 + 0.035 * u))
        limit = 0.00523 * math.sqrt(CEM_G * friction) * duration**1.5
        effective = min(fetch, limit)
        hs = 0.0413 * friction * math.sqrt(effective / CEM_G)
        if hs > best["hsM"]:
            best = dict(
                hsM=hs,
                periodS=0.651 * (effective * friction / CEM_G**2) ** (1 / 3),
                windMps=u,
                durationS=duration,
                fetchM=effective,
            )
    return best


class Channel:
    """Known positive ENC lower-bound water only, in the trial ENU frame."""

    def __init__(self, frame, source, step_deg=2):
        depths, exclude = {}, []
        for row in json.loads(gorge.ENC.read_bytes())["features"]:
            p = row["properties"]
            kind = p["object_class"]
            if not row["geometry"] or kind not in (
                "DEPARE",
                "LNDARE",
                "UNSARE",
                "DAMCON",
            ):
                continue
            polygon = sh.transform(
                sh.geometry.shape(row["geometry"]), frame.project, interleaved=False
            )
            z = p.get("DRVAL1")
            if kind == "DEPARE" and z and z > 0:
                depths.setdefault(z, []).append(polygon)
            elif polygon.area > 0:
                exclude.append(polygon)
        self.layers = {z: sh.union_all(gs) for z, gs in sorted(depths.items())}
        self.water = sh.union_all(list(self.layers.values())).difference(
            sh.union_all(exclude)
        )
        sh.prepare(self.water)
        for band in self.layers.values():
            sh.prepare(band)
        # Split the perimeter so long rays only query the segments they cross.
        segments = []
        for ring in sh.get_rings(sh.get_parts(self.water)):
            xy = sh.get_coordinates(ring)
            segments.extend(sh.linestrings(np.stack([xy[:-1], xy[1:]], axis=1)))
        self.edges = sh.STRtree(segments)
        self.hatchery = np.array(frame.project(*source))
        self.rays = np.arange(-60, 60 + step_deg / 2, step_deg)
        angles = np.radians(self.rays)
        self.directions = np.column_stack([np.cos(angles), np.sin(angles)])
        self.west = self.fetch(self.hatchery)
        # Longest westerly projection from the source. Resolved independently
        # of the small visual atlas and of any later wave-shelter estimate.
        self.source = int(np.argmax(self.west * self.directions[:, 0]))

    def fetch(self, xy):
        """Unobstructed upstream distances along the trial wind-sector rays."""
        if not sh.contains_xy(self.water, *xy):
            raise ValueError("Wave origin lacks known water")
        span = (
            math.hypot(*np.subtract(self.water.bounds[2:], self.water.bounds[:2])) + 1
        )
        rays = sh.linestrings(
            np.stack(
                [np.tile(xy, (len(self.rays), 1)), xy - span * self.directions], axis=1
            )
        )
        i, j = self.edges.query(rays, predicate="intersects")
        hits = sh.intersection(rays[i], self.edges.geometries[j])
        distances = np.full(len(rays), np.inf)
        np.minimum.at(distances, i, sh.distance(sh.Point(xy), hits))
        if not np.isfinite(distances).all():
            raise ValueError("Unbounded wave fetch")
        return distances

    def path(self, dest, step=500.0, spacing=50.0):
        """Find a smooth eastgoing transmission corridor on a fixed section grid.

        Keep only fully wet lines within 60 degrees of east. Minimize sum of
        squared heading changes from the incident band. This maximizes overlap
        between successive Gaussian directional distributions of equal width.
        Never join disconnected patches just because sampled vertices are wet.
        """
        start = self.hatchery
        if not sh.contains_xy(self.water, *dest) or dest[0] <= start[0]:
            raise ValueError("Invalid receiver")
        stations = np.linspace(
            start[0], dest[0], math.ceil((dest[0] - start[0]) / step) + 1
        )
        y = (
            np.arange(
                math.floor(self.water.bounds[1] / spacing),
                math.ceil(self.water.bounds[3] / spacing),
            )
            * spacing
        )
        layers = [[start[1]]]
        for x in stations[1:-1]:
            layers.append(y[sh.contains_xy(self.water, x, y)])
        layers.append([dest[1]])
        previous = np.zeros(1, dtype=int)
        azimuth = np.radians([self.rays[self.source]])
        cost = np.zeros(1)
        chain = []
        for i, (left, right) in enumerate(zip(layers, layers[1:])):
            dx = stations[i + 1] - stations[i]
            dy = np.subtract.outer(left, right)
            a, b = np.nonzero(abs(dy) <= math.sqrt(3) * dx)
            segments = sh.linestrings(
                np.stack(
                    [
                        np.column_stack(
                            [np.full(len(a), stations[i]), np.take(left, a)]
                        ),
                        np.column_stack(
                            [np.full(len(b), stations[i + 1]), np.take(right, b)]
                        ),
                    ],
                    axis=1,
                )
            )
            wet = sh.covers(self.water, segments)
            a, b = a[wet], b[wet]
            angle = np.arctan2(-dy[a, b], dx)
            # One dynamic-programming state per directed wet segment.
            valid = np.isin(a, previous)
            a, b, angle = a[valid], b[valid], angle[valid]
            if not len(a):
                raise ValueError("No continuous charted transmission corridor")
            back = np.empty(len(angle), int)
            for node in np.unique(a):
                p = np.flatnonzero(previous == node)
                q = np.flatnonzero(a == node)
                options = cost[p, None] + (azimuth[p, None] - angle[q]) ** 2
                back[q] = p[options.argmin(axis=0)]
            cost = cost[back] + (azimuth[back] - angle) ** 2
            previous, azimuth = b, angle
            chain.append((np.take(right, b), back))
        selected = int(np.argmin(cost))
        points = []
        for y, back in reversed(chain):
            points.append(y[selected])
            selected = back[selected]
        return np.column_stack([stations, [start[1], *reversed(points)]])

    def profile(self, path):
        """Exact length by lower-depth band for each wet leg, no DEM or stage."""
        lines = sh.linestrings(np.stack([path[:-1], path[1:]], axis=1))
        if not sh.covers(self.water, lines).all():
            raise ValueError("Blocked corridor")
        groups = np.array(
            [sh.length(sh.intersection(lines, layer)) for layer in self.layers.values()]
        ).T
        if not np.allclose(groups.sum(axis=1), sh.length(lines), rtol=0, atol=1e-5):
            raise ValueError("Ambiguous or missing depth coverage")
        return np.array(list(self.layers)), groups


def kinematics(sigma, depth, gravity):
    """Finite-depth wavenumber and intrinsic group speed, SI, linear theory."""
    deep = sigma**2 / gravity
    k = np.maximum(deep, np.sqrt(deep / depth))
    for _ in range(8):
        th = np.tanh(k * depth)
        k -= (k * th - deep) / (th + k * depth * (1 - th**2))
    kh = k * depth
    return k, 0.5 * sigma / k * (1 + 2 * kh / np.sinh(2 * kh))


def transport(
    path,
    depths,
    lengths,
    source_angle,
    source_depth,
    receiver_depth,
    frequencies,
    flow,
    gravity,
):
    """Resolve travel once per source frequency on the full wet corridor.

    Hold absolute frequency fixed. Evaluate c_g + projected current by
    lower-depth band and segment (SWAN kinematics, not the SWAN model).
    Use a constant-width tube for action flux. Cross-ray advection, changes
    within each depth band, reflection, bed losses and focusing are omitted.
    Reject blocking and any failed positive-group-speed dispersion solution.
    """
    delta = np.diff(path, axis=0)
    angles = np.r_[source_angle, np.arctan2(delta[:, 1], delta[:, 0])]
    turns = np.diff(angles)
    along = flow * np.cos(angles)
    sigma0 = math.tau * np.asarray(frequencies)
    k0, c0 = kinematics(sigma0, source_depth, gravity)
    omega = sigma0 + k0 * along[0]
    if np.any(omega <= 0) or np.any(c0 + along[0] <= 0):
        raise ValueError("Incident peak blocked")
    # Only nonzero wet lengths enter the sum. Append the true receiver
    # depth even if its supporting polygon ends at the exact launch point.
    i, j = np.nonzero(lengths)
    z = np.r_[depths[j], receiver_depth]
    u = np.r_[along[i + 1], along[-1]]
    if not np.isfinite(z).all() or np.any(z <= 0):
        raise ValueError("Invalid transmission depth")
    # Solve sqrt(g k tanh(k h)) + k u = omega on the forward branch.
    deep = omega[:, None] ** 2 / gravity
    k = np.maximum(deep, np.sqrt(deep / z))
    for _ in range(10):
        th = np.tanh(k * z)
        sigma = np.sqrt(gravity * k * th)
        speed = 0.5 * sigma / k * (1 + k * z * (1 - th**2) / th) + u
        if np.any(speed <= 0) or not np.isfinite(speed).all():
            raise ValueError("Current blocks incident spectrum")
        residual = sigma + k * u - omega[:, None]
        if np.max(np.abs(residual)) < 1e-10:
            break
        k -= residual / speed
        if np.any(k <= 0):
            raise ValueError("Invalid forward wave number")
    else:
        raise ValueError("Cannot propagate wave spectrum")
    lag = (lengths[i, j] / speed[:, :-1]).sum(axis=1)
    gain = np.sqrt(sigma[:, -1] / sigma0 * (c0 + along[0]) / speed[:, -1])
    return dict(
        travelS=lag,
        direction=float(angles[-1]),
        periodS=math.tau / sigma[:, -1],
        omega=omega,
        squaredTurns=float(turns @ turns),
        shoal=gain,
    )


def component(travel, index, spread):
    """Extract a peak and the Gaussian directional amplitude overlap at bends.

    Integrating the square root of two unit-normal Gaussian power densities
    separated by angle d gives exp(-d²/(8 sigma²)). Multiplication along
    the wet sections is an assumed corridor transfer, not a diffraction law.
    """
    overlap = math.exp(-travel["squaredTurns"] / (8 * math.radians(spread) ** 2))
    shoal = float(travel["shoal"][index])
    return dict(
        travelS=float(travel["travelS"][index]),
        direction=travel["direction"],
        periodS=float(travel["periodS"][index]),
        omega=float(travel["omega"][index]),
        overlap=overlap,
        shoal=shoal,
        transfer=overlap * shoal,
    )


def local_train(winds, fetch, directions):
    """Directional RMS height and energy-weighted peak of independent wind rays."""
    growths = [growth(winds @ d, x) for d, x in zip(directions, fetch, strict=True)]
    # cos^6 spreading as used by the local JONSWAP grid. No energy from
    # an adverse or blocked ray. Wind projection is part of the growth law.
    weights = np.maximum(0, directions @ winds[0]) ** 6
    if weights.sum() == 0:
        raise ValueError("No incident wind in the west sector")
    weights /= weights.sum()
    power = weights * np.square([r["hsM"] for r in growths])
    angle = power @ directions
    return dict(
        hsM=math.sqrt(power.sum()),
        periodS=float(np.average([r["periodS"] for r in growths], weights=power)),
        direction=math.atan2(angle[1], angle[0]),
        fetchM=float(np.dot(weights, fetch)),
    )


def spectral_transfer(
    winds,
    source_fetch,
    source_dir,
    reference,
    frequencies,
    travel,
    *,
    fetch_limited=False,
):
    """Fit one narrow incoming peak to a travelling, time-dependent sea.

    At each intrinsic source frequency use the wind at its own release, not
    the wind at the receiver now. The light cases and Swell use the USACE
    peak directly. The comparison cases scale growth to the mature reference
    period over this same reach. Let the analytic source JONSWAP tail travel
    outside the reference bin cutoffs. The receiving Rust grid
    retains those cutoffs around the reduced peak. The first, faster group
    can thus arrive before energy near the generation peak.
    """
    band = gorge.incoming(reference)
    support = gorge.STRESS[reference][0] * source_dir[0]
    friction = support * math.sqrt(0.001 * (1.1 + 0.035 * support))
    mature = 0.651 * (source_fetch * friction / CEM_G**2) ** (1 / 3)
    projected = winds @ source_dir
    # The first missing hour is not calm. Exclude unsupported frequencies
    # from integration and record the loss of coverage at the slow end.
    supported = travel["travelS"] < len(winds) * 3600
    count = int(supported.sum())
    report = dict(
        maturePeriodS=float(mature),
        excludedBins=len(frequencies) - count,
        coveredToHz=float(frequencies[supported][-1]) if count else None,
    )
    if count < 3:
        return report | dict(
            active=False, reason="insufficient history", transport=None, hsM=None
        )
    if not np.all(supported[:count]):
        raise ValueError("Discontinuous wind coverage")
    frequencies = frequencies[:count]
    generated = [
        growth(projected, source_fetch, lag) for lag in travel["travelS"][:count]
    ]
    peak = np.array([s["periodS"] for s in generated])
    if not fetch_limited:
        peak = band["period"] * np.minimum(1, peak / mature)
    report["periodModel"] = "fetch" if fetch_limited else "reference"
    hs = np.array([s["hsM"] for s in generated])

    def density(r):
        r = np.maximum(r, 0.01)
        width = np.where(r <= 1, 0.07, 0.09)
        factor = np.exp(-0.5 * ((r - 1) / width) ** 2)
        return r**-5 * np.exp(-1.25 * r**-4) * band["gamma"] ** factor

    # Hm0² spectral density per source Hz. Bound integration to the usable
    # numerical band; unsupported arrivals add no variance.
    area = quad(density, 0.01, 100, points=[1])[0]
    power = hs**2 * peak * density(peak * frequencies) / area
    receiver = 1 / travel["periodS"][:count]
    df = np.gradient(receiver, frequencies)
    if np.any(df <= 0):
        raise ValueError("Non-monotone transmitted frequency")
    overlap = component(travel, 0, band["spread_deg"])["overlap"]
    delivered = power * np.square(travel["shoal"][:count] * overlap)
    # The frequency Jacobian changes the peak location, not total variance
    # integrated on the source grid.
    i = int(np.argmax(delivered / df))
    if not delivered[i]:
        return report | dict(
            active=False, reason="no arriving energy", transport=None, hsM=0.0
        )
    if i in (0, len(receiver) - 1):
        raise ValueError("Arrival peak unsupported by history or frequency grid")
    return report | dict(
        active=True,
        generation=generated[i],
        sourcePeakS=float(peak[i]),
        sourceComponentS=float(1 / frequencies[i]),
        incidentHsSquaredM2=float(np.trapezoid(power, frequencies)),
        hsM=math.sqrt(np.trapezoid(delivered, frequencies)),
        transport=component(travel, i, band["spread_deg"]),
    )


def weather(channel, site, config, histories, intervals=320, step=500, spacing=50):
    """Compute Rust fragments and attach ENU path/timing evidence to site.

    The three legacy fetch readouts remain display diagnostics only. Weather
    growth uses the full wind sector. The local generator's lower period limit
    is explicit in periodFloor. A missing incoming band is null, never a
    borrowed peak. No case changes the BD02 chart or motion authority.
    """
    dest = np.array([site["x"], site["y"]])
    path = channel.path(dest, step, spacing)
    depths, lengths = channel.profile(path)
    source = channel.source
    source_angle = math.radians(channel.rays[source])
    source_depth = next(
        z
        for z, layer in channel.layers.items()
        if sh.contains_xy(layer, *channel.hatchery)
    )
    fetch = channel.fetch(dest)
    site["fetch"] = fetch[np.isin(channel.rays, [10, 0, -10])][::-1].tolist()
    frequencies = np.linspace(0.2, 1, intervals + 1)
    exposure = dict(
        sourceEN=channel.hatchery.tolist(),
        sourceDepthM=source_depth,
        sourceBearingDeg=int(270 - channel.rays[source]),
        sourceFetchM=float(channel.west[source]),
        startEN=(
            channel.hatchery - channel.directions[source] * channel.west[source]
        ).tolist(),
        corridorEN=path.tolist(),
        distanceM=float(lengths.sum()),
        bandsM=depths.tolist(),
        distanceByBandM=lengths.tolist(),
        bearingsDeg=(270 - channel.rays).tolist(),
        fetchM=fetch.tolist(),
        samplingHz=[float(frequencies[0]), float(frequencies[-1])],
        intervals=intervals,
        sectionStepM=step,
        northStepM=spacing,
        trials={},
    )

    def propagate(grid):
        return transport(
            path,
            depths,
            lengths,
            source_angle,
            source_depth,
            site["depth"],
            grid,
            config["flow"],
            config["gravity"],
        )

    travel = propagate(frequencies)
    cases = {}
    arrivals = {}
    for name, preset in config["presets"].items():
        case, reference, wind, sea_hs, swell_hs = preset
        end, history_wind = histories[case]
        u = history_wind.copy()
        if wind is not None:
            u[0] = [wind, 0]
        local = local_train(u, fetch, channel.directions)
        band = gorge.incoming(reference)
        # Light wind is local to the receiver. Swell changes the regional
        # final hour as well. Keep distinct forcing and peak models apart.
        remote_wind = wind if name == "Swell" else None
        fetch_limited = name in ("Dry calm", "Light", "Swell")
        key = case, reference, remote_wind, fetch_limited
        if key not in arrivals:
            arrivals[key] = spectral_transfer(
                u if remote_wind is not None else history_wind,
                channel.west[source],
                channel.directions[source],
                reference,
                frequencies,
                travel,
                fetch_limited=fetch_limited,
            )
        evidence = arrivals[key]
        h = local["hsM"] if sea_hs is None else sea_hs
        period = max(1.0, local["periodS"])
        incoming_h = 0.0
        swell = None
        if evidence["active"]:
            arrival = evidence["transport"]
            incoming_h = evidence["hsM"] if swell_hs is None else swell_hs
            if name == "Gorge":
                incoming_h *= arrival["transfer"]
            # Source and local waves are distinct by origin and direction.
            # A decaying train need not outrank the local peak period.
            if not 1 <= arrival["periodS"] <= 15:
                raise ValueError("Incoming band unresolved or outside solver range")
            swell = band | dict(
                hs=incoming_h,
                period=arrival["periodS"],
                direction=arrival["direction"],
                exponent=30,
            )
        if not (
            0 <= min(h, incoming_h)
            and math.hypot(h, incoming_h) <= min(0.6, site["depth"] / 2)
            and 0 <= u[0, 0] <= 16
            and abs(u[0, 1]) < 1e-6
            and 1 <= period <= 15
        ):
            raise ValueError("Outside ordinary mixed sea")
        cases[name] = dict(
            wind=[float(u[0, 0]), 0, 0],
            current=[config["flow"], 0, 0],
            hs=h,
            period=period,
            direction=local["direction"],
            jonswap=dict(
                gamma=3.3,
                exponent=6,
                lower=0.55,
                upper=2.6,
                directions=7,
                depth=site["depth"],
                swell=swell,
            ),
        )
        exposure["trials"][name] = dict(
            endUtc=end,
            history=case,
            reference=reference,
            local=local,
            periodFloor=period != local["periodS"],
            **evidence,
        )
    site["development"] = exposure
    return cases
