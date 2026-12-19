# Traffic observation architecture and frame rates

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

I want direct control over image capture,
processing and evidence, at a lower hardware cost. Luxonis smart cameras are
excluded from current candidate development. The current alternatives use bare
CSI cameras with software-controlled hosts. None is an installed or qualified
traffic-awareness system.

The [candidate model](../../../models/configurations/perception-architecture.sysml),
[timing hypotheses](../../../models/configurations/perception-timing.sysml) and
[native analyses](../../../models/analyses/perception-architecture.sysml) own the
inputs and calculations below. [Supplier sources](../../../evidence/sensing/2026-11-29-architecture/sources.json)
separate published specifications and dated prices from unmeasured study targets.
The [selected shared installation](../../../models/configurations/installation-shared.sysml) uses one Thundercomm C6490 perception companion on a custom four-CSI carrier, alongside the MCU vessel controller. The MCU owns navigation, mission state, collision assessment and actuator authority. Eight IMX708 Wide heads form opposite-orientation banks, four active at a time. The 5 W complete-host and 1.25 W per-active-camera estimates give **11.61 W** including AIS, interfaces and conversion, or **16.55 W** with retained services, lamps and wind. The [installation source register](../../../evidence/sensing/2026-11-29-installation/sources.json) distinguishes supplier interfaces from project mass/power estimates.

The C6490 SOM exposes five MIPI interfaces; the two-port RUBIK development board below does not. Four-stream IMX708 Wide support, bank switching and end-to-end workload performance still need development and measurement. Custom carrier development and module pricing remain cost uncertainties. No Luxonis or Nvidia hardware is selected. [Candidate results](../results.md) show the mass and storage consequences. The multi-node layouts below remain comparisons, not evidence that multiple primary processors are necessary.

## How little power can AIS use?

I selected the [N1 mast receiver](../../../projects/ais/cad/node/README.md) for primary traffic watch. Its STM32WL33 samples both frequencies together and decodes reports at the antenna. Four wires carry power and serial data through the moving wing. The vessel controller checks report age and receiver health before associating reports with optical tracks from the C6490.

I kept the [dual Si4362](../../../projects/ais/cad/README.md) as the performance benchmark. Its two independent receive paths let me measure how much N1 loses when one ship is much louder than another. Both designs must deliver overlapping reports without scanning.

I retained **150 mW continuously** for N1 and the extra vessel processing together. The node alone has a 35 mW target and a provisional 50 mW allowance at its 5 V connector. That leaves 100 mW for host work at the node allowance. The [power budget](../energy.md#current-candidate-budget) takes no credit for unmeasured savings.

### What the receiver owes the tracker

The Automatic Identification System (AIS) supplies reports from equipped vessels. The [proposed allocations](../../../models/vehicle/requirements/ais.sysml) cover the primary receiver through track association on the STM32. AIS-01 calls for continuous reception on 161.975 and 162.025 MHz together. A scanning receiver can miss one of two overlapping transmissions. Sleep current offers no saving during this watch.

AIS-02 covers [Class A and B vessel position reports](https://www.navcen.uscg.gov/sites/default/files/pdf/AIS/ais_data_by_station.pdf) (1–3, 18 and 19). Keep identity, channel, field validity and local reception time. The [source time field](https://www.navcen.uscg.gov/ais-class-a-reports) can indicate an unavailable time. A new serial arrival can carry an old fix. AIS-03 prevents stale or damaged reports from renewing a track. AIS-04 makes a detected outage visible to the collision assessment, including across a restart.

Blue Dog reassesses risk at least once a second under [S-102](../../../models/vehicle/requirements/safety.sysml). A [Class A vessel underway](https://www.navcen.uscg.gov/ais-class-a-reports) can report every 2 to 10 seconds. I need to measure the wait for the first transmission separately from receiver delay. For each encounter class, subtract that wait, lost-report gaps and downstream processing from the time available to establish a track. If the remainder is negative, even an instantaneous decoder cannot provide that track in time. The [encounter study](../encounter-feasibility.md) leaves class-specific limits open. Cameras still have to cover silent craft and tow extent.

### Receiver cost and continuous load

The [study inputs](../../../models/configurations/ais.sysml) and [power calculation](../../../models/analyses/ais.sysml) compare a day of continuous watch. Prices are indicative US dollars for one prototype as reviewed on 13 December 2026. They exclude the common antenna and cable, tax and shipping. Chip rows omit board assembly and support circuits. Published currents have different test conditions.

| Receive path | Price basis | Rail power | What remains to be paid for or measured |
| --- | ---: | ---: | --- |
| [Quark A024](https://www.quark-elec.com/product/a024-wireless-ais-receiver/) | $132.15 receiver | 600 mW maximum from the [manual](https://quark-elec.com/doc/QK-A026_manual.pdf#page=15) | Measure actual USB load and buffering. Reference for savings. |
| [Wegmatt dAISy Mini](https://shop.wegmatt.com/collections/frontpage/products/daisy-mini-ais-receiver) | $85 module | 180 or 350 mW | Integrate 3.3 V serial data and 5 V power. Check availability and time stamping. |
| [CML CMX7042L4](https://www.digikey.com/en/products/detail/cml-micro/CMX7042L4/9989951) dedicated baseband chip | $23.25 chip | 66 mW at 3.3 V using [20 mA typical](https://cmlmicro.com/products/baseband-processors/) | Supply two radio channel signals, filtering, clocks, control and the correct dual-receive firmware image. Confirm current in that mode. |
| **Selected** [N1](../../../projects/ais/cad/node/README.md) | Awaiting complete parts quote | 35 mW target at 5 V | Measure continuous local decoding, serial delivery and incremental vessel load. |
| **Benchmark** dual [Si4362-C2A-GM](https://www.digikey.com/en/products/detail/silicon-labs/SI4362-C2A-GM/6165741) radios | $13.34 pair | 90.4 mW at 3.3 V using 13.7 mA each | Split the antenna feed, filter, recover bits and decode frames on the vessel STM32. The [open dAISy project](https://github.com/astuder/daisy) demonstrates the principle on one radio. Dual reception needs a new test. |
| [RTL-SDR Blog V4](https://www.rtl-sdr.com/wp-content/uploads/2024/12/RTLSDR_V4_Datasheet_V_1_0.pdf) USB software-defined radio (SDR) | [$29.95 at launch](https://www.rtl-sdr.com/rtl-sdr-blog-v4-dongle-initial-release/) | 1,250–1,350 mW typical at 5 V | Add USB and host processing. Useful for recording and replay. The dongle alone exceeds the A024 allowance. |

The Mini's low-noise amplifier costs 170 mW. Wegmatt lists −113 dBm with it enabled and −103 dBm disabled, a tenfold difference in input power. The A024 manual quotes −105 dBm at 30% packet error, while Wegmatt quotes 20% for its amplified setting. I cannot rank range from those numbers. At the model's 90% conversion efficiency, replacing the 600 mW allowance with the Mini would free **6.7 Wh/day amplified or 11.2 Wh/day unamplified** before changes in host load. Actual savings depend on the A024's measured draw.

### What does the two-radio benchmark cost?

A dedicated application-specific integrated circuit (ASIC) moves decoding out of the host. The CMX7042 alone costs more than both Si4362 chips and still needs two radio paths. At the 150 mW allocation it leaves 84 mW for those paths and control. To beat the bare 180 mW Mini, its remaining radio and control electronics have **114 mW** and **$61.75** to work with. The two-radio design leaves **89.6 mW** and **$71.66**. These are break-even allowances under equal conversion and host load. Include circuit board, shielding, connectors, assembly and test in the cost comparison. For one boat even a single redesign may consume the savings. If the amplified Mini is necessary, both power allowances increase by 170 mW at equivalent reception.

An embedded SDR could sample both channels together. Tune to 162 MHz and separate the two signals at −25 and +25 kHz in software. The in-phase and quadrature samples preserve both sides of the spectrum. Check image rejection with a strong vessel on one channel and a weak one on the other. A [CMX994A direct-conversion front end](https://cmlmicro.com/Content/Downloads/CMX994_994A_994E_994G_ds.pdf#page=54) illustrates the difficulty. Its 42 mA low-power receive point with phase correction off consumes about 139 mW at 3.3 V. At the selected allocation that leaves about 11 mW for omitted bias, clock generation, conversion to digital samples and processing. Confirm usable filter bandwidth and image rejection in that mode before laying out a board. Chip pricing and processing load remain open. N1 integrates this processing on a different chip.

### Would an amplifier compensate for a short antenna?

The dual benchmark can accommodate a bypassable low-noise amplifier between the filter and splitter. N1 has neither a splitter nor an external amplifier. The [receiver simulation](../../../projects/ais/analysis/README.md) uses the [KiCad circuit](../../../projects/ais/cad/README.md) and measured splitter data. Both passive paths lose about 4.6 dB. A 15 dB amplifier improves the modeled weak-signal threshold by 7 dB in quiet conditions. With input noise 10 dB above thermal, the improvement falls to 2.6 dB.

The antenna can matter more. At 162 MHz a half wavelength is about 0.93 m, close to the 0.97 m span of the IC-01 wing model. A mast antenna with 50% radiation efficiency and modest mismatch would beat an amplified 1% compact antenna by about 11 dB, even with the mast receiver unamplified. Both efficiencies are examples. The available straight run, conductive structure and wet installation could change the result.

For the dual benchmark I would test 12 dB of gain first. At a nominal 2.5 mA that uses 8.25 mW of the 150 mW allowance and leaves 51.33 mW after both radios for the remaining circuitry and STM32 work. The present filter passes 156.8 MHz almost as readily as AIS. I need to check whether stronger nearby transmissions mask weak reports when gain is enabled.

### Could one radio listen to both AIS channels?

The [40 × 24 mm N1 board](../../../projects/ais/cad/node/README.md) places the radio and processor on a single chip, with two wire arms at the top and a four-pin power and serial connector at the root. Its routed design passes KiCad checks. Continuous decoding and the proposed 35 mW input still need a working prototype.

The [single-radio experiment](../../../projects/ais/analysis/single/README.md) digitizes both channels together and separates them in software. This would remove the passive splitter. Both signals then share the gain setting, so a nearby ship can hide a weaker report. I would test the STM32WL33 with its tuning shifted 12.5 kHz below the midpoint and compare it with the dual receiver under identical conditions. The [hand-reflow plan](../../../projects/ais/cad/node/production.md) defines the first build and measurements.

### Can the antenna and both radios share a mast board?

For comparison with the N1 wire dipole, the W1 concept fits a **600 × 24 mm AIS strip** into printed guides in the wing beside the spar. The upper 400 mm is the vertical radiator. The lower 180 mm serves as the return conductor and carries both receivers, splitter and supply. The remaining 20 mm covers the ends. A separate tray across the spar could carry LTE and ExpressLRS.

![Trial board locations on either side of the spar station](../../figures/ais-wing-section.png)

The [KiCad W1 prototype](../../../projects/ais/cad/wing/README.md) turns the AIS board 90 degrees about its vertical axis. The colored areas show assumed populated dimensions. Dashed outlines include 3 mm per face. The board centers are 266 mm apart along the chord, each 5 mm inboard of its calculated limit. Check the mated header, actual wing guides and simultaneous reception before fixing the printed slots.

![Single-board mast receiver concepts and the modeled cost of shortening the radiator](../../figures/ais-mast.png)

The [antenna trade study](../../../projects/ais/analysis/mast.md) compares 19 thin-wire geometries. The 600 mm straight option came within 1.8 dB of the long dipole reference. On a 450 mm board a custom winding and straight tip could recover much of the difference. Its tuning changed substantially when I refined the model. A flat zigzag trace bought only about 0.3 dB over the straight 450 mm version.

I would compare the [150 mm F3 folded prototype](../../../projects/ais/cad/foil/README.md) to the [171 mm F2 reference](../../../projects/ais/cad/folded/README.md). Each uses two [Taoglas HA.10.A springs](https://cdn.taoglas.com/datasheets/HA.10.A.pdf#page=11), a root-facing header and optional shields. The [installed simulation](../../../projects/ais/analysis/counterpoise.md) puts F3 within 0.66 dB of F2 in the modeled dry and wet wing. I would leave the foil off initially and check both channels with the final harness. If the wing can carry a separate 400 mm radiator, it offers a larger predicted reception margin at the cost of installation length.

### What I would measure first

Use the [planned receiver test](../../../models/vehicle/verification/ais.sysml) to replay identical timed bursts through a calibrated cable into each receiver. Count valid reports delivered on time per transmitted report by channel, input level and interfering signal strength. Record duplicates and false updates separately. Repeat with all four cameras busy and compare whole-boat bus power with the receiver path enabled and disabled. Include startup peaks and record the exact firmware, gain, antenna losses and host workload.

Then compare time to first usable track and longest track gap against independently observed encounters on the water. Reopen the choice if the receiver misses the reviewed tracking limits, exceeds the allocation or disrupts control deadlines. Compare the dual Si4362 at the same calibrated input and isolate losses in the radio, decoder and serial queues.

## Candidates with explicit camera control

| Candidate | Camera and compute arrangement | Camera/compute price basis | Main open issue |
| --- | --- | --- | --- |
| **SC-04 — two-node comparison** | Four Camera Module 3 Wide cameras; two Pi 5 2GB hosts, each with one Hailo-8L AI HAT+ and two direct CSI cameras | **$435**; one two-camera node **$217.50** | Sustained dual-camera processing, memory and power under the actual workload |
| **SC-05 — Qualcomm development contender** | Same four wide cameras; two RUBIK Pi 3 QCS6490 boards | **$498**, using a historical board price | Wide camera is explicitly absent from the supplier's supported combinations; driver/ISP validation needed |
| **SC-06 — Qualcomm supported-camera comparison** | Six standard Camera Module 3 cameras; three RUBIK Pi 3 boards | **$687**, using a historical board price | Extra board/cameras and network switch; dual-stream performance still unverified |

These are camera/compute **subtotals**, not installed prices or purchase quotes.
They exclude storage, coolers, cables, regulators, AIS, attitude interfaces,
windows/enclosures, mounts, recovery equipment, tax, shipping and development.

Pi 5 2GB has a manufacturer price basis of
[$77.50](https://www.raspberrypi.com/news/price-increases-for-2gb-raspberry-pi-4-and-raspberry-pi-5/);
the [13 TOPS AI HAT+ starts at $70](https://www.raspberrypi.com/products/ai-hat/).
Camera Module 3's manufacturer prices are
[$25 standard and $35 wide](https://www.raspberrypi.com/news/new-autofocus-camera-modules/).
The RUBIK subtotal uses its manufacturer's
[$179 launch reference](https://www.thundercomm.com/rubik-pi-3-ces-2025/); I could
not confirm a current store quote. Memory capacity and supported runtime versions
must be checked before buying a whole ring.

The Pi/RUBIK comparison boards each expose two camera connections. Their published interfaces do not establish the selected custom carrier. The selected orientation switches do not time-multiplex its four active azimuth sectors. RUBIK's
[compatibility list](https://www.thundercomm.com/rubik-pi-3/en/docs/peripheral-compatibility-list/)
supports the standard Camera Module 3 and excludes the Wide/NoIR versions.
The standard lens has 66° horizontal coverage, requiring six cameras for this
ring concept. Camera Module 3 Wide has **102° horizontal coverage**, giving
12° nominal overlap with four cameras. Its advertised 120° is diagonal.
[Camera specifications](https://www.raspberrypi.com/documentation/accessories/camera.html).

SC-04 offers control of sensor mode, exposure/gain limits, focus, crop, ISP tuning,
timestamps, inference scheduling and saved source images through
[libcamera/Picamera2](https://www.raspberrypi.com/documentation/accessories/camera-software.html).
I would calibrate and hold focus rather than let it hunt during distant-target
tracking. Hailo and Qualcomm still use vendor inference compilers/runtimes;
configurable capture does not make the entire stack open source.

## Processing in the multi-node comparisons

Each two-camera node performs capture, image processing, inference and local
track association. Short protected CSI ribbons stay inside the optical assembly.
The nodes exchange timestamped tracklets, health and selected diagnostic images
over Ethernet. One primary node fuses the observations with AIS and attitude
before delivering tracks to the primary controller. Routine raw image recording
stays local.

This partition avoids transporting full raw streams to a single computer. Two
full-resolution RAW10 cameras at 10 fps generate **2.39 Gbit/s of pixel payload**
before protocol overhead, exceeding a 1 Gbit/s Ethernet link. SC-06 needs a
network switch or another verified connection; its cost, power and mass remain
outside the subtotal. A serial/CAN/controller interface also needs an identified
implementation and budget.

Every observation needs sensor/exposure time, camera identity, calibration,
attitude alignment, class/range uncertainty and validity. Latest-frame queues
must be bounded; a backlog of old detections is not current awareness. AIS helps
with cooperative craft but cannot cover non-transmitting craft or tow extents.
Image boxes and small camera overlaps do not establish metric range or closing
speed. That measurement architecture remains unresolved.

Two primary nodes are not an independent recovery system. Losing a node loses
its observed sectors. Report blind sectors and invalidity to the existing safety
policy; an empty detection list must not become a clear-water claim. IC-01 separately selects recovery observation, control, power, antennas and opposite-orientation hardware. NR-01 instead assigns retrieval to its kayak team. Neither allocation makes a failed primary observation sector safe.

## What frame rate is actually needed?

Capture rate, detector rate, track-update rate and risk-assessment cadence are
different quantities. The current one-second risk-update obligation does not
specify a camera frame rate.

The native timing study includes the worst sampling phase. It assumes three
usable frames to confirm a track and a **0.2 s non-sampling pipeline allowance**.
That allowance includes capture age/readout, transfer, inference and fusion; it
must be measured. Two missed frames are a bounded stress case, not an assumption
that repeated glare or occlusion will clear after two frames.

| Detector rate per observed bearing | First usable observation, no miss | Three-frame confirmation | Confirmation with two misses |
| --- | --- | --- | --- |
| 1 Hz | 1.20 s | 3.20 s | 5.20 s |
| 2 Hz | 0.70 s | 1.70 s | 2.70 s |
| 5 Hz | 0.40 s | 0.80 s | 1.20 s |
| 10 Hz | 0.30 s | 0.50 s | 0.70 s |

At 5 Hz, first observation with two misses takes 0.8 s under these assumptions.
Issue an initial hazard observation before track/class confirmation and retain
the conservative unknown-class policy. Do not delay safety assessment until a
narrow class label is available. A sub-one-second confirmed track allowing two
misses needs at least **6.25 Hz** in this model; 10 Hz is a practical bench target.

The kinematic check also depends on usable detection distance. In the explicitly
historical fast-encounter sensitivity—18 m/s closing speed, 33 s after delivery,
40 m combined clearance/position allowance—a 650 m usable-track range leaves
only 0.889 s for observation. With the same confirmation/miss assumptions it
needs **7.26 Hz**. At 700 m, the necessary rate falls to **1.44 Hz**. At 600 m
there is no positive sampling budget: a faster detector cannot repair the
assumed response envelope. These distances are hypothetical inputs, not accepted
ranges; [current class allocations remain open](../../../models/analyses/class-detection.sysml).
The scenario explains why neither “1 fps is enough” nor “we need 30 fps” follows
from boat speed alone.

I would start the bench pipeline with **10 fps full-resolution capture, 5 Hz
detailed discovery and 10 Hz active-region processing**, plus a 2 Hz full-frame
overview. These are schedules to test, not proof of an operating envelope.
The proposed camera's published full-resolution mode is about **14.35 fps**;
20–30 fps requires a different mode with reduced detail. The
[published mode listing](https://www.raspberrypi.com/documentation/computers/compute-module.html)
is not evidence of simultaneous two-camera/NPU throughput.

## Exposure and image detail can dominate frame rate

The native optical calculation illustrates the limits. With the wide lens, a
one-metre frontal target at 200 m occupies about **9.3 full-resolution pixels**,
but only **1.3 pixels** after resizing the full image to 640 pixels wide. A
0.3 m feature at 100 m occupies about **5.6 pixels** natively and **0.8** after
that resize. Binning halves these native pixel counts. These are approximate
central rectilinear projections, not detection probabilities or calibrated
wide-lens edge predictions.

That is why I would investigate high-resolution horizon bands and tracked regions,
not feed every full frame through a small resized detector and assume small
targets survive. Band coverage must follow measured attitude and include the
relevant water/near-field region. It can miss hazards above or below the band;
low-resolution overview does not guarantee their detection. If attitude or band
coverage is invalid, the pipeline must expose the gap.

At **30°/s camera rotation**, a two-pixel rotation-blur allowance calls for roughly
**2 ms exposure**. Ten degrees per second allows about 6.1 ms; 60°/s about 1.0 ms.
These are sensitivity cases, not measured boat dynamics. Increasing frame rate
does not itself enforce short exposure, and pose compensation cannot undo blur
or unmodeled rolling-shutter skew. At 30°/s, the example 50-pixel association gate
would require about 21 Hz without motion compensation, versus 3.2 Hz with a
2°/s residual and the stated transverse-motion case.

An IMU-aligned pipeline, calibrated exposure timestamps and bounded shutter time
therefore matter more than requesting 30 fps indiscriminately. Short exposure
reduces collected light; the visible-light camera candidates do not close the
darkness/glare requirements. NoIR also needs usable illumination. A global-shutter
or low-light sensor remains an alternative if measured blur/noise defeats this
architecture, with its own resolution, optics, power and cost trade.

## Compute scheduling

For a four-camera ring, overlapping 640-pixel tiles require **45 windows per
full image**. Exhaustive full-frame detection at 5 Hz needs **900 inferences/s**.
That exceeds the two Hailo-8L reference rates used in the study before any host
overhead is included.

A 640-pixel-high band requires nine overlapping windows per camera. The proposed
5 Hz band search, two active windows per camera at 10 Hz, and 2 Hz overview total
**268 inferences/s**, or **134 per node**. This is about two-thirds of the retained
Hailo batch-one reference rate. That reference used a different host/link and
does not establish Pi throughput, marine accuracy or end-to-end latency.
Additional targets, networks or wider bands increase the demand. The 0.2 s
pipeline allowance cannot be credited until the actual schedule demonstrates it.

## Central NPUs and the compute budget

The native candidate screen removes the old smart-camera processing loads and
powered hub. It counts each new host/NPU once, cameras separately, AIS, a provisional
attitude interface and conversion loss. Base mission electronics and wired wind
remain; no undocumented replacement credit is taken.

| Candidate | Primary subtotal with low/high compute targets |
| --- | --- |
| SC-04 | 16.44 / 23.11 W |
| SC-05 | 12.00 / 18.67 W |
| SC-06 | 17.56 / 27.56 W, excluding its unresolved switch |

**These are unmeasured scenarios, not product consumption ranges.** The model
uses 1 W per camera, with 0.5/1/1.5 W sensitivity; 5/8 W per Pi/Hailo node or
3/6 W per Qualcomm node, including local compute, storage, network and cooling.
It does not reuse the DFI board's power as a RUBIK measurement. Cleaning/heating,
additional interfaces, lighting and independent recovery still need allocations.

The low SC-04 scenario is materially below the previous four-smart-camera
comparison, but exceeds the prior IC-01 8 W increment by 8.44 W. Over a no-harvest
24-hour sensitivity this adds **225 Wh battery withdrawal**, equivalent to about
**313 Wh nameplate or 2.23 kg** under the existing pack assumptions. This is
incremental resource pressure, not a resized feasible boat. Actual passage time,
reserve, stability, trim and installation must be reassessed with measured loads.

Bare cameras total 16 g in the four-camera concepts, but that does not establish
an installed mass saving. Two hosts, heat paths, regulators, mounts/windows,
sealing and cables need a reconciled bill of materials. The previous single-host
support allowance cannot be carried over unchanged.

## What to measure before changing the boat

Start with one SC-04 two-camera node and the same retained scenes on a standard-
camera Qualcomm node. Record actual mode, exposure, gain, focus, raw pixels,
timestamps, model weights/precision, dropped/late frames, detection misses and
false alarms, track continuity, class confusion, CPU/NPU load, rail/bus power and
sealed-case temperature. Include simultaneous cameras, memory pressure, queues,
node loss, glare, motion, low-profile targets and occupants beside apparently
empty craft. Use independently measured range and motion.

Replay the same source sequences at 1, 2, 5 and 10 detector Hz and compare the
full pipeline. Frame-level recall and latency on successful detections alone
cannot establish encounter-level timely-track performance. Apply the current
class-specific review, confidence and conservative-unknown policy; do not
invent a universal acceptance threshold.

The [measurement procedure](sensing-measurements.md) describes retained records
and the limits of the existing importer. The [acoustic alternatives](acoustic-sensing.md)
remain complementary studies. The old SC-01/02/03 and processor-only calculations
remain historical source inputs; they are not current purchase candidates.
