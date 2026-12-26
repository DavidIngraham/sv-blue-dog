# Does the dual receiver need gain ahead of the splitter?

This study applies to the dual Si4362 benchmark. For that board I would first try a longer vertical radiator on the mast. I would also provide a short passive bypass around one optional low-noise amplifier (LNA) between C3 and U1. The [revision A circuit](../cad/README.md) remains passive. The amplifier becomes attractive when measured weak-report losses persist in quiet conditions. Strong adjacent traffic and interference generated on the boat could reverse the choice.

## How much signal reaches each chip?

I exported the KiCad 10 netlist and solved the revision A network with both receivers connected. The [study configuration](screen.sysml) binds [IC-01](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/archive/gorge/ic01.sysml) to the [dual receiver](../../../../../models/configurations/ais.sysml). Both channels use the same front end. Lower thresholds in dBm mean weaker signals can be heard under the same assumptions.

| From the antenna connector | 161.975 MHz | 162.025 MHz |
| --- | ---: | ---: |
| ESD and preselector loss into 50 Ω | 0.95 dB | 0.95 dB |
| Splitter loss alone into 50 Ω, including power division | 3.29 dB | 3.28 dB |
| Complete passive loss to differential load | 4.62 dB | 4.61 dB |
| Passive threshold at J1 | −111.54 dBm | −111.55 dBm |
| Threshold with 15 dB gain and 2 dB noise figure | −118.55 dBm | −118.55 dBm |

The remaining roughly 0.39 dB includes matching and interactions between stages. I used the manufacturer's [ADP-2-1W+ three-port data](https://www.minicircuits.com/WebStore/dashboard.html?model=ADP-2-1W%2B), interpolated in real and imaginary parts. The two outputs have about 29.5 dB isolation with matched terminations. Substituting only the splitter data at −40 and +85 °C moves the channel A passive loss from 4.55 to 4.68 dB. That does not characterize the temperature response of the whole board.

The 15 dB amplifier improves sensitivity by **7.0 dB** in quiet conditions. Amplification reduces the relative contribution of downstream noise. It also amplifies incoming noise and adds some noise itself. Increasing gain from 15 to 20 dB buys just 0.44 dB more. With total available input noise 10 dB above thermal the benefit of 15 dB gain falls to 2.59 dB, and at 20 dB above thermal to 0.38 dB. These are separate noise cases at the connector. A nearby carrier is a different problem.

## The mast option

The [mast-board comparison](mast.md) replaces the assumed efficiencies below with thin-wire estimates for 19 custom geometries and separately reviews commercial coils and cores. It identifies two lengths to test with the receiver on the same board.

At 162 MHz a quarter wavelength in air is 0.463 m and a half wavelength is 0.925 m. The current 0.968 m wing span is a scale comparison only. Check for room for a vertical center-fed dipole, feedline choke and strain relief clear of conductive spars, moving joints and other wiring. A shorter quarter-wave design needs a suitable return path. Test the finished assembly loaded by the mast and wet surfaces. Check both orientation banks, heel, azimuth, cable flex, drag and righting effects. A good impedance match alone cannot demonstrate radiation efficiency.

| Assumed radiator | Efficiency | Standing-wave ratio | Passive | Shared 15 dB LNA |
| --- | ---: | ---: | ---: | ---: |
| Very short | 0.1% | 4:1 | −78.6 | −86.0 |
| Short | 1% | 4:1 | −88.6 | −96.0 |
| Short, detuned | 1% | 10:1 | −85.8 | −93.4 |
| Improved compact | 5% | 4:1 | −95.6 | −103.0 |
| Mast example | 50% | 1.5:1 | −107.4 | −114.4 |

These columns refer to power in dBm available to an ideal isotropic antenna at the boat, before antenna and feed losses. They assume equal directional response, aligned polarization, 1 dB line loss and a 290 K environment. I swept reflection phase in 5° steps and used the median. For the 1% case the passive threshold spans −89.1 to −88.2 dBm. The mast case beats the amplified 1% antenna by **11.4 dB even with the mast receiver passive**. Two extra dB of mast cable loss would leave about 9.4 dB. At equal cable loss, a 1.5:1 mast antenna breaks even at about **3.64%** efficiency against the amplified 1% case. None of these efficiencies has been measured. Radiation efficiency is separate from mismatch, so do not apply both losses to measured realized gain.

## Gain, power and overload

The [MAX2371 data sheet](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX2371-MAX2373.pdf), pages 2–3, provides nearby 150 MHz evaluation-kit points at 2.775 V. I used the gain and noise figures as illustrative matched stages, and charged their nominal currents at 3.3 V. The gain and noise data have different control conditions. Neither row is a guaranteed simultaneous operating point. Check matching, stability, control current and supply tolerance before selection. The 3.3 V nominal rail already reaches the top of the specified operating range.

| Bias case | Gain / noise figure | J1 threshold | Added rail | Added bus Wh/day | Rail left after radios and amplifier |
| --- | --- | ---: | ---: | ---: | ---: |
| Passive | — | −111.54 dBm | 0 | 0 | 59.58 mW |
| 2.5 mA | 12 / 2.1 dB | −117.90 dBm | 8.25 mW | 0.220 | 51.33 mW |
| 3.5 mA | 14.5 / 1.8 dB | −118.64 dBm | 11.55 mW | 0.308 | 48.03 mW |

The [150 mW allocation](../../../../../models/analyses/ais.sysml) includes support and incremental STM32 work. The amplifier consumes part of that allowance. The daily increments compare otherwise identical hardware at 90% conversion. Do not add them to the 4 Wh/day allocation if everything fits. At 5.5 mA only 41.43 mW remains. At 20 mA the radios and amplifier alone exceed the allocation by 6.42 mW.

At 156.8 MHz the modeled passive transmission is −4.60 dB, effectively the same as at 162 MHz. A 15 dB amplifier raises that interfering signal at the receiver by about 15 dB too. For two equal −40 dBm tones at the amplifier input, the approximate input-referred third-order products are −112 and −118 dBm for the low and high bias cases using the data sheet's typical −4 and −1 dBm input intercepts. This example matters if a mixing product falls in the channel. It is a linearity screen, not a prediction of the river spectrum, chip compression or blocking. If blocking dominates, test improved selectivity before adding more gain.

## Confidence and next test

The [Si4362-C data sheet](https://www.silabs.com/documents/public/data-sheets/Si4362-C.pdf) quotes −110 dBm at 169 MHz for a 9.6 kb/s four-level test. [AIS uses GMSK](https://www.itu.int/dms_pubrec/itu-r/rec/m/R-REC-M.1371-6-202602-I%21%21PDF-E.pdf). I used a 6 dB receiver noise figure and 12 dB required energy-per-bit to noise-density ratio as study assumptions. The threshold is thermal noise density at 290 K plus the bit-rate term, required ratio and effective cascade noise figure. Each additional dB required by the decoder shifts both thresholds up 1 dB. Varying receiver noise figure from 3 to 9 dB changes the quiet amplifier benefit from 4.36 to 9.38 dB. There is no installed packet sensitivity, propagation range or track-acquisition claim.

The [solver](simulate.py) represents diode capacitance as 0.2 pF and coil and capacitor quality factors as 50 and 500. It transforms the splitter ports through both matching networks to the [AN643](https://www.silabs.com/documents/public/application-notes/AN643.pdf) 169 MHz differential proxy of 536 Ω in parallel with 0.98 pF. Passive noise uses equilibrium available thermal noise with output reflection accounted for. The amplifier is unilateral and matched. Receiver-added noise is independent of source impedance. The model omits PCB coupling, package resonance, amplifier noise parameters, AGC dynamics, propagation and bit decoding.

In 4,000 independent uniform stress draws with seed 4362 I varied LC values by ±5%, input resistance over 430–640 Ω, capacitance over 0.8–1.2 pF, diode over 0.1–0.5 pF and quality factors over 25–80 and 200–1,000. The middle 90% of draws gave 4.22–5.65 dB passive loss and 6.89–7.34 dB improvement. Endpoints changed by less than 0.03 dB against the first 2,000 draws. These are sensitivity ranges, not production confidence intervals. Independent checks include the matched Friis cascade, lossless unity gain, efficiency scaling, nonphysical sources and power overrun.

Measure packet delivery and first-track delay at both frequencies using a calibrated cabled source and the [same timed encounters](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/vehicle/verification/ais.sysml). Compare bypass, low and high bias with a strong adjacent channel, a nearby VHF blocker and full camera, power-converter and STM32 load. Repeat with a known reference antenna and each installed candidate across headings. Select gain only if it closes a measured timely-reception deficit without introducing blocker failures or exceeding the energy budget. The class-specific acceptance limits remain open.

## Reproduce from the checkout

Use KiCad 10.0.8 and the project's pinned Python environment. The review-only SysML package loads with the project and failure library through the pinned CLI. The generated configuration records the runtime revision and source hashes. Results include circuit, solver and vendor archive hashes. The measured splitter files stay in the local analysis directory.

```powershell
New-Item -ItemType Directory -Force build/analysis/ais/rf
Invoke-WebRequest 'https://www.minicircuits.com/pages/s-params/ADP-2-1W%2B_S3P.zip' -OutFile build/analysis/ais/rf/splitter.zip
& 'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe' sch export netlist --format kicadxml -o build/analysis/ais/rf/current.xml projects/vessel/sensors/ais/cad/dual/BlueDog_AIS.kicad_sch
.venv/Scripts/python -m projects.vessel.sensors.ais.analysis.prepare
.venv/Scripts/python -m projects.vessel.sensors.ais.analysis.simulate
```

