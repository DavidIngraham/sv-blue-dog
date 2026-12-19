# IC-01 traffic-compute evaluation

The [29 November full-architecture study](../perception-architecture/README.md)
supplies the current shortlist and owner exclusion of Luxonis. This dated review
retains the earlier processor-only comparison and its original assumptions.

Review date: 28 November 2026. Decision: which primary perception architecture
deserves a marine-image/power benchmark before changing the candidate's battery,
mass allocation or sensor capability assumptions? No hardware selection is made.

The existing source of truth is [SC-01/02/03](../../models/configurations/sensing-equipment.sysml):
Luxonis RVC2 inference at each camera, with a Pi4 host. IC-01 does not specify
Nvidia. Its additional 8 W allocation is a provisional lump, not an installed
perception bill of materials. This evaluation uses IC-01; IC-02's separate
appendage revision is not adopted or mixed into the study.

## Native execution and reproduction

- [Study inputs and supplier facts](../../models/configurations/traffic-compute.sysml)
- [Native analyses](../../models/analyses/traffic-compute.sysml): `Resources`, `Workload`
- [Interpretation and measurement priority](../../docs/archive/reference/sensing-configurations.md#central-npus-and-the-compute-budget)
- [Supplier source register](../../evidence/sensing/2026-11-28-compute/sources.json)

Run `uv run python -m reviews.traffic-compute.run` from the repository root in
the prepared pinned environment. `run.py` only transports native outputs and
verdicts. The receipt is `build/analysis/traffic-compute/results.json`, with
source fingerprints and runtime revision. No Python copy of the engineering
equations, expected numerical answers, or acceptance policy is introduced.

The pinned MCP workspace/runtime were checked before use: Blue Dog `models`,
OpenSysML v0.13.0, commit df402e904b2d227aef4718b908adcf3630241706.
The first native parse and both analyses succeeded. FailureAnalysis dependency
sources outside the MCP workspace were supplied inline, with their content
unchanged; the reproducible client uses the repository's ordinary loader.

## Comparison boundaries

The common optical case retains four high-resolution SC-01 cameras, streaming
and encoding, one hub and AIS. It compares four on-camera AI allowances plus a
3 W host with a central computer that replaces that host and disables those AI
allowances. Central rail points cover the **whole host/NPU/memory/storage/cooling
load**, not a chip-only rating. All scenarios use the existing conversion
assumption. The 15-to-5 W pair is a conditional architecture sensitivity, not a
measured Jetson-to-Qualcomm substitution.

The new sensing subtotal replaces IC-01's 8 W increment. Base electronics,
including separately modeled wired wind, stay in place. No base replacement
credit is taken without identifying overlapping functions. Cleaning/heating,
unselected extra interfaces and independent recovery remain open loads. Mass
of the actual boards, carrier, windows, enclosure and thermal path is unknown;
there is no invented equipment-mass saving.

Energy differences use the native production battery-withdrawal and interval
calculations. Twelve-, 24- and 48-hour exposures are sensitivity cases, not
predicted passage durations or mission deadlines. Equal reserve, motion,
self-discharge and no harvest are held across alternatives. Nameplate equivalents
use the same usable and departure fractions; mass and volume use the current
model's pack assumptions. These equivalents cannot be deducted from the 1300 Wh
candidate without rechecking stability, trim, recovery reserve, fit and sailing.
The arithmetic does not establish peak supply capability or sustained operation.

## Candidate assessment

| Option | Why retain it | What prevents a design claim |
| --- | --- | --- |
| Existing RVC2 cameras + Pi host | Actual modeled architecture; inference distributed across cameras | Workload, full installed consumption and marine detection remain unmeasured |
| Qualcomm QCS6490 | Integrated CPU/ISP/NPU; suitable first alternative for a custom multi-camera pipeline | Carrier and camera paths, Linux runtime, quantized accuracy, full workload power and thermal behavior unresolved |
| Hailo-8L + PCIe host | Dedicated efficient inference with published detector implementations | 1.5 W is accelerator-only; host and transport dominate some workloads; original Pi4B needs a different host/interface arrangement |
| Jetson Orin Nano | Useful flexible implementation/performance reference | Its published power modes are not the installed bus load; no common-workload result was measured here |

No weighted TOPS score or winner is invented. Qualcomm's manufacturer model
card and Hailo's batch-one result use different systems, runtimes and benchmark
boundaries. Their reference rates only motivate a workload screen. They cannot
establish relative marine accuracy, simultaneous power/performance or complete
track latency. The DFI QCS6490 system power specification is a different board
from RB3, with no matching workload measurement. Qualcomm mobile-phone or laptop
silicon is not assumed to be a supported embeddable module.

## Engineering conclusion and next experiment

Investigate a 5 W complete compute rail, but retain battery and geometry for now.
A low-power central NPU offers a large benefit relative to a 15 W computer and
a smaller benefit relative to already-distributed camera inference. The camera
and support floor still makes the current 8 W increment inadequate. A larger
improvement needs a combined sensor/ISP/compute architecture comparison, including
raw cameras on a Qualcomm carrier, rather than placing another NPU behind every
existing smart-camera processor.

Use the same retained marine scenes, camera detail, target truth and detector
weights on RVC2, QCS6490 and Hailo where compilation permits. Record precision
and any changed model, misses and false alarms by class/condition, acquisition
and track continuity, capture-to-track age, simultaneous four-camera operation,
recording/AIS-fusion load, bus/rail power, startup/peak demand and sealed-case
temperature/throttling. Include small/low-profile targets, occupants beside
apparently empty craft, motion blur, glare, occlusion and darkness. Verify
distance/closing-rate observability separately; object boxes do not provide it.

Compare resized images, horizon/region crops and tiled images on the same
independent scenes. High-resolution tiling increases inference count sharply;
reducing it must not silently erase the small targets that justify the camera.
Keep unknown tracks under the modeled conservative-class policy. Demonstrate the
one-second risk-update and two-second command obligations end-to-end; neither
sets a standalone acceptable camera frame rate. Primary compute improvements
provide no credit for independent recovery observation or fault isolation.

Reopen the design decision when common-workload power and timely-track evidence
are available. Then reconcile replacement loads and installed mass, choose an
admissible observation architecture and run the coupled sizing/mission study.
Full acceptance was not repeated for this preliminary trade.

Validation completed: required model preparation passed; the saved runner
executed both native analyses with no diagnostics and holding input assertions;
the repository Markdown-link check passed (0.39 s); pinned Ruff formatting and
lint passed for the runner. This validates execution and authoring, not physical
perception performance. Model hash:
`bd8ea6f1f84e3855679b046f5217ba6b03151d3d282af57ff28a2eb51d21671f`.
The IC-01 source retained SHA-256
`47e6fe3c0724065b28d115f1d1f4d7f05f42c01ba34739c3d73d7306b5a7c8d2`.
