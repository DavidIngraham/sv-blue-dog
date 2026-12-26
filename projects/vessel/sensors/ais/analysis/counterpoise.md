# How short can the AIS return conductor be?

**Exploratory IC-01 comparison, 13 December 2026.** The comparison starts with the [F2 prototype](../cad/folded/README.md). The screen asks whether a shorter board needs more incident signal for the same receiver threshold. The proposed 1 dB limit is a study target. It has no mission acceptance status.

## Which layout would I build?

I would prototype **[F3 at 150 Ã— 24 mm](../cad/foil/README.md)** with CP1 open, alongside the existing 171 mm F2. F3 saves 12.3% of board area. The foil adds almost 64 mm of installed length and changes the largest predicted penalty by only 0.02 dB. The relative mesh shift is larger than that. The ground tab lets me test a tail later without changing the board.

![Installed openEMS comparison, dry and wet](installed.png)

| Candidate | Largest dry penalty | Largest wet penalty | Screening result |
| --- | ---: | ---: | --- |
| F1, 214 mm | âˆ’1.17 dB | âˆ’0.96 dB | More board area, better predicted reception |
| F2, 171 mm | 0 | 0 | Reference |
| F3, 150 mm, no foil | 0.65 dB | 0.66 dB | Meets 1 and 2 dB targets |
| F3 with foil | 0.64 dB | 0.63 dB | Meets 1 and 2 dB targets |
| 130 mm, foil | 1.08 dB | 1.17 dB | Meets 2 dB only |
| 130 mm, wire | 1.16 dB | 1.17 dB | Meets 2 dB only |
| 100 mm, foil, no cans | 1.86 dB | 1.92 dB | Meets 2 dB only, no space for both covers in this arrangement |
| 100 mm plus separate 400 mm radiator | âˆ’10.92 dB | âˆ’9.75 dB | Meets all three on this model, requires about 500 mm of installation length |

No shorter folded design with both covers cleared 0.5 dB. The 130 mm foil case without covers reached 0.91 dB on a single grid after retuning. I would keep the cover option until the converter and radio tests are complete. The separate conductor is the leading option for reception where the wing can carry it. It uses idealized wire geometry and avoids the fitted spring loss, so its margin is especially uncertain. The 80 and 110 mm folded variants missed the 1 dB target in the wire screen. I did not take them into the wing solver. These discrete trials do not establish a physical minimum length.

## How much confidence should I put in a fraction of a decibel?

The [installed results](installed.json) cover 37 openEMS runs plus three dipole controls. Each comparison pairs both AIS frequencies, 24 horizontal bearings, each available grid and the same reference fit. I selected one network for each layout to minimize the largest threshold penalty relative to tuning each environment separately. F1 and the cover-removal diagnostics use a single grid. The dry F3 foil case without covers lacks a wet counterpart. The 100 mm folded case represents a bare layout concept. The shielded comparisons use the two grounded cover envelopes and do not simulate seams or shielding attenuation.

The dipole produced 2.21â€“2.23 dBi against 2.15 dBi expected and 99.76â€“99.84% radiated power relative to accepted power. As transverse spacing fell from 12 to 6 mm the first-channel input moved from about 107 + j95 to 93 + j74 Î©. The thin-wire feed impedance has **not converged**. In the wing runs, changing the local geometry pitch from 4 to 3 mm moved F3 thresholds by up to 0.40 dB and the paired difference from F2 by 0.11 dB. Grid snapping also changes the leg spacing and foil width. The small differential change supports choosing a test article. It cannot establish sub-decibel physical accuracy.

The openEMS reference uses the 160.1 Ã— 80.6 mm evaluation board and a folded conductor envelope. It cannot resolve individual spring turns. The reference port correction is calibrated to the [Taoglas curve](https://cdn.taoglas.com/datasheets/HA.10.A.pdf#page=6). Reapplying the nominal series inductors to either fitted branch reproduces the sampled curve to 0.58 dB RMS. This is calibration on the same data. Phase, installed gain and efficiency need independent measurements. The input resistance left after radiation and dielectric losses is assigned to effective loss. A different partition can materially change the absolute sensitivity.

For F3 without foil, estimated radiation efficiency spans 2.9â€“9.1% dry and 2.1â€“3.3% wet. Realized vertical horizon gain spans âˆ’19.2 to âˆ’7.6 dBi dry and âˆ’17.1 to âˆ’13.9 dBi wet. The range over bearings matters. The wet shell reduces peaks and changes nulls. The calculated incident thresholds span âˆ’103.5 to âˆ’92.1 dBm dry and âˆ’97.8 to âˆ’94.8 dBm wet across both channels. These are link estimates for the assumed receiver noise and decoding requirements. Do not use them as measured receiver specifications.

### Tuning and interference

The F3 starting fit is **75 nH then 390 nH in series, 470 nH shunt**. Dry return loss ranges from 6.3 to 9.8 dB and wet from 3.6 to 9.7 dB. No sampled 10 dB bandwidth covers 162 MHz for this fit. Even optimizing exclusively for the poorest return loss across the hypotheses achieves only 4.19 dB in the 6,327 available combinations. If the measured match remains poor, fit to actual complex impedance before deciding whether an additional matching site is worth the area.

With nominal F2 as the reference, 4,096 independent uniform perturbations of the three F3 values give a 95th percentile worst paired penalty of 0.89 dB at Â±2% and 1.32 dB at Â±5%. Use 2% parts for the trial where available and measure the fitted network. These trials hold Q, self-resonance, solder parasitics, F2 values and antenna geometry fixed. The wire and field fits imply different component values. Only the installed field trial values appear in the F3 BOM.

In the F3 wire screen the maximum cable current was 44â€“45% of the feed current, the passive spar proxy 15â€“16% and the communications conductor about 0.08%. These are current ratios at AIS frequencies. They cannot predict LTE or ExpressLRS transmitter isolation, intermodulation or packet loss. The 266 mm spacing remains a placement hypothesis. Verify coexistence with the final cable and shielding.

## Bench and installed validation

1. Build F2 and F3 with identical receiver parts. Record photographs, spring geometry, component lot, cable length, wing material, coating and moisture state. Check supply current, crystal operation and both conducted receiver paths before comparing antennas.
2. Leave L9 open. Calibrate a vector network analyzer to the antenna-side land with a de-embedded short fixture. Check calibration with a known termination. Sweep 150â€“180 MHz and save complex impedance at 161.975 and 162.025 MHz. Repeat after reseating the fixture and changing the cable choke to expose common-mode effects. Repeat in the wing dry, damp, coated and rotated, with CP1 open and extended.
3. Use the [measured impedance command](../cad/folded/README.md#repeat-and-tune-on-the-wing) with the F2 topology for F3. Populate the best measured candidates, isolate the downstream load when measuring matched return loss, then reconnect it and check decoding. Freeze one BOM per unit before paired comparisons.
4. Use a controlled radiated AIS test signal in a suitable screened facility. Establish the conducted packet error curve on each channel, then sweep incident level at fixed polarization and distance. Measure a reference antenna concurrently. Alternate F2 and F3 positions, sweep azimuth in 15Â° steps and repeat at representative heel angles. Record the incident power at the same stated packet success rate, sample counts, confidence intervals and field calibration. Repeat with dry and wet shells. Keep the radio configuration and firmware constant.
5. Repeat with neither cover, each cover separately and both covers, with the converter loaded, first with nearby radios quiet and then with representative simultaneous traffic. Record channel-specific noise, missed reports and recovery time. Compare each paired threshold including measurement uncertainty to the proposed 1 dB target. Retain F2 where the result is inconclusive. Test the long conductor alongside both if installation length permits.

![Relative incident threshold for the fixed networks](counterpoise.png)

## What the wire model can tell us

The [wire-grid cases](em_grid.py) use F1 and F2 as controls. They include bare return lengths down to 45.5 mm on an 80 mm PCB, a 12 mm foil mesh or wire extending the return to 179.5 mm, and a separate 400 mm wing conductor. The latter lengthens the total installation even where the PCB shrinks. The wing structure, exact cable dress and antenna efficiency remain uncertain.

The two-channel [tuning calculation](em_compare.py) uses a 50 ohm reference and the loaded passive receiver. Each candidate gets one set of components minimizing the largest penalty relative to independent retuning across the installed hypotheses. The paired comparison uses identical bearings and frequencies for each candidate and F2. A positive number means the shorter board needs more signal. In the [screening data](counterpoise.json), the fixed section gives the minimum and maximum over hypotheses, bearings and both channels. The summary section allows independent tuning in each scenario and compares the weakest bearings.

| Return | Largest paired penalty with cable and passive conductors | Cable alone | Free space |
| --- | ---: | ---: | ---: |
| 150 mm foil | 0.39 dB | 0.50 dB | âˆ’1.48 dB |
| 130 mm foil | 0.84 dB | 1.01 dB | âˆ’1.50 dB |
| 130 mm wire | 0.91 dB | 1.06 dB | âˆ’0.39 dB |
| 100 mm foil | 1.56 dB | 1.83 dB | âˆ’1.54 dB |
| 100 mm on-board | 1.77 dB | 1.97 dB | 8.55 dB |

The first figure in each row is PCB length. The 130 mm foil result leaves only 0.16 dB to the study target. The predicted shift from changing the cable environment is larger. I would test cable placement and the 150 mm alternative before committing the wing slots. The separate radiator avoids the spring losses assumed by the fit, so its predicted advantage is sensitive to assumptions about those losses.

## Scope of the calculation

The grid models a perfect conductor with the envelope of two straight legs joined at their far ends. A 7 mm neck separates the source from the return grid junction. Copper loss is estimated from integrated squared segment current, wire surface resistance and circumference. Grid loss is an approximation to conducting sheet loss. The largest integrated far-field power error before normalization was 0.19 dB across 134 cases with 7 and 10 mm nominal segment lengths. That error only tests power balance. It cannot establish convergence of the coil, the harness or losses. The 250 mm harness, conducting spar and 165 mm communications conductor are stress cases. Their induced current ratios represent passive coupling at AIS frequencies. Active desensitization requires separate measurements.

The published [HA.10.A evaluation board curve](https://cdn.taoglas.com/datasheets/HA.10.A.pdf#page=6) constrains reflection magnitude. Both series-resonance fits have 0.58 dB RMS residual. One transport hypothesis adds the change in grid impedance to the inferred bare reference. The other scales that change by the ratio of fitted to simulated reference reactance. Both allocate residual resistance to loss after accounting for calculated radiation and copper loss. This assumption is particularly uncertain. These two alternatives do not bound the true installed efficiency. The separate strip uses its own simulated impedance directly.

## Reproduce

Run [the mast setup](mast.md#reproduction) first, including the existing IC-01 snapshot and unrelated regression fixture exclusion. Run the following from the checkout root using PowerShell 7. The [setup script](setup_em.ps1) verifies the [openEMS 0.37.0 Windows archive](https://github.com/thliebig/openEMS-Project/releases/tag/v0.37.0) and uses a separate Python 3.13 environment. The wire-grid sweep also needs the mast study's WSL solver.

```powershell
. ./projects/vessel/sensors/ais/analysis/setup_em.ps1
.venv/Scripts/python -m projects.vessel.sensors.ais.analysis.wing
. ./projects/vessel/sensors/ais/analysis/em_sweep.ps1
```

The [openEMS dipole control](em_control.py) checks energy, impedance and the expected [2.15 dBi half-wave pattern](https://www.antenna-theory.com/basics/gain.php/). The [wing solver](em_wing.py) uses grounded shield volumes, a common-mode harness and a simplified extruded skin. A volume-averaged 4 mm layer represents a 1.2 mm print and optional conductive film with 0.6 mS sheet conductance. These are exploratory inputs. Grid snapping affects the feed, shield dimensions, foil width and leg spacing. The 100 mm folded case requires the bare option because the two shield envelopes overlap on that surrogate. The openEMS and grid inputs and outputs are kept under `build/analysis/ais/em`. The [sweep script](em_sweep.ps1) runs the complete case matrix. The [F3 geometry](em_foil.py) adjusts the converter position and offset bond. In the open-tab cases a redundant metal box inside the ground plane produces an unused-primitive warning. The [transfer calculation](em_transfer.py) and [evidence checks](em_evidence.py) produce installed.json and installed.png. All field runs reached the −50 dB decay criterion. Copy those files and the grid folder's screen.json and counterpoise.png into this review directory for retention, renaming screen.json to counterpoise.json.

