# How much does a wider boat help?

This is a numerical design comparison for the scheduled SC-01 lab. I kept the 1.32 m installation as an experimental control. The new limit is **1.20 m overall**. No compact derivative has a released drawing, a calibrated hydrodynamic model or permission to depart.

## What limits the turn?

I paired six 80 m Swell departures, stopping on the first terminal event or at 60 s. Each launch used the same temporary restraint, balance and predictive pilot through jibes. The two wind columns show the number of arrivals and the sum of eastward displacement in metres, including drift and time on the carriage. The backup case uses the corrected W1G and a second noisy head. The reference supplies ideal apparent wind at the rig.

| Physical intervention on the original hull | Backup | Reference |
| --- | ---: | ---: |
| Neither | 1 / 174.5 | 0 / 108.6 |
| Full blade, no ventilation | 1 / 189.0 | 0 / 215.8 |
| Instant angle response | 0 / 197.6 | 0 / 153.0 |
| Both | 5 / 389.0 | 2 / 283.9 |

I forced full immersion and removed the rudder ventilation penalty together, keeping local water velocity. In the other intervention the shafts reached each permitted command immediately. The motor model remained active as a shadow load. Its energy and any tracking faults have no hardware interpretation in that intervention. One instant-only backup run ended on a servo fault. The combination identifies a timing interaction worth testing. It cannot establish a physical upper bound. A change in sensing alters commands and the subsequent encounter with each wave.

## What changed on the compact hull?

I used the [compact study](../../models/configurations/gorge-waves.sysml) and the installed 960 mm wing. I shortened the hull, moved the stock from 520 to 460 mm aft of the origin and kept the [full R1 swept radius](../../projects/simulation/src/river/underbody.rs) of 138.741 mm. That leaves 1.259 mm inside the stern plane before tolerance. The two steering cases have the same 0.022 m² area and spans of 200 and 280 mm. The longer blade assumes unchanged mass and a shorter chord. Check bearings, stock loads, guard, hatch access and production clearances separately.

For each beam I transferred the change in shell and steering drive mass moments to the installed ledger. I held the other component masses and positions fixed, including the panel mass distribution. The [free-trim solution](../../projects/vessel/assembly/analysis/righting.py) supplies initial pitch and waterline. The pilot's nominal roll stiffness scales with the small-angle righting moment relative to the same calculation on the parent. Damping, drag coefficients, motor parameters, head and roll observer calibration remain estimates inherited from the parent.

The swell plant integrates each new loft using 3 mm volume samples grouped into symmetric cells. Their upright displacement differed from the installed mass at the predicted trim by less than 10 g. No buoyancy credit was taken for the rudder or stock. The original CAD cells remain exclusive to the reference installation in this comparison. The inherited underwater clearance proxy is unsuitable for approving a new installation. One new realization at each site repeats the development comparison. The same sites and weather definitions make this a sensitivity check.

## How does power change the decision?

The [host pilot](../../libraries/autonomy/src/stability.rs) evaluates power before scoring each angle pair. It reserves drive idle and an assumed 0.35 W holding increment. Full-rate movement adds 3 W at the wing and 2.25 W at the helm. Shortening a correction can free power for both shafts. The planning limits are 5 W for the first 100 ms and 1.65 W averaged over a held 600 ms plan. The controller replans every 100 ms. The average is a forecast for each plan, with no guarantee of a rolling limit on measured current. The integrated plant charges actual simulated drive work. Limits on measured voltage and current remain separate.

Available energy excludes the pack reserve, outward and return route commitments and assisted pickup. The pilot budgets hotel loads for the horizon with no solar credit. Prediction in the constrained case also covers quiet straight sailing. Only clear, eligible sail and jibe commands may change. Avoidance, boundary action, stale inputs and manual control retain their own authority.

## What did the 336 departures show?

These are the power-constrained results. Each row combines six sites and two draws per site. Roll is the mean of the twelve root-mean-square roll angles in degrees. Drive watts are measured in the simulator. Energy counts use the six-string layout. The comparison retains alternatives that trade off arrivals, eastward displacement, roll, mass and energy coverage. No candidate met the deployment target.

| Beam / span (mm) | Mass (kg) | Arrivals / 12 | East (m) | Roll (°) | Drive (W) | Two-week starts / 1,083 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 380 / 200 | 25.38 | 0 | 285 | 19.9 | 0.80 | No fit |
| 380 / 280 | 25.38 | 1 | 345 | 19.0 | 0.77 | No fit |
| 405 / 200 | 25.47 | 1 | 310 | 17.8 | 0.79 | 628 |
| 405 / 280 | 25.47 | 1 | 347 | 19.3 | 0.76 | 629 |
| 430 / 200 | 25.56 | 1 | 297 | 18.9 | 0.81 | 639 |
| 430 / 280 | 25.56 | 2 | 326 | 18.8 | 0.78 | 639 |
| 455 / 200 | 25.66 | 1 | 327 | 17.4 | 0.78 | 642 |
| 455 / 280 | 25.66 | 1 | 311 | 18.4 | 0.82 | 642 |
| 480 / 200 | 25.75 | 1 | 294 | 16.6 | 0.76 | 644 |
| 480 / 280 | 25.75 | 0 | 403 | 18.4 | 0.83 | 644 |
| 505 / 200 | 25.85 | 2 | 323 | 16.5 | 0.78 | 647 |
| 505 / 280 | 25.85 | 1 | 414 | 16.6 | 0.78 | 647 |
| 530 / 200 | 25.94 | 1 | 411 | 15.7 | 0.76 | 652 |
| 530 / 280 | 25.94 | 1 | 451 | 16.0 | 0.77 | 652 |

The 505 / 200 boat finished at Memaloose on the first draw and Lyle on the second. The 430 / 280 boat finished at Memaloose twice. The 530 / 280 boat traveled farthest in aggregate, with six timeouts and one arrival. Its 20 degree righting arm was 33.4 mm, compared with 11.6 mm at 380 mm beam. The extra stiffness helps with heel. It does not buy back the shorter steering lever.

Across all 168 matched pairs the constrained pilot reduced pooled drive demand from 1.32 to 0.79 W. It shortened 30,615 of 65,304 selected corrections. Without the budget the pilot finished 15 times, versus 14 with it. Servo stops fell from 29 to 13 while domain stops rose from 25 to 44 and failed turns from 36 to 49. Four constrained runs stopped on stale input and 44 ran to the time limit. The constrained pilot averaged lower power on trajectories with different durations and failures. The whole-run peak sampled every 100 ms was 5.83 W in both cases, with no pack trips. No sample with the constrained forecast active exceeded 5 W. Instantaneous samples cannot verify a power average or resolve short transients.

I would compare the 505 / 200 and 530 / 280 boats with measured rudder loads, then test whether allowing brief simultaneous corrections during a turn improves arrivals within a longer energy budget. I would keep the 430 / 280 case as the lighter control. All are experimental.

## What does the solar screen include?

The [search](compact.py) moved six mirrored PV2 pairs together to maximize the tightest gross edge margin on a 5 mm grid. I then moved individual pairs as far outboard as the 6 mm edge allowance permitted. The centers of the two lanes lie 90 mm aft of the origin. The 380 mm beam cannot accommodate this layout. I retained its motion results as a control. The solar model uses 16 by 4 rays per cell, equal tack exposure, the 960 mm wing and the same 26,304 hourly records. It includes shade, bypass steps, conversion, charger losses and 20 W clipping. Wave attitude and deck spray are absent from the light model.

Six strings connect adjacent sections in series. This fits the count of protected inputs on PD1. Wiring, isolation and open-circuit voltage over temperature still need verification. Twelve independent strings require a combiner change. The eight-input control disconnects the end pairs. The hot sensitivity reduces cell voltage. The idle sensitivity assumes the enabled floor only in hours without visits.

I used total simulated drive Wh divided by elapsed hours for each configuration, including aborted starts. I replaced the 1 W drive allocation only during the four modeled trips and retained it between trips. Both auxiliary sensors add 0.11 W continuously. The calculation protects recovery for at least the original demand and charges each hour before sunlight. These brief departures may understate long-duration holding or maneuver work. The assumed 40 m out-and-back with dwell takes 965 s against a 900 s exercise limit. An energy pass does not deliver a valid visit. The deployment target requires at least 975 of 1,083 overlapping starts. The separate science target requires 54 of 56 valid windows with no consecutive misses.

## Reproduction

Use a prepared checkout with the pinned OpenSysML runtime and the published Fleet bundle. From the repository root, set `FLEET` to that bundle and `OUT` to `build/analysis/codesign/loft`. Place the release WASM for the river binary at `$OUT/candidate.wasm`. The commands below use Bash syntax. Each numbered shard reads immutable inputs and writes a different file.

```sh
uv run python -m studies.steering.compact prepare "$FLEET"
uv run python -m studies.steering.compact solar
node studies/steering/compact-check.mjs "$FLEET" "$OUT"
node studies/steering/stability.mjs "$FLEET" limits "$OUT/candidate.wasm" > "$OUT/limits.json"
for draw in 0 71; do
  for site in 0 1 2 3 4 5; do
    node studies/steering/stability.mjs "$FLEET" compact "$OUT/candidate.wasm" "$OUT/grid.json" "$site,6,$draw" > "$OUT/grid-$draw-$site.json"
  done
done
uv run python -m studies.steering.compact score
```

The [trial archive](compact.json.gz) contains the run rows, geometry, configuration, source fingerprints, checksums and scores. The weather replay can be regenerated from the fingerprinted archive. These are virtual comparisons only.
