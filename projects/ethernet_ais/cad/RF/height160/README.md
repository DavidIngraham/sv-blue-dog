# E1 | Antenna options within 160 mm

**Installed prototype.** Use the [left SMA and bonded harness study](../harness/README.md) for the 200 mm rise and 300 mm perpendicular run. The earlier assembly and antenna comparisons below are controls.

**Prototype the plain 12-turn whip first, alongside the folded PCB trace.** The 9-turn coil with an end ring returned the highest estimated matched efficiency in the refined nominal bronze-wire sweep. Its one percentage point advantage over the plain tip is too small to justify an extra joint and tip assembly until a test shows a repeatable difference. Both use an external radiator, independent of the receiver board.

[Efficiency drawing](efficiency.pdf) · [All cases](comparison.csv) · [Sensitivity and source hashes](checks.json) · [Height assumptions](../../height160.json) · [Enclosure](../../README.md)

![Wire and printed antenna concepts and matched efficiencies](efficiency.png)

## Packaging decision

Measure z from the outside top of the E1 shell. Keep the installed height at or below **160 mm** including the connector, antenna and tip protection. Reserve 4 mm at the tip. The 26 mm adapter stack in the assembly leaves 130 mm of board. A 15 mm direct stack leaves 141 mm, and an aggressive 10 mm stack leaves 146 mm. Even the earlier 155 mm folded-spring option would exceed this envelope.

Use a male antenna base on the existing female bulkhead. The [Taoglas EMPCB.SMAMST.A drawing](https://cdn.taoglas.com/datasheets/EMPCB.SMAMST.A.pdf#page=5) is a candidate for a PCB or a compact wire-feed carrier. The nominal 17.45 mm overall length includes approximately 4.75 mm of termination length. The resulting 12.7 mm dimension is **not** the installed stack. Check the selected jack projection, coupling engagement, board thickness and wrench clearance in a mated model. A purpose-made plug insert or recessed jack would need its own review for 10 mm. A keyed dielectric support must carry bending load. Keep the exterior flange bond, sealing and sourcing controls from E1. No connector purchase or hardware substitution is authorized by this study.

Because the end height is fixed, a shorter stack replaces a little of the return conductor with driven conductor. It does not necessarily increase radiation resistance. The retuned 12-turn wire gave 66.1%, 66.0% and 65.9% for 26, 15 and 10 mm respectively with the same coil heights. The PCB blade gave 33.1%, 31.9% and 31.1%. The direct mount removes the adapter and improves packaging. Do not assign an RF gain to that change alone.

## Efficiency at the antenna SMA

The metric is the smaller of the two modeled power efficiencies at 161.975 and 162.025 MHz. Radiation efficiency includes estimated dissipative loss. Total efficiency multiplies that value by the transducer gain of the matching network, including mismatch. The reference is a 50 Ω antenna interface. Feed cable, SAW, receiver and electrical input power are outside this comparison.

| 15 mm stack, one match per article | Radiation | Including match |
|---|---:|---:|
| Bronze, 9 turns with end ring | 67.8% | 67.0% |
| Bronze, 12 turns plain | 66.8% | 66.0% |
| 40 mm wide PCB paddle, outside the default width | 84.7% | 36.0% |
| 24 mm PCB, folded open trace | 83.6% | 33.4% |
| 24 mm PCB, solid blade | 85.7% | 31.9% |
| 24 mm PCB, top paddle | 82.7% | 31.7% |
| Straight bronze with end ring | 94.0% | 29.9% |
| 24 mm PCB, straight strip | 77.3% | 28.0% |
| 24 mm PCB, meander | 71.7% | 22.8% |
| Straight bronze | 93.3% | 21.4% |

The short straight wire dissipates little power itself. Its modeled reactance is roughly −630 Ω, with only 3.9 Ω of radiation resistance. A series reactance of about +606 Ω at Q 45 adds about 13.5 Ω loss. In contrast, the plain helical whip has about 9 Ω radiation resistance and needs little residual series correction. That explains the reversal in ranking. The nominal wire advantage over folded PCB is about 3 dB after matching. A better inductor changes this comparison. With a Q of 100 the folded trace reaches 49.9% and at 150 it reaches 57.6%. These values assume realizable in-circuit reactance and Q at 162 MHz.

For a material sensitivity, replacing the assumed bronze surface conductivity with copper and retuning raises the estimates to 82.1% plain and 82.7% with the ring. A copper surface on spring bronze is worth investigating. The numerical case assumes bulk copper at RF. It does not establish plating thickness, adhesion, fatigue or survival after bending.

## Prototype dimensions

- **Plain whip.** 1 mm phosphor-bronze wire, straight along the connector axis from z = 21 to 90 mm. Step radially outward 10 mm, wind 12 turns on a 20 mm mean diameter over 56 mm axial length (4.67 mm pitch), step back to the axis at z = 146 mm, then end at z = 154 mm. The coil OD is 21 mm. These are centreline dimensions, before bend-radius and springback allowances.
- **End ring.** Same gauge and diameter, 9 turns between z = 76 and 118 mm, then a straight centreline to z = 154 mm. The end load is a horizontal octagonal ring of 10 mm circumradius with four radial spokes. Neither wire design requires a separate long ground rod. The bonded enclosure is the counterpoise.
- **Folded PCB.** 141 × 24 mm blank with a 4 mm wide strip on a single side. From the centre feed go to the left leg, run up to z = 154, bridge across the top, then return on the right to z = 54 and leave that end floating. The longitudinal legs occupy x = −10 to −6 and +6 to +10 mm. The top bridge occupies z = 150–154. No opposing ground plane under the radiator. The control blade is a 20 mm wide strip from z = 21 to 154. The field mesh ends the dielectric at the copper tip and omits the 2 mm blank edge allowance.
- **Feed network.** Reserve a two-element tuning section at the root with optional series and feed-side shunt parts and a measurement link. In one discretization the plain wire favored roughly 5.2 nH series and 33 pF shunt, the end ring 4.5 nH and 35 pF. These are illustrative equivalent reactances. Geometry uncertainty can reverse the required sign. Pick the actual components from measured impedance. Leave space for real bends, an insulating mandrel, weather protection and the tuning network.

## Robustness and limits

The 160 mm configurations are independent candidate models. Both use the existing [E1 dimensions](../../rf-config.json) and off-centre jack with the exterior skin treated as a continuous conductor. The two solvers represent that conductor differently. The installed radome, nearby airframe, jumper, hatch leakage and support are unresolved. The 24 mm width is a comparison assumption. There is no stated requirement on antenna diameter other than the available space.

- **Wire.** NEC2C solved 442 decks including independent tuning sweeps, sensitivity trials and two frequency scans. The shell is a wire cage. Integrated far-field power normalizes radiation resistance. The arm loss uses the solved current distribution and skin resistance for 8.7 MS/m bronze or 58 MS/m copper. A twofold loss factor on the wound portion is an assumed proximity allowance. For the plain wire, factors of one and four produce 77.8% and 50.7% after retuning. A common 0.15 Ω series allowance covers contacts and residual loss.
- **Mesh and tolerance.** Varying coil segmentation from 8 to 12 to 16 chords per turn changed the plain wire reactance on channel A from −35 to +16 to +37 Ω. Retuned efficiencies stayed near 65–66%. Absolute impedance has not converged. A ±0.25 mm change in mean radius reduced fixed-match plain-wire efficiency to 11–13% in the model, recovering to 64–65% after retuning. The nominal half-megahertz sweep sampled at least 10 dB return loss at 161.5, 162 and 162.5 MHz for both finalists. This is insufficient evidence for production bandwidth or interchangeability.
- **PCB.** OpenEMS ran 28 cases with a −60 dB energy decay target. The PEC traces use a 4 mm effective substrate cell (relative permittivity 2.28 and conductivity 0.0003 S/m) and a separate copper surface-resistance estimate based on effective current squares. This approximates a 1.6 mm FR4 build. Frequencies and geometry are in each run's results. With the original stack, changing the local mesh setting from 12 to 7 mm moved the folded trace from 34.8% to 34.2% and blade from 33.8% to 33.1%. The straight wire check gave roughly 25% in openEMS and 22% in NEC2C. Ignore hundredths of a dB and small differences between architectures.
- **Matching.** Each sample gets one continuous series reactance and a feed-side shunt close to susceptance cancellation. The solver maximizes the weaker channel, with assumed inductor Q 45 and capacitor Q 500. This is a component feasibility screen. The PCB inductor must deliver hundreds of ohms of inductive reactance below self-resonance. Test measured S-parameters, cable dressing and reproducible mounting. Preliminary wire gain patterns sample 12 horizon bearings, PCB patterns 72. Neither screen is a calibrated measurement.

First measure the mated SMA projection, then build a VNA fixture on the actual coated housing. Measure complex impedance with no matching parts, fit the network, and repeat with the support, radome and harness. Compare accepted and realized efficiency via a calibrated chamber or a reference antenna substitution and spherical pattern integration. Compare both AIS frequencies and test repeated builds before selecting the wire or PCB design. See the [E1 acceptance plan](../../Acceptance.md).

## Reproduction

Run from the repository root with the existing [openEMS setup](../../../../vessel/sensors/ais/analysis/setup_em.ps1), project environment and WSL NEC2C installation. Use PowerShell 7. The raw runs go under build/analysis/ais/ethernet. The [wire driver](../../../analysis/height160_wire.py), [FDTD driver](../../../analysis/height160_fdtd.py) and [postprocessor](../../../analysis/height160.py) record input and result hashes. The comparison file includes controls, sensitivity runs and candidate cases. Read the design field for the actual coil height after shifting the feed.

```powershell
$em = "build/analysis/ais/em"
$env:CSXCAD_INSTALL_PATH = (Resolve-Path "$em/dist/openEMS").Path
$b = "build/analysis/ais/ethernet"
& "$em/venv/Scripts/python.exe" -u projects/ethernet_ais/analysis/height160_fdtd.py *> "$b/height160.log"
& "$em/venv/Scripts/python.exe" -u projects/ethernet_ais/analysis/height160_fdtd.py --short *> "$b/short160.log"
& .venv/Scripts/python.exe -m projects.ethernet_ais.analysis.height160_wire
& .venv/Scripts/python.exe -m projects.ethernet_ais.analysis.height160
```
