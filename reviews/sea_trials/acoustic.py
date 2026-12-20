"""Attribute W1G pair disagreement on the exact acoustic samples of earlier runs.

Use a detached, host-only telemetry overlay. Derive alternatives from the
original timed reciprocal path loop, including random stream keys, clocks
and gain. Feed none of the alternatives back into the pilot. Require exact
reconstruction of all four signed velocities and unchanged original decisions.
Results describe conditional, interacting source sensitivities, not a budget
whose individual terms can be added. The frozen registered cohort is excluded.
"""

import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys


from . import voyages as v, observer, sensitivity, cross_site

OUT = cross_site.CROSS / "path-analysis"
OUTPUT = OUT / "raw.json.gz"
TRIAL = OUT / "river"
HOST = OUT / "host"
FACTORS = (
    "pairedMap",
    "horizontalMap",
    "noTipRate",
    "noShear",
    "simultaneous",
    "unitGain",
    "noPathJitter",
    "noBaseEcho",
    "noFilmEcho",
    "noQuantization",
)
STAGES = (
    "meanMap",
    "timedMap",
    "withGain",
    "withPathJitter",
    "withBaseEcho",
    "withFilm",
    "asRecorded",
)
SCREENS = ("raw-wet", "raw-calm")


def _overlay(source):
    """Copy the frozen velocity loop, excluding writes to diagnostics."""

    def checked(body, old, new):
        if body.count(old) != 1:
            raise ValueError("Stale diagnostic location", old)
        return body.replace(old, new)

    loop = source[
        source.index("for (i, [fwd, rev])") : source.index(
            "let sum = (times[0] + times[1])"
        )
    ]
    loop = (
        loop[: loop.index("self.delay_us")]
        + loop[loop.index("            }\n                self.path_mps[i]") :]
        + "}"
    )
    loop = checked(loop, "self.path_mps[i]", "parts[i]")
    loop = checked(
        loop,
        "table[i] as f64",
        "(if paired {0.5*(table[i] as f64 + table[i^1] as f64)} else {table[i] as f64})",
    )
    loop = checked(loop, "table[4 + i] as f64", "jitter * table[4 + i] as f64")
    loop = checked(
        loop,
        "0.35 * n + 0.2 * (u(20 + lane) - 0.5)",
        "base*(0.35 * n + 0.2 * (u(20 + lane) - 0.5))",
    )
    loop = checked(
        loop,
        "((ideal + echo) * hz).round() / hz",
        "if tick { ((ideal + echo) * hz).round() / hz } else { ideal + echo }",
    )
    fixture = """
            let evaluate = |h: V, flat: bool, paired: bool, rate: f64, gain: f64,
                            jitter:f64, base:f64, wet:f64, tick:bool| -> [f64;4] {
                let el = if flat {0.} else {h.z.atan2(h.with_z(0.).length())};
                let mut parts=[0.;4];
                /* EXACT LOOP */
                parts
            };
            let tip=b.w.cross(r);
            let shear=b.q.conjugate()*(plant.world.wind(point,time)*(self.wind_shear_ratio-1.));
            let head=|z:V| V::new(c*z.x+s*z.y,c*z.y-s*z.x,z.z);
            let full=evaluate(h,false,false,rate,gain,1.,1.,wet,true);
            assert_eq!(self.path_mps,full);
            let gap=|x:[f64;4]|(x[0]-x[1]).abs().max((x[2]-x[3]).abs());
            let trace=[
                evaluate(h,false,false,0.,1.,0.,0.,0.,false),
                evaluate(h,false,false,rate,1.,0.,0.,0.,false),
                evaluate(h,false,false,rate,gain,0.,0.,0.,false),
                evaluate(h,false,false,rate,gain,1.,0.,0.,false),
                evaluate(h,false,false,rate,gain,1.,1.,0.,false),
                evaluate(h,false,false,rate,gain,1.,1.,wet,false),
                full,
            ].map(gap);
            let alternatives=[
                evaluate(h,false,true,rate,gain,1.,1.,wet,true),
                evaluate(h,true,false,rate,gain,1.,1.,wet,true),
                evaluate(h+head(tip),false,false,rate,gain,1.,1.,wet,true),
                evaluate(h-head(shear),false,false,rate,gain,1.,1.,wet,true),
                evaluate(h,false,false,0.,gain,1.,1.,wet,true),
                evaluate(h,false,false,rate,1.,1.,1.,wet,true),
                evaluate(h,false,false,rate,gain,0.,1.,wet,true),
                evaluate(h,false,false,rate,gain,1.,0.,wet,true),
                evaluate(h,false,false,rate,gain,1.,1.,0.,true),
                evaluate(h,false,false,rate,gain,1.,1.,wet,false),
            ].map(gap);
            let clear=!blank && peak <= 11. && self.spread_us <= 0.28
                           && local.length() <= 22. && local.is_finite();
            self.shot_audit.push(json!({"ms":t,"wet":wet,"elevationRad":el,
               "timeRateRadS":rate,"tipMps":tip.length(),"pathMps":full,
               "otherwiseReadable":clear,"stages":trace,"alternatives":alternatives}));
"""
    return fixture.replace("/* EXACT LOOP */", loop)


def build():
    """Compile a diagnostic clone of the checked secondary host only."""
    bound = _read(cross_site.CROSS / "observer.json")
    if (
        bound["active"] != _read(v.MANIFEST)["rustSha256"]
        or v._sources() != _read(v.MANIFEST)["sources"]
    ):
        raise ValueError("Host inputs changed")
    base = sensitivity.WORK
    for path, h in bound["host"].items():
        if v.digest(base / path) != h:
            raise ValueError("Detached observer changed", path)
    shutil.copytree(base / "src", HOST / "src", dirs_exist_ok=True)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copyfile(base / name, HOST / name)
    src = HOST / "src/river/integrated.rs"
    overlay = _overlay(src.read_text(encoding="utf-8"))
    edit = sensitivity.substitute
    edit(
        src,
        "pub stock_disagree: u64,",
        "pub stock_disagree: u64,\n    #[serde(skip)]\n    shot_audit: Vec<Value>,",
    )
    edit(
        src,
        'v["journal"] = json!(self.journal);',
        'v["journal"] = json!(self.journal);\n        v["shot_audit"] = json!(self.shot_audit);',
    )
    at = "self.stock_disagree += u64::from(disagree);"
    edit(src, at, at + "\n" + overlay)
    cmd = "cargo build --locked --offline --release --bin river"
    if sys.platform == "win32":
        cmd = [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "bash",
            "-c",
            'source "$HOME/.cargo/env" && export CARGO_TARGET_DIR="$HOME/.cache/bluedog/paired-acoustics" && '
            + cmd
            + ' && cp "$CARGO_TARGET_DIR/release/river" river',
        ]
        host = HOST / "river"
    else:
        cmd = cmd.split() + ["--target-dir", "target"]
        host = HOST / "target/release/river"
    subprocess.run(cmd, cwd=HOST, check=True)
    shutil.copyfile(host, TRIAL)
    if sys.platform != "win32":
        TRIAL.chmod(0o755)
    v._store(
        OUT / "source.json",
        dict(
            observer=bound["observer"],
            origin=bound["active"],
            privateSource=v.digest(src),
            script=v.digest(Path(__file__)),
            binary=v.digest(TRIAL),
        ),
    )
    print(v.digest(TRIAL), flush=True)


def _read(path):
    if path.suffix == ".gz":
        return json.loads(gzip.decompress(path.read_bytes()))
    return json.loads(path.read_bytes())


def capture(workers):
    """First two preassigned draws per site and direction, both decks.

    Keep every acoustic query through the first loss of authority inclusive.
    Also check all eight previously captured direct firmware replay traces.
    """
    source = _read(OUT / "source.json")
    if v.digest(TRIAL) != source["binary"] or source["script"] != v.digest(
        Path(__file__)
    ):
        raise ValueError("Use the bound diagnostic build")
    plan = v.protocol()
    inputs = _read(v.INPUTS)
    shots = []
    batch = inputs["batch"] | dict(workers=workers)
    wet = _read(v.DIR / "wet-control.json")
    for tag in (*SCREENS, "wire"):
        if tag == "wire":
            reference = _read(v.WORK / "sensors.json.gz")
            if reference["manifest"] != _read(v.MANIFEST):
                raise ValueError("Changed reference")
            rows = []
            for q in wet["cases"]:
                c = q["case"]
                target = next(x for x in reference["results"] if x["case"] == c)
                ref, j = v._case(
                    inputs,
                    plan,
                    c["site"],
                    c["seed"],
                    c["profile"] == "platform",
                    c["weather"],
                    [40, 0],
                    0,
                )
                rows.append((ref, j, target))
        else:
            reference = observer.read(tag + "-observer")
            rows = [
                (c, j, r)
                for (c, j), r in zip(
                    cross_site.rows(inputs, plan, tag), reference, strict=True
                )
                if (c["seed"] - cross_site.FIRST) % 5 < 2
            ]
        for start in range(0, len(rows), 12):
            chunk = rows[start : start + 12]
            jobs = []
            for c, j, r in chunk:
                if c != r["case"]:
                    raise ValueError("Pairing error")
                j["scenario"]["end"] = r["departure"]
                j["reach"]["region"]["target"] = [r["departure"], 0]
                jobs.append(j)
            trials = v.solve(TRIAL, batch, jobs)
            for (_, _, r), current in zip(chunk, trials, strict=True):
                m = current["metrics"]
                log = m["integrated"].pop("shot_audit")
                observer.compare([r], [r | dict(result=current)])
                if len(log) != m["integrated"]["attempted"]:
                    raise ValueError("Uninstrumented query")
                if tag == "wire":
                    q = next(i for i in wet["cases"] if i["case"] == r["case"])
                    by_ms = {i["ms"]: i for i in log}
                    for t in q["timeline"]:
                        if (
                            t["query"]
                            and by_ms[t["ms"]]["pathMps"] != t["packet"]["path_mps"]
                        ):
                            raise ValueError("Different four-path packet")
                cutoff = m["request_ms"] or m["time_ms"]
                loss = current["screen"]["first_loss"]
                shots.append(
                    dict(
                        tag=tag,
                        case=r["case"],
                        requestMs=m["request_ms"],
                        lastGoodMs=loss["last_solution"] if loss else None,
                        rows=[x for x in log if x["ms"] <= cutoff],
                    )
                )
        print(tag, len(rows), flush=True)
    v._store(OUTPUT, dict(source=source, records=shots))


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("task", choices=["build", "capture"])
    arg.add_argument("--workers", type=int, default=4, choices=range(1, 17))
    options = arg.parse_args()
    if options.task == "build":
        build()
    else:
        capture(options.workers)
