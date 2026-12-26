"""Matched I1 short legs with independent geographic truth and controller maps."""

import argparse
import json
from pathlib import Path
from statistics import mean
from collections import Counter
from sysml_python import execution_session
from tools.boat_analysis.environment import reach
from . import integrated as sim, matched, gorge


def policy(config):
    """Read trial sensitivity allocations from SC-01 and draft from the loaded plant."""
    m = sim.science.science_model()

    def get(key):
        return m.eval("BlueDogScience::geographicTrial." + key)

    return dict(
        reach=1,
        reference=1,
        start=1800000000,
        valid_to=1800003600,
        draft=config["depth"] + max(config["span"], config["rudderSpan"]),
        motion=get("motionM"),
        clearance=get("clearanceM"),
        radius=get("horizontalM"),
        uncertainty=get("surveyErrorM"),
        offline=get("offlineStageM"),
        fall=get("fallMPerHour"),
        duration=get("durationS"),
        progress=get("progressMps"),
        watts=get("sailingW"),
        turn_wh=get("maneuverWh"),
        flow=[0, 0],
    )


def scenes(config):
    """Independent rectangles in ENU metres. These are adversarial fixtures, not surveyed sites."""
    p = policy(config)
    shoal = [24, -4, 32, 4, 0.12, 0]
    island = [22, -6, 32, 4, 0, 2]
    weed = [24, -4, 32, 4, 0, 3]
    shelf = [22, -6, 32, 6, p["draft"] + 0.15, 0]
    bank = [30, 16, 50, 48, 0, 2]
    closed = [22, -48, 30, 48, 0, 4]
    cases = {}
    for name, objects in dict(
        clear=[],
        bar=[shoal],
        island=[island, bank],
        weeds=[weed],
        falling=[shelf],
        upwind=[bank],
        crossing=[weed],
        blocked=[closed],
        unmapped=[shoal],
        stale=[shelf],
        navigation=[],
        adverse=[],
        gap=[shoal],
    ).items():
        cells = [400] * 3072
        for x, y, u, v, z, k in [] if name == "unmapped" else objects:
            for i in range((x + 32) // 2, (u + 32) // 2):
                for j in range((y + 48) // 2, (v + 48) // 2):
                    cells[reach.tile_index(i, j)] = (
                        0
                        if name == "gap"
                        else {2: reach.LAND, 3: reach.WEED, 4: reach.CLOSED}.get(
                            k, int(100 * z)
                        )
                    )
        package = reach.pack(cells, 1, 1, p["valid_to"])
        level = dict(
            reach=1,
            reference=1,
            observed=p["start"],
            expires=p["start"] + 600,
            stage=0,
            error=0.05,
        )
        if name == "stale":
            level.update(observed=p["start"] - 800, expires=p["start"] - 1)
        levels = [[0, level]]
        if name == "falling":
            levels.append([12000, level | dict(stage=-0.22, observed=p["start"] + 12)])
        cases[name] = dict(
            enabled=True,
            package=list(package),
            checksum=int.from_bytes(package[-4:], "little"),
            policy=p.copy(),
            levels=levels,
            truth=[[-32, -48, 96, 48, 4, 0], *objects],
            actual_stage=-0.18 if name in ("stale", "falling") else 0,
            actual_fall=p["fall"],
        )
    return cases | gorge.maps(cases["clear"])


@execution_session()
def run(out, n, workers, solar=False, cases=None):
    """Run all pilots in both modes, keeping failures and pairing by scene and seed."""
    out.mkdir(parents=True, exist_ok=False)
    loop = sim.loop
    binary = loop.build()
    pilots = matched.PILOTS
    extra = {}
    if solar:
        from . import beat, pv2, solar_mission

        model = sim.science.science_model()
        q = sim.candidate(array=pv2.design(model))
        variant, settings = solar_mission.tune(beat.settings(model), "long")
        for key, template in q[2].items():
            q[2][key] = solar_mission.fit_cartridges(dict(beat.corrections(template, settings))[variant], model, settings)
        extra = solar_mission.sources()
    else:
        q = sim.candidate()
    c = q[1]["config"]
    maps = scenes(c)
    if cases:
        from copy import deepcopy

        for name in gorge.STRESS:
            if name in cases:
                maps[name] = deepcopy(maps["Hatchery ENC"])
        maps = {key: maps[key] for key in cases}
    for name, trial in maps.items():
        src = name if name in ("crossing", "upwind", "navigation") else "clear"
        trial["policy"]["flow"] = sim.scene(q, src, 1)["scenario"]["current"][:2]
        if name.startswith("Hatchery"):
            case = name if name in gorge.STRESS else "Hatchery sets"
            trial["policy"]["flow"] = gorge.weather(case)["current"][:2]
        if name.startswith("Gorge"):
            trial["policy"]["flow"] = gorge.weather("Gorge breeze")["current"][:2]
        if name == "adverse":
            trial["policy"]["flow"][0] = 0.65
    loop.write(
        out / "inputs.json",
        dict(
            config=c,
            configuration="PV2" if solar else "I1",
            maps=maps,
            runtime=sim.science.REVISION,
            sources=extra
            | sim.fingerprints(
                Path(__file__).resolve(),
                Path(reach.__file__).resolve(),
                *gorge.sources(),
            ),
            binary=sim.hull_study.digest(loop.CRATE / binary),
            compiler=loop.invoke("rustc", "-Vv").decode(),
            hardwareAccepted=False,
            seeds=list(range(1, n + 1)),
            pilots=pilots,
            workers=workers,
            experiment="unreleased paired eastbound short legs, decision logged separately",
        ),
    )
    summary = {}
    for name, trial in maps.items():
        base = sim.scene(
            q, name if name in ("crossing", "upwind", "navigation") else "clear", 1
        )
        s = base["scenario"]
        if name.startswith("Hatchery"):
            case = name if name in gorge.STRESS else "Hatchery sets"
            s.update(gorge.weather(case), end=50)
            if name in gorge.STRESS:
                base["bins"] = 16
        if name.startswith("Gorge"):
            s.update(gorge.weather("Gorge breeze"), end=50)
        if name == "adverse":
            s["current"][0] = 0.65
        if name == "navigation":
            s["actor"] = None
        trial["policy"]["flow"] = s["current"][:2]
        rows = []
        admission = json.loads(
            loop.invoke(
                binary,
                "reach-release",
                data=json.dumps(
                    dict(schema=1, config=c, jobs=[base | dict(reach=trial)], workers=1)
                ).encode(),
            )
        )[0]
        all_jobs = [
            matched.arm(base, pilot, None, None)
            | dict(seed=seed, reach=trial | dict(enabled=enabled))
            for pilot in pilots
            for enabled in (False, True)
            for seed in range(1, n + 1)
        ]
        runs = iter(
            loop.execute(
                binary, dict(schema=1, config=c, jobs=all_jobs, workers=workers)
            )
        )
        for pilot in pilots:
            for enabled in (False, True):
                results = [next(runs) for _ in range(n)]
                assert [r["job"]["seed"] for r in results] == list(range(1, n + 1))
                group = []
                for r in results:
                    m = r["metrics"]
                    g = m["geography"]
                    a = g["truth"]
                    safe = not (
                        a["ground"]
                        or a["vegetation"]
                        or a["restricted"]
                        or m["collision"]
                        or m["entered_exclusion"]
                    )
                    row = matched.score(r)
                    group.append(
                        {
                            k: row[k]
                            for k in (
                                "seed",
                                "terminal",
                                "fault",
                                "collision",
                                "eligible",
                                "valid",
                                "seconds",
                                "wh",
                                "driveWh",
                                "solarWh",
                                "wingWh",
                                "tacks",
                            )
                        }
                        | dict(
                            safe=safe,
                            success=safe and m["terminal"] == "finish",
                            pilot=pilot,
                            enabled=enabled,
                            geo=g,
                            grossWh=m["used_wh"]
                            + m["integrated"]["solar_wh"]
                            - m["integrated"]["rejected_wh"],
                            belowClearance=a["min_ukc_m"] is not None
                            and a["min_ukc_m"] < trial["policy"]["clearance"],
                            trip=m["worm_health"]["reason"],
                            host=r["host"],
                        )
                    )
                rows.extend(group)
        loop.write(
            out / (name + ".json"),
            dict(base=base, rows=rows, admission=admission, policy=trial["policy"]),
        )
        summary[name] = []
        for enabled in (False, True):
            group = [r for r in rows if r["enabled"] == enabled]
            summary[name].append(
                dict(
                    n=len(group),
                    finished=sum(r["terminal"] == "finish" for r in group),
                    safeFinish=sum(r["success"] for r in group),
                    exposed=sum(not r["safe"] for r in group),
                    wh=mean(r["wh"] for r in group),
                    valid=sum(r["valid"] for r in group),
                    reasons=Counter(r["geo"]["reason"] for r in group),
                )
            )
        print(name, summary[name], flush=True)
        loop.write(out / "summary.json", summary)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("out", type=Path)
    a.add_argument("--cases", nargs="+", help="Restrict to named geographic fixtures")
    a.add_argument("--seeds", type=int, default=8)
    a.add_argument("--workers", type=int, default=4)
    a.add_argument(
        "--solar",
        action="store_true",
        help="Use the installed PV2 planetary and tuned sampling configuration",
    )
    args = a.parse_args()
    if not 1 <= args.seeds <= 128 or not 1 <= args.workers <= 32:
        a.error("invalid sample or worker count")
    run(args.out, args.seeds, args.workers, args.solar, args.cases)
