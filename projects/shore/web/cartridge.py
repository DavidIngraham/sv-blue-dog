"""Build an isolated browser trial from a locally published simulator.

The demo station receives only the shared sailing engine, BD02 package, six
numeric starts and public geographic coordinates. No session, signing key or
device credential is copied. The simulation clock stays distinct from UTC.
"""

import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPLAY = HERE.parents[1] / "simulation/replay"


def map_svg(atlas):
    """Render the regional chart into a public background in metres east and south."""
    from shapely.geometry import Polygon, box
    from shapely import get_parts, make_valid

    extent = box(-8700, -3000, 9900, 3200)
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-8700 -3200 18600 6200">',
        "<title>Columbia River, Hood River Bridge to Lyle. NOAA ENC derivative for observation display only.</title>",
        '<rect x="-8700" y="-3200" width="18600" height="6200" fill="#dbe7dd"/>',
    ]
    for layer, color in (
        ("unknown", "#aaccc9"),
        ("shoal", "#88c8c4"),
        ("deep", "#4691a2"),
        ("channel", "#68afbc"),
        ("dry", "#dfcf9f"),
        ("bridge", "#406377"),
    ):
        rings = []
        for member in atlas["chart"][layer]:
            poly = (
                make_valid(Polygon(member[0], member[1:]))
                .intersection(extent)
                .simplify(12)
            )
            for piece in get_parts(poly):
                if piece.geom_type == "Polygon" and not piece.is_empty:
                    for ring in (piece.exterior, *piece.interiors):
                        rings.append(
                            "M"
                            + " ".join(f"{x:.0f},{-y:.0f}" for x, y in ring.coords)
                            + "Z"
                        )
        if rings:
            lines.append(
                f'<path fill="{color}" fill-rule="evenodd" d="{" ".join(rings)}"/>'
            )
    return "\n".join(lines + ["</svg>", ""])


def cartridge(
    site, target, refresh=False, overlay=None, wasm=None, *, include_platform=False
):
    """Verify the offline engine's embedded chart and retain a minimal test cartridge."""
    from projects.vessel.assembly.analysis import gorge
    from projects.vessel.assembly.analysis.sea_trials import screen_job, service_profile

    marker = '<script type="application/json" id="data">'
    data = json.loads(
        site.read_text(encoding="utf8").split(marker, 1)[1].split("</script>", 1)[0]
    )
    wiring = data["installedWiring"]
    atlas = wiring["atlas"]
    meta = atlas["regional"]
    image = base64.b64decode(data["batch"]["regional"], validate=True)
    if hashlib.sha256(image).hexdigest() != meta["sha256"] or image[:4] != b"BD02":
        raise ValueError("Invalid simulator BD02 cartridge")
    if refresh:
        (HERE / "river.svg").write_text(map_svg(atlas), encoding="utf8", newline="\n")
    jobs = {}
    for loc in atlas["sites"]:
        # The atlas is the only copy of regional weather. Never append display
        # metadata to a solver job, which Rust also accepts directly.
        for name in (
            "Gorge breeze",
            "Gorge blow",
            "Dry calm",
            "Light",
            "Gorge",
            "Swell",
        ):
            if name not in loc.get("weather", {}):
                raise ValueError(f"Missing {name} weather for {loc['name']}")
        job = data["installedScenes"][loc["name"]]
        fit = wiring["fits"]["short"]
        job["sea"] = fit["sea"] | dict(
            windIntegrity=wiring["windIntegrity"], rollObserver=wiring["rollObserver"]
        )
        job["integrated"]["probe"] = fit["probe"]
        for key in ("worm", "helm_drive"):
            if job[key]["ratio"] != fit[key]["ratio"] or "sealNm" not in job[key]:
                raise ValueError("Install the matching SC-01 sealed drive first")
            job[key]["wingInertiaKgM2"] = fit[key]["wingInertiaKgM2"]
        if job.get("survey", {}).get("beat"):
            job["survey"] = wiring["shortSurvey"]
        jobs[loc["name"]] = job
    binary = (
        wasm.read_bytes() if wasm else base64.b64decode(data["wasm"], validate=True)
    )
    if not binary.startswith(b"\x00asm\x01\x00\x00\x00"):
        raise ValueError("Expected a version 1 WebAssembly sailing solver")
    result = dict(
        wasm=base64.b64encode(binary).decode("ascii"),
        wasm_sha256=hashlib.sha256(binary).hexdigest(),
        batch=data["batch"] | dict(jobs=[]),
        jobs=jobs,
        stability=wiring["stabilityTrial"],
        stress={name: gorge.stress(name) for name in gorge.STRESS},
        service={name: service_profile(job) for name, job in jobs.items()},
        meta=meta,
        index=wiring["production"]["index"],
        renderer=dict(
            atlas=atlas,
            production=wiring["production"],
            array=wiring["array"],
            pivot=data["pivot"],
            windHead=data["windHead"],
        ),
        initial=data["batch"]["jobs"][0]["scenario"]["name"],
    )
    if overlay:
        manifest = json.loads(overlay.read_bytes())
        image = overlay.with_suffix(".bd02").read_bytes()
        if (
            hashlib.sha256(image).hexdigest() != manifest["sha256"]
            or manifest["revision"] <= meta["revision"]
        ):
            raise ValueError("Unmatched chart overlay or old revision")
        result["review"] = dict(
            metadata=manifest, blob=base64.b64encode(image).decode("ascii")
        )
    target.parent.mkdir(exist_ok=True, parents=True)
    if include_platform:
        # Derive both distinct profiles from the exact same unmodified load.
        # The opt-in kit is a file alongside (never a switch inside) a run.
        from projects.shore.web.blank import platform

        extra = json.dumps(
            platform(result), separators=(",", ":"), allow_nan=False
        ).encode("utf8")
        result["platform_sha256"] = hashlib.sha256(extra).hexdigest()
        target.with_name("platform.json").write_bytes(extra)
    result["jobs"] = {name: screen_job(job) for name, job in jobs.items()}
    # Bundle the same upstream WebGL code used by the stand-alone viewer.
    # Browser station hosts never compile code supplied by a caller.
    prefix = ["wsl.exe", "-d", "Ubuntu-24.04", "--"] if os.name == "nt" else []
    render = subprocess.run(
        [
            *prefix,
            "./node_modules/.bin/esbuild",
            "river.mjs",
            "--bundle",
            "--format=esm",
            "--minify",
            "--legal-comments=inline",
        ],
        cwd=REPLAY,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    result["renderer"]["sha256"] = hashlib.sha256(render).hexdigest()
    target.with_name("river.js").write_bytes(render)
    target.write_text(
        json.dumps(result, separators=(",", ":"), allow_nan=False), encoding="utf8"
    )


if __name__ == "__main__":
    if not __package__:
        sys.path.insert(0, str(HERE.parents[2]))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("solar", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--overlay", type=Path)
    p.add_argument(
        "--wasm", type=Path, help="Locally built river.wasm for this source revision"
    )
    p.add_argument("--refresh-map", action="store_true")
    args = p.parse_args()
    cartridge(args.solar, args.out, args.refresh_map, args.overlay, args.wasm)
