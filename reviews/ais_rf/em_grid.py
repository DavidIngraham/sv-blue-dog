"""IC-01 counterpoise screen using NEC2 wire grids for differential comparisons.

The folded conductor follows the envelope, not the winding. This solver estimates
changes in effective height and impedance with return geometry. Do not interpret
its absolute unloaded impedance as a prediction for HA.10.A.
"""

from dataclasses import dataclass
import json
import math
import subprocess
import numpy as np
from .mast import MAST, deck, parse, read_inputs
from .prepare import ROOT, HERE, digest, REVISION

DIR = MAST.parent / "em" / "grid"
LENGTHS = (214, 171, 150, 130, 110, 100, 80)


@dataclass(frozen=True)
class Sample:
    """Board length and mesh spacing in mm plus conductor and installation choices."""

    length: float
    style: str = "board"
    step: int = 10
    surroundings: str = "free"

    @property
    def key(self):
        """Return the filename stem for a single NEC deck."""
        return f"{self.style}-{self.length:g}-{self.step}-{self.surroundings}"


def geometry(case, p, wing):
    """Generate connected grids in the xz plane with the feed origin at ground top.

    Returns NEC geometry and conductor tag ranges for diagnostic currents. Units
    are mm until conversion in wire(). Positive z points toward the wing tip.
    """
    cards = []
    groups = {}

    def wire(a, b, label, n=None):
        if n is None:
            n = max(1, round(math.dist(a, b) / case.step))
        tag = len(cards) + 1
        cards.append(
            f"GW {tag} {n} " + " ".join(f"{v / 1000:.9f}" for v in (*a, *b, p[3]))
        )
        groups[tag] = label

    def grid(width, start, end, label):
        nx = max(1, round(width / (2 * case.step)))
        xs = np.linspace(-width / 2, width / 2, 2 * nx + 1)
        zs = np.linspace(start, end, max(1, round(abs(end - start) / case.step)) + 1)
        for z in zs:
            for a, b in zip(xs, xs[1:]):
                wire((a, 0, z), (b, 0, z), label, 1)
        for x in xs:
            for a, b in zip(zs, zs[1:]):
                wire((x, 0, a), (x, 0, b), label, 1)

    separate = case.style == "separate"
    width = 80.6 if case.style == "reference" else p[0] - 1
    length = case.length - (
        32.3 if case.style == "reference" else 0.5 if separate else 34.5
    )
    # Keep the voltage source one equal segment from the multiwire junction.
    wire((0, 0, 0), (0, 0, 7), "feed", 1)
    wire((0, 0, -7), (0, 0, 0), "neck", 1)
    wire((0, 0, 7), (0, 0, 14), "neck", 1)
    if separate:
        wire((0, 0, 14), (0, 0, 400), "radiator")
    else:
        wire((0, 0, 14), (0, 0, 32), "radiator")
        wire((0, 0, 32), (-9, 0, 32), "radiator")
        wire((-9, 0, 32), (-9, 0, 7), "radiator")
    grid(width, -7, -length, "ground")
    end = length
    if case.style in ("foil", "wire"):
        end = 179.5
        if case.style == "wire":
            wire((0, 0, -length), (0, 0, -end), "extension")
        else:
            # A 12 mm strip bonded at the middle of the board end. Align
            # the upper transverse wires with the existing grid to avoid overlap.
            for x in (-6, 6):
                wire((0, 0, -length), (x, 0, -length - 6), "extension", 1)
            wire((0, 0, -length), (0, 0, -length - 6), "extension", 1)
            grid(12, -length - 6, -end, "extension")
    if case.surroundings in ("cable", "installed"):
        wire((0, 0, -length), (0, -25, -length), "harness")
        wire((0, -25, -length), (0, -25, -length - 225), "harness")
    if case.surroundings == "installed":
        # Parallel passive scatterers as bounding cases, not powered radios.
        span = 1000 * math.sqrt(wing["inputs"][0] * wing["inputs"][1])
        offset = wing["axis"] - 60
        wire((0, offset, -span / 2), (0, offset, span / 2), "spar")
        wire((0, 266, -120), (0, 266, 45), "comms")
    return cards, groups


def extract(file, groups, v, p):
    """Read NEC power and currents, normalizing peak current to the feed."""
    rows = parse(file)
    out = []
    for chunk, (z, gain, eff), mhz in zip(
        file.read_text().split("ANTENNA INPUT PARAMETERS")[1:], rows, v[:2], strict=True
    ):
        currents = {}
        weighted_length = 0.0
        for line in (
            chunk.split("CURRENTS AND LOCATION")[1]
            .split("POWER BUDGET")[0]
            .splitlines()
        ):
            a = line.split()
            if len(a) == 10 and a[0].isdigit():
                key = groups[int(a[1])]
                currents[key] = max(currents.get(key, 0), float(a[8]))
                weighted_length += float(a[5]) * 299.792458 / mhz * float(a[8]) ** 2
        # Perturbative surface loss on the PEC wire currents. NEC2C's LD5
        # power accounting gave negative efficiency on the short grid.
        loss = (
            weighted_length
            / currents["feed"] ** 2
            * math.sqrt(math.pi * mhz * 1e6 * 4e-7 * math.pi / p[4])
            / (2 * math.pi * p[3] * 0.001)
        )
        sphere = np.array(
            [
                float(a[4])
                for line in chunk.split("RADIATION PATTERNS")[1].splitlines()
                if len(a := line.split()) >= 11 and a[0].endswith(".00")
            ]
        )
        mean_gain = (
            np.trapezoid(
                (10 ** (sphere.reshape(12, 37) / 10)).mean(axis=0)
                * np.sin(np.linspace(0, np.pi, 37)),
                dx=np.pi / 36,
            )
            / 2
        )
        pattern = [
            float(line.split()[2])
            for line in chunk.split("RADIATION PATTERNS")[1].splitlines()
            if line.strip().startswith("90.00 ")
        ]
        if not 0 < eff <= 100 or not np.isclose(
            currents["feed"] * abs(z), 1, rtol=0.001
        ):
            raise ValueError(file)
        out.append(
            dict(
                ohm=[z.real, z.imag],
                gain=gain,
                mean_gain=mean_gain,
                loss_ohm=loss,
                eff_pct=100 * z.real / (z.real + loss),
                vertical_dBi=pattern,
                current_ratio={k: a / currents["feed"] for k, a in currents.items()},
            )
        )
    return out


def run(samples):
    """Generate fresh decks, invoke the pinned NEC2C binary serially and export JSON."""
    v, _, _, p = read_inputs()
    wing_file = MAST.parent / "wing/section.json"
    wing = json.loads(wing_file.read_text())
    if (
        wing["revision"] != REVISION
        or wing["inputs"][5:]
        != json.loads((MAST / "inputs.json").read_text())["values"][10:]
    ):
        raise ValueError("Regenerate the IC-01 wing study")
    for path, sha in wing["sources"].items():
        if digest(ROOT / path) != sha:
            raise ValueError(f"Stale wing input {path}")
    solver = MAST / "solver/usr/bin/nec2c"
    if (
        digest(solver)
        != json.loads((MAST / "study.json").read_text())["hashes"]["nec2c"]
    ):
        raise ValueError("Unverified NEC2C")
    DIR.mkdir(parents=True, exist_ok=True)
    tags = {}
    for case in samples:
        wires, tags[case.key] = geometry(case, p, wing)
        (DIR / (case.key + ".nec")).write_bytes(
            deck(wires, p, f"2 0 0 {v[0]} {v[1] - v[0]:.8f}")
            .replace(f"LD 5 0 0 0 {p[4]}\n", "")
            .replace("RP 0 1 12 1000 90 0 0 30", "RP 0 37 12 1000 0 0 5 30")
            .encode()
        )
    subprocess.run(
        [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "bash",
            "-c",
            'set -e; cd build/analysis/ais/em/grid; for f in "$@"; do ../../mast/solver/usr/bin/nec2c -i"$f.nec" -o"$f.out"; done',
            "grid",
            *tags,
        ],
        cwd=ROOT,
        check=True,
    )
    result = {}
    for name, groups in tags.items():
        data = extract(DIR / (name + ".out"), groups, v, p)
        assert len(data) == 2
        print(
            name,
            data[0]["ohm"],
            data[0]["gain"],
            data[0]["eff_pct"],
            data[0]["mean_gain"],
        )
        result[name] = data
    report = dict(
        revision=REVISION,
        inputs={
            str(f.relative_to(ROOT)): digest(f)
            for f in [
                wing_file,
                solver,
                MAST / "inputs.json",
                HERE / "mast.py",
                HERE / "em_grid.py",
            ]
        },
        MHz=v[:2],
        cases=result,
    )
    (DIR / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False))


def sweep():
    """Pair each candidate with both geometric controls at two segment pitches."""
    for step in (10, 7):
        yield Sample(160.1, "reference", step)
        for env in ("free", "cable", "installed"):
            for length in LENGTHS:
                for style in (
                    ("board",)
                    if length >= 171
                    else ("board", "foil", "wire", "separate")
                ):
                    yield Sample(length, style, step, env)


if __name__ == "__main__":
    run(sweep())
