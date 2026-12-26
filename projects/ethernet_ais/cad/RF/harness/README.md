# E1 | Left feed with a bonded harness

[Front](Front.png) · [Hatch removed](Open.png) · [SolidCraft](Left.sc) · [Open assembly](Open.sc) · [STEP](Left.step) · [Results](results.csv) · [Inputs and hashes](inputs.json)

![Installed geometry with harness turning away](Iso.png)

## Prototype geometry

Facing the access opening, place the SMA axis 12 mm from the left edge and the harness 6 mm from the right, both 29 mm from the rear. Separation increases from 17 to 82 mm. The 24 mm antenna envelope lies flush with the left side. A wider support would need more inset. Keep the flange in conductive contact with the external coating and bond the harness shield around its circumference. Constrain the harness to rise 200 mm and then run 300 mm normal to the hatch. CAD shows the bend away from the viewer. Both signs were simulated.

Use 1 mm phosphor bronze on a 20 mm mean diameter, 10 turns at 5.6 mm pitch. From the shell top, the direct connector ends at 15 mm, the feed at 21, the coil runs from 90 to 146 and the tip ends at 154. Reserve the remainder of 160 mm for protection. Start with 24 pF across the 50 ohm input and 24 nH in series toward the whip on the antenna carrier. Keep tuning pads accessible. These values are a bench seed.

The internal RG-316 centreline now follows a 15 mm radius quarter turn, a 22 mm radius half turn and 26 mm straight, about 119 mm between ferrules. The loop clears the imported board assembly by at least 6.8 mm in depth. Check the crimp, actual bend limits, strain relief, lid installation, connector stack and shield bond before cutting. The bend corners, plug, feed carrier and gland are envelopes. No radome, connector internals or wire forming radii are specified. E1 KiCad and the original F5 assembly remain controls.

## Installed efficiency

The weaker result at 161.975 and 162.025 MHz governs. Nominal 10-turn results include both bend directions, with one fixed 24 nH and 24 pF network. Each location also has an independently fitted network for fair comparison.

| Location | Radiation | Total with left match | Total refitted |
|---|---:|---:|---:|
| Original 77 mm | 67.7% | 10.1 to 10.5% | 66.8% |
| Left 12 mm | 86.2 to 86.4% | 82.0 to 83.3% | 83.4 to 83.7% |

The shield participates strongly. Peak current along it reaches 1.34 to 1.36 times feed current on the left. The model counts radiation from the whole structure in every polarization. Minimum sampled vertically polarized horizon gain is only about -4.3 to -4.0 dBi with the fixed network. Removing the harness leaves 1.8% total on that same match.

![Route sensitivity](routing.png)

The 8, 9, 10, 11 and 12 turn candidates each had a common continuously optimized match across three discretizations and both directions. Worst totals were 76.3, 78.4, 77.8, 73.0 and 62.9%. Nine and ten are effectively tied. Ten has higher nominal performance and uses a single inductor. Keep nine as a check. The rounded 10-turn network gives 77.3 to 83.3% and at least 11.4 dB return loss across those six cases. Refining the shell and harness separately from the coil polygon shifts reactance across -8.6 to +10.3 ohms. Absolute tuning remains uncertain.

## Limits and verification

The shell is a conducting wire grid. The shield is an ideal bonded conductor of assumed 1 mm effective radius with an electrically open remote end. The illustrated jacket is 4 mm OD. A remote chassis, braid loss, dielectric, rounded bend, other cables, real bond impedance and installation structure can materially change these results. The 2 and 3 mm radius cases are stress tests with limited thin-wire accuracy. Loss uses the [height study](../height160/README.md) assumptions. The RF reference excludes internal cable and receiver losses.

Before freezing, identify the remote equipment and its shield connection. Fit the real cable and close the hatch. Calibrate a vector network analyzer at the antenna plane, control test lead current, sweep 150 to 175 MHz, then inspect both AIS channels. Compare 9 and 10 turns, repeat with the far equipment connected and powered, and move the bend through its allowed range. Measure shield current along both legs and compare vertical reception every 15 degrees against a calibrated reference with the harness operating and quiet. Check receiver noise and desensitization independently. A good match alone cannot establish efficiency or EMC performance.

## Reproduction

From the workspace root run `python -m projects.ethernet_ais.analysis.harness solve report` with the local WSL NEC2C installation, NumPy, SciPy and Matplotlib. Run `python -m projects.ethernet_ais.analysis.harness_cad` with SolidCraft CLI. The [route configuration](../../harness.json) supplements the earlier RF and height inputs. All 141 decks passed a 0.5 dB integrated gain balance check, with a maximum error of 0.247 dB. The CSV stock columns use the rounded network, fixed columns use the fitted network per turn count, and retuned columns refit each case. Positive tail is toward the hatch. No hardware measurements are included.
