# Controlled perception architecture and frame-rate study

29 November 2026. Question: which lower-cost, controllable primary observation
architecture should be benchmarked, and what sampling/processing schedule is
consistent with the declared timing and optical assumptions?

The owner excludes Luxonis from current development. SC-04 is the preferred
bench architecture; SC-05/06 retain Qualcomm alternatives with explicit camera
support, cost and installation gaps. This is not a hardware purchase, adoption
of sensor capability, or a change to IC-01's archived geometry/battery inputs.

- [Candidate definitions](../../models/configurations/perception-architecture.sysml)
- [Timing and motion hypotheses](../../models/configurations/perception-timing.sysml)
- [Native analyses](../../models/analyses/perception-architecture.sysml)
- [Engineering interpretation](../../docs/archive/reference/sensing-configurations.md)
- [Source register](../../evidence/sensing/2026-11-29-architecture/sources.json)

Run `uv run python -m reviews.perception-architecture.run` from the repository
root in the prepared pinned environment. The thin runner executes `sc04`, `sc05`,
`sc06`, `Timing`, `OpticsAndMotion` and `Workload` against one native model, and
writes `build/analysis/perception-architecture/results.json`. The receipt includes
source fingerprints, model hash, runtime revision, outputs and objective verdicts.
It contains no Python engineering equations or duplicate expected answers.

Native `MarineEnergy::ElectricalLoad` owns bus conversion; existing mission
energy calculations own differential withdrawal and nameplate equivalents.
The encounter-envelope calculation owns response distance. New SysML calculations
own camera tiling, projection, sampling and motion sensitivities. Nominal port
counts and field overlaps are necessary architecture checks, not installed
coverage guarantees. Passing arithmetic/input objectives does not qualify sensing.

The pipeline's three-frame confirmation, two intervening misses, 0.2 s delay,
sensor/node power targets, camera rotation and usable-range inputs are explicit
hypotheses. Nothing converts them into measurements or owner-approved acceptance
criteria. The timing screen includes worst sampling phase; repeated/correlated
misses can invalidate its bound. First detection is delivered before class/track
confirmation. Unknown observations retain the current conservative-class policy.

The 600/650/700/750/800 m fast-encounter sweep reuses explicitly historical motion,
clearance and contingency assumptions to show range/FPS sensitivity. A negative
sampling budget is reported as unsupported, not an infinite-rate solution. The
class-specific acceptance gate remains open. Pixel counts are geometrical
illustrations, never detector recall or classification evidence.

SC-04/05 use two direct-CSI processing nodes; SC-06 uses three. Published camera
support is separate from verified simultaneous streams and NPU integration.
RUBIK Wide-camera support is explicitly unresolved. A processor's camera count
does not supply carrier connectors, driver/ISP tuning or a complete pipeline.
Full RAW10 traffic is kept local because it exceeds a 1GbE link; fusion exchanges
timestamped tracks/health. Recovery independence, night operation and metric
ranging remain unclosed engineering responsibilities.

Price totals include only named boards/accelerators/cameras. RUBIK's board price
is a historical launch basis, not a current quote. Power scenarios include each
new host once, with storage/network/cooling in its target and camera power separate;
they replace the old sensing increment and retain the existing base/wind load.
No OAK processor, extra Pi host or powered hub is counted. No zero consumption
is assigned to unresolved installation/recovery equipment. A common hardware
measurement is still required before comparing real power efficiency.

Validation scope is preparation, native execution of the six studies, Python
format/lint and affected documentation checks. No detector was trained or run on
physical hardware, and no full acceptance or coupled-resizing campaign is claimed.

Completed checks: required model preparation passed; all six native analysis
objectives held; repository Markdown links passed (0.87 s); pinned Ruff passed.
The revised sensing article was rendered with the existing publisher to
`build/analysis/perception-architecture/sensing-configurations.html`.
Model hash: `d92c8534f58fe202b09e8f93bb41131a7f9e71aa2ed895f9849353e3eeaa01d8`.
IC-01 source SHA-256 remained
`47e6fe3c0724065b28d115f1d1f4d7f05f42c01ba34739c3d73d7306b5a7c8d2`.
