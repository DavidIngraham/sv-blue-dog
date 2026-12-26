# One or four 6030s for the W1F tunnel?

[Interactive simulation and measurement worksheet](Airflow.html) · [Workshop design](README.md) · [Controller](../firmware/README.md)

**For first readings, use the [short box](README.md#first-session).** The predictions below describe the longer tunnel with the shaped inlet, centred head and flush floor. The simplified mount raises the head 3.2 mm. The open box and short 6030 duct have no simulated uniformity guarantee.

**17 December 2026.** I would instrument one cassette first. Its likely use is low-speed development. If 5 m/s is essential at moderate RPM, I would reserve space for a four-fan outlet. The existing controller drives one ESC. Four copies of the fan cassette alone require about 1.4 kg of PETG and 92 hours of printing at the [current settings](slicing.json). The four-fan option needs a different support frame, electrical system, guards and fault handling.

## Operating points

These are conditional section means for a 200 mm square lane with inlet conditioning. Each row holds loaded mechanical RPM fixed. The bracket spans four propeller proxies crossed with three sets of assumed losses. It is a scenario range, with no assigned probabilities. Actual RPM at the stand's DShot ceiling of 240 is unknown. These calculations are independent of allowable prop speed and motor ratings.

| RPM per prop | One, m/s | Four, m/s | One / four total shaft W |
| ---: | ---: | ---: | ---: |
| 4,000 | 1.08 [0.75–1.76] | 2.61 [1.66–4.24] | 0.9 / 3.5 |
| 6,000 | 1.62 [1.12–2.64] | 3.91 [2.48–6.36] | 2.9 / 11.5 |
| 8,000 | 2.16 [1.50–3.53] | 5.23 [3.32–8.50] | 6.8 / 26.4 |
| 10,000 | 2.71 [1.87–4.42] | 6.54 [4.15–10.64] | 13.1 / 50.7 |
| 12,000 | 3.25 [2.25–5.31] | 7.86 [4.99–12.78] | 22.4 / 86.6 |
| 15,000 | 4.08 [2.82–6.66] | 9.84 [6.25–16.03] | 43.2 / 167 |
| 18,000 | 4.91 [3.39–8.02] | 11.84 [7.52–19.30] | 74 / 286 |

At 40 W total mechanical input the central cases give 3.97 and 6.02 m/s. Four propellers give 1.37–1.55 times the speed at this power across paired assumptions. At 10,000 RPM each they give 2.21–2.56 times the speed, drawing much more power. The 5 m/s point is about 18,300 RPM and 78 W for one, versus 7,660 RPM each and 23 W combined for four. At 10 m/s four need roughly 15,200 RPM each and 175 W. Electrical input will be higher. Heating, torque margin, low-speed starting and supply sag could rule out these points.

## Inputs and calculation

The fixture is a workshop proposal outside the installed boat model. I used the [Rev F profile export](../../../vessel/sensors/wind/analysis/down/firmware_inputs.py) to check the source configuration and [wind requirements](../../../../models/vehicle/requirements/wind.sysml) for context. Stand dimensions and guard geometry come from the workshop design and [mesh checks](geometry.json). No measured performance credit transfers to the boat.

- **Fan curve.** [Tyto Robotics](https://www.tytorobotics.com/blogs/articles/how-to-increase-drone-flight-time-and-lift-capacity) reports a Gemfan 6030 static point of 1.9 N and 0.0184 N·m at 1,300 rad/s. I scaled the [APC 6×3 racing profile](https://www.apcprop.com/files/PER3_6x3R-RH.dat) to that point using air density 1.2 kg/m³. With no further adjustment the second point at 1,783 rad/s gives 3.60 N and 0.0339 N·m versus 3.8 N and 0.035 N·m reported. The 5.3% thrust and 3.0% torque differences check static scaling only. The bracket also includes the unscaled racing profile, [6×3](https://www.apcprop.com/files/PER3_6x3.dat) and [6×3F](https://www.apcprop.com/files/PER3_6x3F.dat). [APC describes the curves as calculations](https://www.apcprop.com/performance-data-new/). Blade shape, count and stiffness on the actual props remain unknown.
- **Flow balance.** For lane speed U each of N parallel cassettes passes 0.04 U / N m³/s. At 5 m/s a single cassette needs 8.41 m/s through the 174 mm bore before correcting for grille blockage. Four each need only 2.10 m/s. The pressure penalty of the local restrictions scales with that velocity squared. Parallel fans share pressure. In the four-fan case a sudden expansion behind the existing buffer feeds a 440 × 440 × 300 mm box with four outlets at 220 mm pitch on a common backplate.
- **Propeller loading.** I mapped free-stream advance ratio J to disk inflow ratio (J + √(J² + 8 Ct/π)) / 2 by ideal momentum theory. Disk flow includes estimated reverse flow through the annulus between the 152.4 mm prop and 174 mm bore, Cd × annulus area × √(2 Δp/ρ). I balanced retained thrust per swept area against total loss by a scalar root solve, interpolating Ct and Cp over disk inflow and RPM. Power is N Cp ρ n³ D⁵ with n in revolutions per second. Below open-air static disk flow I hold Ct and Cp at static values. The central four-fan case at 10,000 RPM needs a disk ratio of 0.19 versus 0.21 at static. This extrapolation cannot predict stalled blades, backflow instability or unequal loading.
- **Loss assumptions.** All K values below multiply local dynamic pressure. Each guard uses a trial loss multiplier times (1 − open fraction) / open fraction², with open fraction 0.6762. A separate unit coefficient covers exit kinetic energy. The lane allowance pools duct, entrance, sensor and contraction losses. The inlet honeycomb and screens add an assumed K of 3.2 at a quarter of lane speed, or 0.20 on lane speed. Real grille loss, tip flow and pressure retention need measurement. The scenarios are intentionally broad.

| Assumption | Favourable | Middle | Lossy |
| --- | ---: | ---: | ---: |
| Fraction of disk thrust pressure retained | .95 | .70 | .45 |
| Annular return Cd | .30 | .50 | .70 |
| Guard multiplier, each | .55 | 1 | 1.65 |
| Bridge K, bore speed | .20 | .38 | .65 |
| Mouth K, bore speed | .10 | .25 | .50 |
| Lane K before conditioning | .15 | .30 | .55 |
| Additional four-way mixing K, lane speed | .63 | .80 | 1.25 |

At 10,000 RPM removing the assumed inlet conditioning changes 2.71 to 2.73 m/s for one and 6.54 to 6.92 for four. Keep both safety grilles. Varying only plenum K from 0.30 to 1.25 changes four-fan speed from 7.62 to 5.86 m/s. The 0.30 case would require a better pressure recovery arrangement than the sudden expansion. It is a sensitivity test.

## Spatial uniformity, separate from turbulence

A [3D finite-volume potential solve](../analysis/air_field.py) covers the inlet, cubic contraction, straight lane, buffer and optional box. The inlet has uniform potential, walls have zero normal velocity, and annular suction is prescribed over each outlet excluding a 42 mm hub. The domain mirrors across the horizontal centre plane. The 5 mm mesh uses 406,632 and 638,952 cells in the half domains. I checked flux closure, symmetry, linear residuals below 10⁻⁸ and a second 10 mm mesh. Peak spatial deviation changed by less than 0.002 percentage points and peak tilt by less than 0.01° between these meshes.

I sampled the centre and eight locations at combinations of −40, 0 and +40 mm horizontally and vertically, 200 mm after the contraction and 400 mm before the single outlet. The metric is the maximum absolute deviation in axial velocity from the nine-point mean, divided by that mean. Tilt is the maximum angle of the computed vector away from axial. Values below 0.01% indicate small geometric effects in an idealized model.

| Case | Peak deviation | Peak tilt |
| --- | ---: | ---: |
| One, symmetric | 0.004% | 0.003° |
| Four, symmetric | 0.004% | 0.003° |
| One, left and right halves at 80% and 120% extraction | 0.025% | 0.023° |
| Four, left and right banks at 80% and 120% | 0.004% | 0.004° |
| One, side seam admitting 1% of total flow 50 mm before the probe | 0.21% | 0.32° |
| One, smooth 3 mm inward wall bow over 200 mm | 0.19% | 0.55° |

The seam supplies prescribed flux. The wall bow uses a linearized normal velocity on the nominal wall. To test inlet sensitivity independently, I imposed a left-to-right variation in total pressure loss based on inlet dynamic pressure, transported without mixing. The ideal 4:1 contraction reduces the inlet dynamic-pressure scale to 1/16 of the lane value. Adding ±0.25 K gives about 0.78% peak deviation for either outlet and up to 0.99% with the seam. At ±0.75 K the result is 2.36% for either outlet and up to 2.55% with the seam. These are illustrative stress cases. A ±2% target is worth measuring, but the model cannot certify it.

The flow map describes an **empty test section**. The pressure calculation includes a lumped allowance for the head. The spatial solve excludes its wakes, boundary layers, recirculation, blade swirl, tunnel vibration, temporal fluctuations and acoustic interference. A sharp expansion can separate. The solver has no mechanism to predict that separation or its unsteadiness. It also cannot quantify the difference between the reference sensor's local velocity and W1F's.

## Low-speed bypass

For the [convertible single-fan build](README.md#three-configurations-from-one-lane) I would aim for **0.4–0.5 m/s first**, then try 0.25 m/s. The open side windows alone are insufficient for deep throttling. A removable four-hole plate makes air from the room take the shorter route to the fan. A 100 mm spacer reduces the influence of uneven suction at the holes.

| Loaded RPM | Normal | Windows fully open, no plate | Plate, 60 mm | Plate, 90 mm | Plate, 120 mm |
|---:|---:|---:|---:|---:|---:|
| 4,000 | 1.08 | 0.66 | 0.24 | 0.19 | 0.16 |
| 6,000 | 1.62 | 0.99 | 0.35 | 0.29 | 0.24 |
| 8,000 | 2.16 | 1.32 | 0.47 | 0.38 | 0.32 |

All entries are estimated lane means in m/s. Each opening is the clear length **on each side**, 140 mm high. RPM is a scenario input. The controller provides no RPM feedback. At 6,000 RPM with plate and full bypass, the 0.24 estimate spans **0.12–0.50** across fan, loss and discharge assumptions. The plate with 0 or 30 mm openings puts the central fan model below its static data boundary. I excluded these points from the table. Start fully open, keep the existing command limit and establish stable operation independently.

### How even is the slow flow?

I used two workshop screens at nine points spanning the central 80 × 80 mm. Each axial speed must be within 2% of the nine-point mean. I chose a 1° maximum flow angle to leave room for head and indexing errors. Both apply to steady empty-lane flow. The second screen sets the low limit in the following cases.

| Assumed residual crossflow at head | Minimum mean with balanced holes | With left/right extraction at 90/110% |
|---:|---:|---:|
| 2 mm/s | 0.12 m/s | 0.12 m/s |
| 5 mm/s | 0.29 m/s | 0.31 m/s |
| 10 mm/s | 0.58 m/s | 0.62 m/s |
| 20 mm/s | 1.16 m/s | 1.23 m/s |

These thresholds describe the field needed **if that speed can be produced**. At 5 mm/s residual and 10% imbalance, 0.25 m/s gives 0.88% peak speed deviation and 1.22° maximum angle. At 0.40 m/s these fall to 0.86% and 0.79°. Removing the spacer raises the 0.31 floor to 0.44 m/s. With the spacer, the earlier seam leak raises it to 0.46 and the wall bow to 0.73 in separate adverse orientations. At 0.25 m/s a 1° budget permits just 4.36 mm/s of transverse velocity in total.

### Calculation and limits

The [bypass calculation](../analysis/bypass.py) solves two parallel paths at common buffer depression. For each path, flow equals effective area times the square root of twice the depression divided by air density. The side path uses both clear areas times a discharge coefficient. The lane uses its area divided by the square root of total resistance. I added the squared ratio of lane area to effective hole area to the conditioned lane losses. Without a plate, open vents assume one kinetic head lost to mixing. The sealed normal configuration retains the original straight duct model. These are separate mixing assumptions, so avoid interpolating across the first crack of a cover. I used 0.62 for each discharge coefficient and varied each independently between 0.50 and 0.75. The summed effective area determines the equivalent resistance seen by the existing fan solver.

For shape, I superimposed the upstream potential disturbance of four square outlets on the existing 5 mm grid solution. Each transverse cosine mode decays exponentially with upstream distance times its wave number. Doubling the series cutoff from 6 to 12 changed sampled velocities by less than 1e-8 of mean speed. I imposed both signs of a ±0.25 inlet loss gradient and an additional pressure variation equal to the residual crossflow dynamic pressure, plus transverse velocity in the adverse direction. The residual is specified **at the head**. There is no measured transfer from a room draft or window mismatch to these disturbances. Hole imbalance is an independent stress case. This calculation cannot resolve interacting side jets, fan stall, thermal plumes, boundary layers, turbulence or loaded-head wakes. No still-air speed is inferred from closing the box.

### Verify the low end

Map the normal configuration first. Then use equal windows and repeat the centre and reverse traverse at each setting. Measure axial spread, flow angle and time variation separately. The [Calypso Mini](https://www.calypsoinstruments.com/web/content/68779) has a 1 m/s threshold. Below that, use a suitable independent low-speed probe with uncertainty small enough to resolve the screens. A 2% variation at 0.4 m/s is only 0.008 m/s. Without that reference, use the tunnel for repeatability and an indoor timed carriage for a separate speed check. Neither W1F alone nor the sealed box establishes tunnel uniformity.

## First measurements

1. Follow the [controller and motor safety procedure](../firmware/README.md). Use both grilles, independent shielding and a physical disconnect. Keep the existing command ceiling. At each verified stable setting record actual loaded RPM, current, supply voltage and centre speed. A pressure tap and differential gauge across the cassette would help separate fan performance from duct loss.
2. Target 2 m/s first, then check whether any verified operating point reaches 5 m/s. Traverse at equal averaging times and orientation. Repeat the centre at the end and reverse the traverse. Isolate power and wait for zero motion before moving the fixture. Use the interactive worksheet to compute the peak deviation. Add inlet conditioning or reseal the walls if the field changes with position. A fast probe is needed to quantify turbulence.
3. If speed falls short despite a good map, evaluate the larger outlet. A four-cassette build needs verification of current sharing, motor start and loss of one fan, recirculation through an idle fan, physical cutoff and containment. No second configuration has been fabricated.

## Reproduce

Run from the project root with the pinned OpenSysML installation. The speed study downloads three APC data files into build/analysis/flowstand/air on first use and checks their SHA-256 hashes. The field solve and benchmark write fields.json, plane arrays and study.json with source fingerprints. The report is self-contained. The browser check uses installed Chrome.

~~~sh
uv run --no-sync python -m projects.vessel.sensors.wind.analysis.down.firmware_inputs
uv run --no-sync --with pyamg==5.3.0 python -m projects.test_equipment.flow_stand.analysis.air_field
uv run --no-sync --with pyamg==5.3.0 python -m projects.test_equipment.flow_stand.analysis.bypass
uv run --no-sync --with pyamg==5.3.0 python -m projects.test_equipment.flow_stand.analysis.airflow
uv run --no-sync --with pyamg==5.3.0 python -m projects.test_equipment.flow_stand.analysis.air_report
uv run --no-sync --with pyamg==5.3.0 --with playwright==1.55.0 python -m projects.test_equipment.flow_stand.analysis.check_airflow
~~~
