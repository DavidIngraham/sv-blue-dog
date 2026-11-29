# Traffic observation architecture and frame rates

I want direct control over image capture,
processing and evidence, at a lower hardware cost. Luxonis smart cameras are
excluded from current candidate development. The current alternatives use bare
CSI cameras with software-controlled hosts. None is an installed or qualified
traffic-awareness system.

The [candidate model](../../models/configurations/perception-architecture.sysml),
[timing hypotheses](../../models/configurations/perception-timing.sysml) and
[native analyses](../../models/analyses/perception-architecture.sysml) own the
inputs and calculations below. [Supplier sources](../../evidence/sensing/2026-11-29-architecture/sources.json)
separate published specifications and dated prices from unmeasured study targets.
The [selected shared installation](../../models/configurations/installation-shared.sysml) uses one Thundercomm C6490 SOM on a custom four-CSI carrier. Eight IMX708 Wide heads form opposite-orientation banks, four active at a time. The 5 W complete-host and 1.25 W per-active-camera estimates give **12.11 W** including AIS, interfaces and conversion, or **17.05 W** with retained services, lamps and wind. The [installation source register](../../evidence/sensing/2026-11-29-installation/sources.json) distinguishes supplier interfaces from project mass/power estimates.

The C6490 SOM exposes five MIPI interfaces; the two-port RUBIK development board below does not. Four-stream IMX708 Wide support, bank switching and end-to-end workload performance still need development and measurement. Custom carrier development and module pricing remain cost uncertainties. No Luxonis or Nvidia hardware is selected. [Candidate results](../results.md) show the mass and storage consequences. The multi-node layouts below remain comparisons, not evidence that multiple primary processors are necessary.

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
ranges; [current class allocations remain open](../../models/analyses/class-detection.sysml).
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
