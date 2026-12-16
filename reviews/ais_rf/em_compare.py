"""Retune NEC2C counterpoise cases using the two measured-magnitude fit branches.

Report differences from the corresponding F2 case. The series correction and
impedance scaling below are competing hypotheses for transporting an evaluation
board fit to a different counterpoise, not measured HA.10.A efficiencies.
"""

import json
import numpy as np
from .folded import ref_fit, folded, limits, candidates, response
from .em_grid import DIR, Sample, LENGTHS
from .mast import read_inputs
from .prepare import digest, HERE, ROOT, REVISION


def equivalent(row, ref, base, transport):
    """Return impedance, vertical pattern and efficiency under one fit hypothesis."""
    z = complex(*row["ohm"])
    rr = z.real * row["mean_gain"]
    copper = row["loss_ohm"]
    angular = np.array(row["vertical_dBi"]) - 10 * np.log10(row["mean_gain"])
    if transport == "direct":
        result = complex(rr + copper, z.imag)
    else:
        ref_z = complex(*ref["ohm"])
        ref_rr = ref_z.real * ref["mean_gain"]
        ratio = 1.0 if transport == "series" else base.imag / ref_z.imag
        residual = base.real - ratio * (ref_rr + ref["loss_ohm"])
        if not (residual > 0 and ratio > 0):
            raise ValueError("Non-passive calibration")
        rr *= ratio
        result = complex(
            rr + residual + ratio * copper, base.imag + ratio * (z.imag - ref_z.imag)
        )
    eta = rr / result.real
    return result, angular + 10 * np.log10(eta), eta


def evaluate(g, case, v, parts, p, model, method, choices):
    """Retune for the weaker AIS channel and return both channels at one setting."""
    raw = g[case.key]
    ref = g[Sample(160.1, "reference", case.step).key]
    ant = [
        equivalent(row, other, folded(f, model, p[5]), method)
        for f, row, other in zip(v[:2], raw, ref, strict=True)
    ]
    scores = limits(v, parts, p, [(z, float(min(a))) for z, a, _ in ant], choices)
    idx = int(np.argmin(scores.max(axis=1)))
    pick = choices[idx]
    result = []
    for f, (z, pattern, eta), level, r in zip(
        v[:2], ant, scores[idx], raw, strict=True
    ):
        t, gamma = response(f, z, pick, p)
        result.append(
            dict(
                ohm=[z.real, z.imag],
                efficiency=eta,
                rl_dB=-20 * np.log10(abs(gamma)),
                threshold_dBm=level,
                realized_dBi=(pattern + 10 * np.log10(t)).tolist(),
                current_ratio=r["current_ratio"],
            )
        )
    return dict(setting=pick.tolist(), channels=result, trial_scores=scores)


def common_setting(results, choices, single):
    """Select one BOM per board by minimizing worst regret across installed cases.

    For each paired scenario compare both designs on the same azimuth and channel.
    Free space and the harness-only diagnostic are held out of part selection.
    """
    common = {}
    for key in next(iter(results.values())):
        options = single if key.startswith("separate") else choices
        regret = np.zeros(len(options))
        for label, b in results.items():
            if "-installed-" in label:
                worst = b[key]["trial_scores"].max(axis=1)
                regret = np.maximum(regret, worst - worst.min())
        idx = int(regret.argmin())
        common[key] = dict(setting=options[idx].tolist(), regret=regret[idx])
        for b in results.values():
            row = b[key]
            levels = row.pop("trial_scores")[idx]
            row["fixed_dBm"] = []
            for ch, level in zip(row["channels"], levels, strict=True):
                gain = np.array(ch["realized_dBi"])
                row["fixed_dBm"].append((level + gain.min() - gain).tolist())
    for key, fit in common.items():
        for scene in ["installed", "free", "cable"]:
            delta = np.array(
                [
                    np.array(b[key]["fixed_dBm"])
                    - np.array(b["board-171"]["fixed_dBm"])
                    for label, b in results.items()
                    if "-" + scene + "-" in label
                ]
            )
            fit[scene] = [delta.min(), delta.max()]
        fit["passes_dB"] = [tol for tol in (0.5, 1, 2) if fit["installed"][1] <= tol]
    return common


def main():
    """Regenerate the differential table and record the full candidate search."""
    v, parts, _, p = read_inputs()
    path = DIR / "results.json"
    report = json.loads(path.read_text())
    assert report["revision"] == REVISION and report["MHz"] == v[:2]
    for file, sha in report["inputs"].items():
        if digest(ROOT / file) != sha:
            raise ValueError(file)
    g = report["cases"]
    error = max(abs(10 * np.log10(r["mean_gain"])) for rows in g.values() for r in rows)
    if error > 0.5:
        raise ValueError(f"PEC energy balance error {error:.3f} dB")
    fits, rms = ref_fit()
    choices = candidates(True)
    # Permit shorter inductances when a 400 mm separate strip is connected.
    single = np.unique(choices[:, 1:], axis=0)
    single = np.vstack(
        [np.column_stack((np.zeros(len(single)), single)), candidates(False)]
    )
    results = {}
    for step in [7, 10]:
        for scene in ["installed", "free", "cable"]:
            for mode in ["series", "scaled"]:
                for branch, model in enumerate(fits):
                    label = f"{step}-{scene}-{mode}-{branch}"
                    bucket = results[label] = {}
                    for length in LENGTHS:
                        for kind in (
                            ["board"]
                            if length >= 171
                            else ["board", "foil", "wire", "separate"]
                        ):
                            case = Sample(length, kind, step, scene)
                            direct = kind == "separate"
                            row = evaluate(
                                g,
                                case,
                                v,
                                parts,
                                p,
                                model,
                                "direct" if direct else mode,
                                single if direct else choices,
                            )
                            bucket[f"{kind}-{length}"] = row
                            control = bucket.get("board-171")
                            if control:
                                row["penalty_dB"] = [
                                    a["threshold_dBm"] - b["threshold_dBm"]
                                    for a, b in zip(
                                        row["channels"], control["channels"]
                                    )
                                ]
                    bucket["board-214"]["penalty_dB"] = [
                        a["threshold_dBm"] - b["threshold_dBm"]
                        for a, b in zip(
                            bucket["board-214"]["channels"],
                            bucket["board-171"]["channels"],
                        )
                    ]
    summary = {}
    for key in next(iter(results.values())):
        summary[key] = {}
        for scene in ["installed", "free", "cable"]:
            penalties = [
                e
                for label, b in results.items()
                if scene in label
                for e in b[key]["penalty_dB"]
            ]
            summary[key][scene] = [min(penalties), max(penalties)]
        print(
            key, " ".join(f"{lo:+.2f}..{hi:+.2f}" for lo, hi in summary[key].values())
        )
    fixed = common_setting(results, choices, single)
    output = dict(
        fixed=fixed,
        revision=REVISION,
        inputs={
            str(f.relative_to(ROOT)): digest(f)
            for f in [
                path,
                HERE / "em_compare.py",
                HERE / "folded.py",
                HERE / "simulate.py",
            ]
        },
        reference_rmse_dB=rms,
        energy_error_dB=error,
        summary=summary,
        results=results,
    )
    (DIR / "comparison.json").write_text(json.dumps(output, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
