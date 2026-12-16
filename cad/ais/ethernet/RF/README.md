# E1 | Installed AIS gain study

**Installed prototype.** Use the [left SMA and bonded harness study](harness/README.md) for the 200 mm rise and 300 mm perpendicular run. The earlier assembly and antenna comparisons below are controls.

**Height constraint.** The 155 and 171 mm controls exceed the available 160 mm once the connector is included. See the [height-constrained comparison](height160/README.md) for alternatives.

**Use 171 mm F4 for maximum gain among the standard-height boards. Test 155 mm if 16 mm less height matters.** Keep the vertical spring axes, the current off-centre top jack and the low-impedance flange connection to the outside skin. The best evidence for the short F5 is a nearly round pattern. Its absolute level is much lower. Rotating the board or moving the jack did little to recover that loss.

[Plots for printing](patterns.pdf) · [Length trade](trade.csv) · [Installation cases](scenarios.csv) · [Every bearing and channel](azimuth.csv) · [Diagnostic results](results.json)

![Gain, length, elevation and installation sensitivity](patterns.png)

## Decision

Both AIS channels were evaluated at 72 bearings spaced every 5°. Loss means the largest reduction in vertical realized gain relative to F4 at the **same bearing, frequency and reference hypothesis**. Each design received its own search over the same matching options. The table uses the 8 mm mesh setting, upright bonded enclosure and no exposed harness. Efficiency is modeled radiation efficiency before matching. Absolute gain bounds span four fixture transfers and all bearings and frequencies. They do not include all uncertainties.

| External board | Loss at 161.975 MHz | Loss at 162.025 MHz | Modeled gain, dBi | Radiation efficiency |
|---|---:|---:|---:|---:|
| 54 mm F5 | 5.42 dB | 5.42 dB | −17.47 to −14.34 | 1.6–3.7% |
| 80 mm | 3.80 | 3.80 | −15.84 to −12.87 | 2.2–5.1% |
| 100 mm | 2.82 | 2.82 | −14.85 to −11.91 | 2.8–6.3% |
| 120 mm | 1.95 | 1.95 | −13.99 to −11.07 | 3.4–7.5% |
| 140 mm | 1.15 | 1.15 | −13.18 to −10.30 | 4.0–8.9% |
| **155 mm** | **0.58** | **0.58** | **−12.62 to −9.76** | **4.5–10.0%** |
| 171 mm F4 | 0 | 0 | −12.05 to −9.21 | 5.1–11.3% |

- A 0.5 dB allowance keeps F4. At 1 dB, the shortest passing sample is 155 mm. The 120 mm sample just clears 2 dB nominally, with only 0.05 dB to spare. Do not use that small margin for release.
- For a 155 mm experiment, reduce the straight return and feed section of F4 by 16 mm. Keep the 24 mm width, 34.5 mm spring exclusion, 9 mm spacing, isolated bridge, L1/C1/C2 pads, and SMA launch. The resulting nominal return is 120.5 mm. Only F4 and F5 have existing boards. This study leaves the hardware files and purchasing holds unchanged.
- Nominal peak-to-valley horizontal ripple stayed below 0.22 dB on all lengths. Changes of a few hundredths of a dB are below the useful resolution here. Keep the antenna upright. The elevation plot is the vertical component at each elevation, minimized across azimuth and model branches. Airframe tilt also changes polarization alignment.
- Extending the conductive SMA neck by 35 mm raised the minimum modeled gain by 2.34 dB on F5 and 1.46 dB on F4. This adds height and leverage. A longer PCB and an extended adapter are different design choices. No structural or environmental credit is assigned to the latter.

## What matters in the enclosure

Changes below compare the minimum realized gain against the same board's bonded base case, with its match left in place. Each changes one assumption. The 155 mm versus F4 loss remained between about 0.53 and 0.84 dB across the paired cases, including mesh changes. An installation defect can significantly reduce both gains and leave their relative difference small.

| Change | F5 | 155 mm | F4 | Meaning |
|---|---:|---:|---:|---|
| 5 mm break between neck and shell | −10.43 | −6.10 | −5.94 | Keep the bond short, broad and continuous |
| Wet dielectric stress layer | −3.74 | −3.80 | −3.75 | Measure in the sealed radome, including water films |
| Isolated hatch in conductive sheet | −0.15 | −0.26 | −0.20 | Small antenna change provides no EMI shielding guarantee |
| Jack centred across width | +0.07 | −0.03 | −0.08 | Retain the routed arrangement |
| PCB turned 90° about vertical | −0.03 | +0.01 | +0.03 | No useful advantage established |
| 300 mm downward common-mode conductor | +4.75 | +3.88 | +3.83 | Return current can move onto external wiring |
| 35 mm down then 300 mm sideways | +2.29 | +2.01 | +2.04 | Cable dressing changes the result |

A cable-dependent gain increase is unreliable. Use circumferential shield bonds at the entries and compare with clamp-on common-mode suppression during validation. These single-wire cases bound neither the actual cable current nor the coupling to flight electronics. The hatch stress includes a 1 Ω/square film in place of the perfect conductor. Compare against the film-only row in the CSV to isolate its contribution. The film and poor-film cases use 1 µm thickness with 1 and 10 Ω/square respectively. Actual coating conductivity, seams, contact geometry and anisotropy are unknown.

## Tuning and loaded path

The search maximized the lowest modeled gain through the receiver input over both channels, four fixture hypotheses and all sampled bearings. Each length used 9,828 combinations of series inductance and two shunt capacitances. The optimum within this grid was **470 nH series L1, C1 open, 0.2 pF effective shunt at C2** in every case. This is at the largest tested inductance. It is a bench seed only. Pad and spring capacitance alone may exceed 0.2 pF. Start with the link and empty shunts for de-embedded measurements, then fit measured complex impedance and actual part S-parameters. Do not automatically populate a 0.2 pF component. The receiver-board designators are separate.

The model assumes L1 Q of 45, 700 MHz self-resonance at 470 nH and capacitor Q of 500. Changing L1 by ±5% or the tiny antenna-side shunt by ±0.1 pF can reduce F5 minimum modeled return loss from 15 dB to around 9 dB. The four predicted F5 10 dB match spans overlap from 158.9 to 165.2 MHz. F4 spans overlap from 158.0 to 164.4 MHz. These are sampled port estimates at 0.1 MHz intervals. The series link alone produces severe mismatch under these hypotheses. **A wide low-reflection band can coexist with very poor gain.**

The electrical estimate includes a 50 Ω PCB line with effective permittivity 3.2, 0.003 dB/mm loss on the return section, 90 mm equivalent coax and adapter phase length at velocity factor 0.7, and 0.25 dB combined jumper/adapter loss. E1 includes an assumed 0.56 pF input clamp pair, C14/L7, FL1 including its specified matching networks, a 0.2 pF D1 allowance, C1–C3/C5 and L1–L4 with C4 open. Use [ST's receiver input data](https://www.st.com/resource/en/datasheet/stm32wl33cc.pdf) at 169 MHz as a 176 − j265 Ω proxy. All inductors use Q 45 and capacitors Q 500 in this circuit estimate. The line transforms the complex mismatch before the input network.

With a matched source the F5 line-to-chip path loses about 5.0 dB per channel using a 3 dB minimum filter loss and a 108 kHz 3 dB bandwidth. A 6 dB minimum, 90 kHz bandwidth and −15 kHz centre shift give 7.8 and 9.9 dB. The matched filter uses a synthetic fourth-power attenuation curve. [TB0436A](https://www.taisaw.com/assets/PDF/TB0436A%20_Rev.1.0_.pdf) specifies ripple only within ±20 kHz, short of the ±25 kHz channel centres. The stress case is illustrative, with no measured S-matrix, group delay, compression or noise parameters. Gain through the chip input is a power ratio. Absolute AIS sensitivity, detection probability and co-site performance still require a conducted decode test.

## Numerical credibility

The [configuration](../rf-config.json) describes the separate E1 project. The enclosing volume is 100 × 40 × 100 in solver x, y, z. The board lies in xz and z is vertical. Azimuth increases from +x toward +y. The nominal connector sits 77 mm along x and 29 mm along y from the negative corner. The antenna board bottom sits 26 mm above the enclosure. The model represents the bonded enclosure as an exterior current surface. The internal board, can, jumper, window details, fasteners and near-field electronics do not appear individually. No aircraft or sea reflection is included.

- **openEMS 0.37.0 and CSXCAD.** [61 runs](../rf-sweep.json) including three reference meshes. All reached the −50 dB energy decay criterion. MUR boundaries at ±1.45 m, graded exterior grid and a 50 Ω lumped feed. The PEC spring envelope has a 4.5 mm feed gap, two 25 mm arms, isolated free root and a 9 mm bridge. The thin substrate is homogenized across 4 mm. The wet case adds a 4 mm effective layer of relative permittivity 3.9 and conductivity 0.15 S/m. These are screening assumptions.
- **Resolution.** At 16, 8 and 5 mm interior smoothing limits the paired F5 loss was 5.38, 5.42 and 5.49 dB. For 155 mm it was 0.67, 0.58 and 0.62 dB. Critical feed points remain fixed through this refinement. This establishes the relative trend within that representation. It leaves unresolved the winding, small component fields and boundary uncertainty. Prior free-space half-wave controls with the same solver binary yielded about 2.21–2.22 dBi directivity. Their impedance varied with mesh.
- **NEC2C.** A fresh half-wave dipole gave 2.17 dBi with about 81.8 + j46.5 Ω on channel A. The other twelve decks use a PEC wire cage, PCB grid and two explicit helices. The approximate winding uses 18 or 22 turns and six or eight segments per turn. A regularized 0.08 mm wire radius avoids using the actual thick wire in an unsuitable thin-wire approximation. Comparing minimum vertical gain multiplied in linear units by feed resistance checks radiated power per fixed feed current. It gives about 5.53 dB loss at 54 mm and 0.61 dB at 155 mm versus 171 mm. This provides an independent trend check without validating absolute impedance.
- **Reference transfer.** The [HA.10.A sheet](https://cdn.taoglas.com/datasheets/HA.10.A.pdf) specifies a 2.8 mm envelope and 1 mm wire. The existing digitized orthogonal fixture return-loss fit uses the 270 and 220 nH network. Two magnitude-compatible impedance branches reproduce those points at 0.58 dB RMS error. For each branch, add installed-minus-reference simulated impedance directly or scaled by the fixture reactance ratio. Apply the same scale to radiation resistance. These four hypotheses share one calibration. None independently validates the installed coil or guarantees the quoted gain range.

## Reproduction and next tests

From the project root use the [sweep script](../../../../reviews/ais_rf/enclosure_sweep.ps1) with the repository environment, [openEMS setup](../../../../reviews/ais_rf/setup_em.ps1), existing dipole controls and the same WSL NEC2C executable as the mast study. Run the sweep in PowerShell 7. The [field driver](../../../../reviews/ais_rf/enclosure_fdtd.py), [winding check](../../../../reviews/ais_rf/enclosure_nec.py) and [postprocessor](../../../../reviews/ais_rf/enclosure_rf.py) retain input hashes, runtime identities and raw numerical results. [Fields](fields.json) contain complex port sweeps, efficiency and horizon gain before transfer. [Elevation](elevation.json) contains relative vertical cuts ordered by channel, polar angle 0–180° and azimuth 0–355° at 5° steps. The sweep writes large temporary data under build/analysis/ais/ethernet.

Use the [validation plan](../Acceptance.md) with matched F4, 155 mm and F5 samples. Measure fixture complex S11, then repeat on the box with lid bonded and with representative cables. Measure FL1 and the complete input path over temperature. Compare calibrated azimuth and elevation sweeps with identical AIS packet-error criteria, including cable current, airframe mounting, wet radome, simultaneous traffic and active Ethernet. Require measured margin on both channels before changing the reference hardware.
