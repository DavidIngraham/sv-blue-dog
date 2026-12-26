"""Transfer the HA.10.A magnitude fits to reduced openEMS environmental cases.

A single matching network per physical layout minimizes the largest penalty
against separately tuned installed cases. Results apply to modeled vertical
polarization at matched bearings. Swept bandwidth describes port match only.
"""

import json
import numpy as np
from .folded import ref_fit, folded, candidates, limits, response
from .mast import read_inputs, MAST
from .prepare import ROOT, HERE, REVISION, digest

EM = MAST.parent / "em"


def transfer(row, reference, model, method, p):
    """Return corrected ohms, directional efficiency gain and total efficiency."""
    z = np.array(row["ohm"]) @ np.array([1, 1j])
    eff = np.array(row["efficiency"])
    gains = np.array(row["vertical_dBi"])
    if method == "direct":
        return z, gains, eff
    ref = np.array(reference["ohm"]) @ np.array([1, 1j])
    base = folded(np.array(row["MHz"]), model, p[5])
    factor = np.ones(len(z)) if method == "series" else base.imag / ref.imag
    corrected = base + factor * (z - ref)
    if np.any(corrected.real <= 0) or np.any(factor <= 0):
        raise ValueError("Non-passive correction")
    power_ratio = factor[:2] * z[:2].real / corrected[:2].real
    if np.any(eff * power_ratio > 1):
        raise ValueError("Active radiation efficiency")
    return corrected, gains + 10 * np.log10(power_ratio[:, None]), eff * power_ratio


def bandwidth(f, rl):
    """Report contiguous sampled -10 dB return loss span around the band center."""
    j = int(np.argmin(abs(f - 162)))
    if rl[j] < 10:
        return None
    a = b = j
    while a > 0 and rl[a - 1] >= 10:
        a -= 1
    while b < len(f) - 1 and rl[b + 1] >= 10:
        b += 1
    return [float(f[a]), float(f[b])]


def main():
    """Postprocess completed field runs, explicitly listing the meshes used."""
    v, parts, _, p = read_inputs()
    rows = {}
    files = [
        HERE / "em_transfer.py",
        HERE / "folded.py",
        HERE / "simulate.py",
        HERE / "em_wing.py",
        MAST / "inputs.json",
        MAST.parent / "wing/section.json",
        HERE / "em_foil.py",
        ROOT / "projects/vessel/sensors/ais/cad/foil/Foil_AIS.kicad_pcb",
    ]
    for file in sorted(EM.glob("*/field.json")):
        row = json.loads(file.read_text())
        assert row["revision"] == REVISION and row["MHz"][:2] == v[:2]
        if row["case"].endswith("-150"):
            if row["variant"] != digest(files[6]) or row["pcb"] != digest(files[7]):
                raise ValueError("Stale F3 geometry")
        for key, source in zip(
            ["source", "inputs", "wing", "geometry"],
            files[3:6] + [file.parent / "geometry.xml"],
            strict=True,
        ):
            if row[key] != digest(source):
                raise ValueError(f"Stale {key} in {file}")
        files.append(file)
        rows[file.parent.name] = row
    models, _ = ref_fit()
    trials = {}
    choices = candidates(True)
    series = np.unique(
        np.vstack(
            [
                np.column_stack((np.zeros(len(choices)), choices[:, 1:])),
                candidates(False),
            ]
        ),
        axis=0,
    )
    for name, row in rows.items():
        ref = rows.get("ref-160.1-wet0-can0-p" + str(row["pitch"]))
        if row["case"].startswith("ref"):
            continue
        if ref is None:
            raise ValueError(f"Missing reference model for {name}")
        direct = row["case"].startswith("separate")
        layout = row["case"] + ("-bare" if not row["shield"] else "")
        bucket = trials.setdefault(layout, {})
        for mode in ["direct"] if direct else ["scaled", "series"]:
            for branch, model in enumerate(models):
                z, gain, eta = transfer(row, ref, model, mode, p)
                ant = [(a, float(min(b))) for a, b in zip(z[:2], gain, strict=True)]
                scores = limits(v, parts, p, ant, series if direct else choices)
                label = f"wet{int(row['wet'])}-p{row['pitch']}-{mode}-{branch}"
                bucket[label] = dict(name=name, z=z, gain=gain, eta=eta, scores=scores)
    results = {}
    for layout, bucket in trials.items():
        options = series if layout.startswith("separate") else choices
        loss = np.array([b["scores"].max(axis=1) for b in bucket.values()])
        regret = (loss - loss.min(axis=1, keepdims=True)).max(axis=0)
        idx = int(regret.argmin())
        pick = options[idx]
        report = results[layout] = dict(
            parts=pick.tolist(), regret_dB=regret[idx], cases={}
        )
        for label, b in bucket.items():
            f = np.array(rows[b["name"]]["MHz"])
            t, gamma = response(f, b["z"], pick, p)
            rl = -20 * np.log10(abs(gamma))
            levels = (
                b["scores"][idx][:, None]
                + b["gain"].min(axis=1, keepdims=True)
                - b["gain"]
            )
            report["cases"][label] = dict(
                field=b["name"],
                eta=b["eta"].tolist(),
                rl_dB=rl[:2].tolist(),
                scan_rl_dB=rl[2:].tolist(),
                band_MHz=bandwidth(f[2:], rl[2:]),
                threshold_dBm=levels.tolist(),
                realized_dBi=(b["gain"] + 10 * np.log10(t[:2, None])).tolist(),
            )
    for key, report in results.items():
        paired = {}
        for label, row in report["cases"].items():
            for mode in ["series", "scaled"] if "direct" in label else ["direct"]:
                ref = results["board-171"]["cases"].get(label.replace("direct", mode))
                if ref:
                    diff = np.array(row["threshold_dBm"]) - np.array(
                        ref["threshold_dBm"]
                    )
                    paired.setdefault(label.split("-")[0], []).extend(diff.ravel())
        report["penalty_dB"] = {label: [min(d), max(d)] for label, d in paired.items()}
        print(key, report["parts"], report["penalty_dB"])
    evidence = dict(
        results=results,
        sources={str(f.relative_to(ROOT)): digest(f) for f in files},
        revision=REVISION,
    )
    (EM / "transfer.json").write_text(json.dumps(evidence, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
