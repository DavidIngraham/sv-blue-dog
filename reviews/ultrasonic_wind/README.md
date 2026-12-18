# W1: compact reflected-path masthead wind sensor

For the Rev F wind-only first article see the [board](../../cad/wind/W1F/README.md) and [firmware, waveform replay and bench procedure](../../packages/w1f/README.md).

The [Rev B bench design](../../cad/wind/W1B/README.md) uses a single central support, four adjacent chords and two simultaneous receivers. See the [fixture drawing](../../cad/wind/W1B/W1-Geometry.pdf), [circuit](../../cad/wind/W1B/W1-Schematic.pdf), [probe map](../../cad/wind/W1B/W1-Bench.pdf) and [reproduction steps](rev_b/README.md). The [configuration](../../models/configurations/ultrasonic-wind-w1b.sysml) and [native study](../../models/analyses/ultrasonic-wind-w1b.sysml) put the four-shot estimate at 1.40 mW at 1 Hz and $99.73 with contingency. The next test is whether both neighboring returns follow a 4 mm reflector displacement despite drive leakage. No installed credit applies.

The [Rev C bench design](../../cad/wind/W1C/README.md) implements the hybrid option from the [receiver investigation](frontend/README.md) with 470 Ω drive arms. It retains both raw channels and fits 82 placements. See the [reproduction steps](rev_c/README.md) and [audited board](../../cad/wind/W1C/Checks.json). Rev B remains the comparison board.

The [Rev D assembly comparison](../../cad/wind/W1D/README.md) evaluates a leaded buffer and discrete resistors for top-only JLC assembly. The [reproduction steps](rev_d/README.md) cover the shared Rev C inputs, separate driver assumptions and supplier files.

The [43 mm Rev E study](../../cad/wind/W1E/README.md) pairs a 40 mm Economic assembly candidate with 10 mm sealed elements. The [gap sweep](../../cad/wind/W1E/Geometry.csv) favors a 29 mm gap. Confirm the simultaneous 22 µs shift with and without the post before ordering a batch. The [cost cases](../../cad/wind/W1E/After-layout.csv) include the entire 50-piece minimum and import assumptions. See [reproduction notes](rev_e/README.md).

## Rev A opposite-pair baseline

The rest of this study describes Rev A only. Its support, wiring, timing and energy assumptions belong to that fixture.

Rev A uses four sealed 40 kHz transducers,
a flat reflector, local waveform processing and a wired UART. The planning
BOM is **$79.44 plus 20% contingency = $95.33 per installation**. Nominal
input power is **about 1.7 mW at 1 Hz**, conditional on the acquisition schedule
below. Neither acoustic performance nor power has been measured.

The [candidate configuration](../../models/configurations/ultrasonic-wind-w1.sysml)
owns design inputs, price observations and allowances. The
[native calculations](../../models/analyses/ultrasonic-wind-w1.sysml) own geometry,
reconstruction, energy accounting and cost arithmetic. The existing wired Calypso
remains the operational installation reference; W1 receives no installed credit.

The [Revision A bench board](../../cad/wind/W1/README.md) implements the
[schematic](../../cad/wind/W1/W1-Schematic.pdf) and [four-layer layout](../../cad/wind/W1/W1_Wind.kicad_pcb).
Use the [two-page probe and rework map](../../cad/wind/W1/W1-Bench.pdf)
with the [assembly BOM](../../cad/wind/W1/W1-BOM.csv). The removable links
separate the complete head, bridge VM and analog input. The four sensor
ports have independent drive and receive resistor pairs for isolation.

## What the prototype must answer

Can an inexpensive sealed ranging transducer deliver stable reciprocal timing
across a roughly 60 mm reflected acoustic path while wet, at useful wind speeds,
without exceeding the owner's under-$100 parts target?

Blue Dog's [wind requirements](../../models/vehicle/requirements/wind.sysml)
call for observations at least every second, installed speed error within
max(0.5 m/s, 5%), and direction error within 5 degrees. The existing matrix covers
2-20 m/s, headings every 30 degrees, heel -20/0/+20 degrees and intended wing
trim positions. Those error allocations remain provisional. W1 has no accepted
accuracy, wind-range, immersion or endurance evidence.

## Transducers and mechanical geometry

Select **four Same Sky CUSA-TR65-065-2200-TH68** units. The manufacturer's data
sheet identifies 14 x 9 mm, 2.92 g, 40 kHz, IP68, 2.2 nF typical capacitance,
asymmetric nominal 120/65 degree beams, and up to 1.8 ms response time. This is
smaller and lighter than the previously screened 18 mm part. Its 0.4 m minimum
ranging distance does not establish a minimum through-transmission distance,
but also supplies no evidence that this short reflected arrangement will work.

| Geometry input | W1 value |
| --- | ---: |
| Approximate outer envelope | 62 mm diameter x 50 mm tall |
| Opposed transducer face-centre spacing, d | 36 mm |
| Face-centre plane above reflector, h | 24 mm |
| Inward transducer cant | 20 degrees from vertical |
| PCB diameter | 50 mm |
| Reflector diameter | 54 mm |
| Ideal two-leg acoustic path, L | 60 mm |
| Ray angle from vertical | 36.87 degrees |
| Ray angle from transducer normal | 16.87 degrees |
| Estimated head mass / mount and cable | 50 g / 25 g |

The cant gives beam margin without depending on the broad beam's clocking datum.
All faces look downward and inward. The first comparison fixture should also
accept parallel seats; retain whichever geometry gives better wet signal and
flow error. Do not assume Calypso's element selection or calibration transfers.

Use an ASA upper cap, compliant transducer seats, a smooth flat aluminium lower
reflector and four slender diagonal supports outside the two measurement planes.
Keep the shared central reflection region clear: **no central support between
transducers and reflector**. Route the cable along a diagonal support and into
the mast below the reflector. Keep fasteners and drainage features outside the
central acoustic patch; avoid a raised rim that traps water. The printed body,
transducer seals and cable entry still need immersion and recovery tests.

![W1 layout](../../build/analysis/ultrasonic-wind/w1-layout.svg)

This is a packaging illustration, not tolerance-controlled CAD. Use a short,
adjustable masthead standoff near the rotation axis. The cap should stay clear
of the wing tip's disturbed flow. Check several heights, both tacks and trim
positions. The PCB and metal cans must be included in AIS antenna tuning tests.

## Electronics selection

| Function | Selected part | Design role |
| --- | --- | --- |
| MCU | STM32L432KCU6 | Timer-synchronised 12-bit ADC/DMA, waveform averaging/correlation, UART, low-power sleep |
| Four transmit drivers | 4 x DRV8210PDSGR | One bridge per transducer, independent nSLEEP and shared complementary PWM |
| Differential receive selector | TMUX1209PWR | Selects both terminals of the receiving element; stays powered at 5 V |
| Linear receive chain | TLV9064IDR | Differential amplifier, band-limited gain, 1.65 V reference buffer and ADC buffer |
| 3.3 V regulator | TPS7A0233PDBVR | Low-quiescent-current LDO from the supplied regulated 5 V |
| Analog power gating | TPS22919DCKR | Powers down the quad amplifier and its bias network between frames |
| Clock | ABS07-32.768KHZ-7-T | 7 pF rated load, 10 pF on each leg initially for an assumed 2 pF stray contribution |
| Interface | Four-core pigtail | 5 V, ground, 3.3 V UART TX and RX; 115200 baud |

The bridge's **P suffix matters**: DRV8210P has an explicit sleep pin. Sleep and
coast provide high-impedance outputs, allowing each element to receive. Its
100 us wake delay is included in the estimate. At 5 V the differential drive
alternates nominally between +5 and -5 V: **10 V peak-to-peak, not 150 V**.
No boost converter is selected. The data sheet's 10 V sine-wave SPL test is not
a guarantee of received level with this bridge waveform and geometry.

Fit 330 ohms in each driver lead initially to limit edge current and ringing.
Tap each transducer terminal through a separate 1 kohm receive-protection
resistor into low-leakage rail clamps before the mux. Bias floating element
terminals near 2.5 V through high-value resistors. AC-couple the selected
pair into the 3.3 V differential amplifier with additional current limiting
and clamps. Disable the mux before powering the AFE down. A 5 V-powered mux
avoids deliberately applying 5 V transmit nodes to an unpowered 3.3 V switch.
Overshoot, impact-generated piezo voltage and all power sequences still need
checking against device limits.

Start near 40 dB total receive gain, with stuffing options for gain and filtering.
A useful first network is a matched 10 kohm/100 kohm difference stage, followed
by AC-coupled gain near 11, with feedback capacitance to roll off around 70 kHz.
Buffer the midrail reference and ADC input using the other two amplifier channels.
The quad avoids relying on a weak passive midrail under dynamic gain-stage loads.
Final filter values, stability, loading and settling require circuit simulation
and measured waveforms before layout release.

Revision A MCU signal assignment

| Signal | Pins |
| --- | --- |
| Complementary timer outputs | PA8 TIM1_CH1 / PA7 TIM1_CH1N |
| Four bridge sleep controls | PA9, PA10, PA11, PA12 |
| Mux address and enable | PA4, PA5, PA6 |
| Analog rail and shot marker | PB0, PB1 |
| ADC signal | PA0 |
| USART2 TX / RX | PA2 / PA3 |
| LSE crystal | PC14 / PC15 |
| Debug | PA13 / PA14; retain reset access |

The connector inside the controller enclosure can be JST GH. It is not the
weather seal: the pigtail gland, potting/strain relief and dry termination provide
that boundary. The head does not add a radio, IMU, display or LEDs.

## Acquisition and reconstruction

1. Establish piezo bias after cold start. On subsequent frames wake the MCU
   and analog chain and check the assumed 2 ms settling time.
2. Select the receiving element while its bridge remains asleep. Wake only its
   opposite transmitter, wait 100 us, and emit eight carrier cycles.
3. Capture 1,024 samples at 1 MS/s from the transmit trigger, including the expected
   roughly 175 us acoustic arrival. Stop the transmitter into Hi-Z; leave a total
   3 ms slot before the next shot. Extend the guard if measured decay requires it.
4. Interleave E-to-W, W-to-E, N-to-S and S-to-N; repeat four times for 16 shots.
   Coherently accumulate waveforms, then estimate coarse arrival and fractional
   delay. Sweep around 40 kHz to establish a common excitation band per pair.
5. Deliver acquisition time, sequence, two velocity components, amplitude,
   correlation/cycle confidence, clipping and validity. Sleep between frames.

Reject ambiguous arrivals and bound retries to one additional frame at 1 Hz.
Never give old data a new acquisition time. On reset or loss of a usable path,
report invalid data until a new complete measurement is obtained. The host's
existing stale-data and degraded-control requirements still apply.

For the ideal flat reflector with uniform wind parallel to its surface, mirror
geometry gives L squared = d squared + 4 h squared. Using positive,
delay-corrected acoustic times, the axial component is:

u = L squared / (2 d) * (1/t_down - 1/t_up).

Using the straight-path factor L/2 would under-read by a factor d/L = 0.6 in
this geometry. The near-zero reciprocal time sensitivity is about **0.612 us per
m/s**; a 0.1 m/s change is only about 61 ns. Sample interpolation can resolve
fractions of a sample under adequate signal conditions, but the ADC rate alone
does not establish that accuracy. Determine absolute and direction-dependent
transducer/filter delays and their temperature/amplitude dependence. Correlation
alone does not calibrate them.

The head reports local sensor-plane apparent wind. The vessel must use measured
wing angle, IMU motion, lever arm and synchronised acquisition time for the desired
boat-frame estimate. Two axes do not recover an unknown vertical wind component.

## Power estimate at the 5 V head input

This budget uses input-referred currents and therefore includes the loss of the
5-to-3.3 V LDO. It does not divide the result by an assumed 90% converter efficiency.
MCU acquisition lasts 50 ms; processing and serial output follow it. The driver
and AFE energy are separate overlapping branches, rather than extra frame time.

| Contribution at 1 Hz | Estimated average mW |
| --- | ---: |
| MCU acquisition: 3 mA for 50 ms | 0.750 |
| MCU processing: 8 mA for 4 ms | 0.160 |
| Quad amplifier and bias: 2.4 mA for 50 ms | 0.600 |
| Bridge wake/drive overhead | 0.039 |
| Transducer charging and motional-load allowance | 0.064 |
| UART: 32 bytes at 115200 baud | 0.014 |
| Continuous idle/leakage allowance: 10 uA | 0.050 |
| **Nominal at 1 Hz** | **1.677** |
| One extra complete acquisition each second | **3.303** |
| **Unmeasured design allocation at 1 Hz** | **5.000** |

The same schedule gives about 8.18 mW at 5 Hz and 16.32 mW at 10 Hz. This is
not a sub-milliwatt claim and does not establish a power advantage over Calypso's
published 0.75 mW at 1 Hz. Startup, wet retries, firmware cost, leakage at temperature
and bridge output capacitance remain unmeasured. Allow 50 mA peak at the supplied
5 V connector initially. No heater is included; frost availability is unqualified.

## Parts BOM

Quantity-one USD listings reviewed 15 December 2026, plus explicit allowances.
Use cut tape, not a paid custom reel. Prices are observations, not a purchase quote.

| Item | Quantity | Extended USD | Basis |
| --- | ---: | ---: | --- |
| CUSA-TR65-065-2200-TH68 | 4 | 18.88 | DigiKey listing |
| STM32L432KCU6 | 1 | 5.75 | DigiKey listing |
| DRV8210PDSGR | 4 | 3.08 | DigiKey listing |
| TMUX1209PWR | 1 | 2.00 | Allowance |
| TLV9064IDR | 1 | 1.73 | Mouser listing |
| TPS7A0233PDBVR | 1 | 2.00 | Allowance |
| TPS22919DCKR | 1 | 1.00 | Allowance |
| LSE crystal | 1 | 1.00 | Allowance |
| Clamps, passives, decoupling and test access | Lot | 8.00 | Allowance |
| Four-layer PCB | 1 | 8.00 | Small-batch allocation |
| Housing, reflector, isolated seats, seals and hardware | Lot | 15.00 | Allowance |
| Pigtail, gland and dry connector | Lot | 8.00 | Allowance |
| Masthead standoff and attachment | Lot | 5.00 | Allowance |
| **Subtotal** | | **79.44** | |
| **20% contingency** | | **15.89** | |
| **Planning total** | | **95.33** | |

The target is per completed head and mounting parts for a few units. Shipping,
tax, tariffs, assembly labor, programming/debug tools, evaluation boards and
calibration equipment are separate. The unquoted lines need actual supplier
quotes before purchasing; contingency is not proof they will meet their allowance.
The generated [BOM CSV](../../build/analysis/ultrasonic-wind/w1-bom.csv) includes
part numbers, price bases and source URLs. On Revision A, the $8 passives
allowance must cover 81 resistors and capacitors plus ten clamp packages.
The circuit BOM now identifies those parts individually. Check actual prices
before relying on the remaining $4.67 of planning headroom.

## Evidence needed before PCB release

- Demonstrate the intended arrival with a single reflected pair. Compare a blocked
  acoustic path, disabled transmitter, direct path and reflected path to distinguish
  electrical leakage, structure transmission and multipath. Measure both polarities,
  bridge loading, gain recovery and cycle selection.
- Repeat dry, wet, after immersion and across temperature. Change gap and tilt to
  bracket tolerances. Record valid-observation availability, not just selected good
  waveforms. Use an independent calibrated flow reference for eventual accuracy.
- Integrate connector energy through startup, all shots, processing, output, sleep
  and bounded retry. Scope mux/AFE excursions during startup, shutdown and faults.
- Verify the installed airflow/heel/trim matrix and time-aligned wing/motion
  correction. Reweigh the installation and check masthead attachment, cable twist
  and AIS tuning. Execute the existing V-E-009 plan against the actual installation.

These are defined tests, not executed physical evidence. The present geometry
and component selection justify a bench prototype; they do not release a PCB,
qualify marine operation or close the installed wind requirements.

## Reproduction and technical sources

The native W1 timing, cost and energy objectives passed, together with the focused
package-organization check (one pytest case). Ruff 0.17.6 formatting and lint
checks passed. These are model/software checks, not physical sensor evidence.
Full project preparation completed for Revision A. KiCad 10.0.8 reported zero
ERC, DRC, open-pad and schematic parity issues. The exported electrical pin
list and the loaded PCB match the intended nets at 353 numbered pads.
The report preview uses the shared
Markdown renderer with review-relative links. The whole-site publication build
and full acceptance suite are not complete for this candidate.

Run preparation, the study and rendering serially from the checkout root:

```powershell
uv run --locked python -m tools.boat_analysis.cli prepare
uv run --locked python -m reviews.ultrasonic_wind.study
uv run --locked python -m reviews.ultrasonic_wind.render
```

The [KiCad archive](../../cad/wind/W1/W1-Wind-RevA.zip) opens directly.
For regeneration, use the project Python for the study and PDF guide,
KiCad 10 Python for board operations and a C++17 compiler for routing.
The commands below overwrite the candidate CAD. Preserve any manual edits first.

```powershell
$src = 'reviews/ultrasonic_wind'
$out = 'build/analysis/ultrasonic-wind'
$dest = 'cad/wind/W1'
$bin = 'C:/Program Files/KiCad/10.0/bin'
$cli = "$bin/kicad-cli.exe"
g++ -O3 -std=c++17 "$src/wind_route.cpp" -o "$out/wind_route.exe"
& "$bin/python.exe" "$src/wind_board.py"
& "$bin/python.exe" "$src/wind_sheet.py"
& $cli sch erc --exit-code-violations -o "$dest/erc.rpt" "$dest/W1_Wind.kicad_sch"
& $cli pcb drc --exit-code-violations --refill-zones --schematic-parity -o "$dest/drc.rpt" "$dest/W1_Wind.kicad_pcb"
& $cli sch export netlist --format kicadxml -o "$out/W1.xml" "$dest/W1_Wind.kicad_sch"
& $cli sch export pdf -o "$dest/W1-Schematic.pdf" "$dest/W1_Wind.kicad_sch"
& $cli pcb render --width 1250 --height 1250 --zoom 0.93 --quality basic --background opaque --side top -o "$dest/W1-Front.png" "$dest/W1_Wind.kicad_pcb"
& "$bin/python.exe" "$src/wind_check.py"
uv run --locked python "$src/wind_guide.py"
uv run --locked python "$src/package_wind.py" $cli
```

The driver exports native outputs, all model source fingerprints, runtime revision
and BOM lines under build/analysis/ultrasonic-wind. The older straight-path sanity
fixture remains a separate configuration and supplies no W1 geometry or power.
The pinned local runtime is v0.13.0, commit
df402e904b2d227aef4718b908adcf3630241706. The connected MCP's workspace/release
were checked earlier, but it does not expose a commit; use the verified local
client for these calculations.

- [Transducer manufacturer data sheet](https://www.mouser.com/datasheet/2/670/cusa_tr65_065_2200_th68-2947214.pdf)
- [STM32L432KC data sheet](https://www.st.com/resource/en/datasheet/stm32l432kc.pdf)
- [DRV8210P data sheet](https://www.ti.com/lit/ds/symlink/drv8210p.pdf)
- [TMUX1209 data sheet](https://www.ti.com/lit/ds/symlink/tmux1209.pdf)
- [TLV9064 data sheet](https://www.ti.com/lit/ds/symlink/tlv9064.pdf)
- [TPS7A02 data sheet](https://www.ti.com/lit/ds/symlink/tps7a02.pdf)
- [TI reflected anemometer example SLAA969](https://www.ti.com/lit/an/slaa969/slaa969.pdf)
- [Existing wind verification objectives](../../models/vehicle/verification/requirements.sysml)
