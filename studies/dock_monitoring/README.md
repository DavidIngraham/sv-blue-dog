# Dock-supported river monitoring

Review date: 11 December 2026. Decision: whether electric or simultaneous
motor-sailing sorties from a shore-powered dock better support weeks of spatial
sampling and station-area observations. This is a sensitivity study, not a
physical selection, reliability estimate or accepted measurement capability.

The [mission and contracts](../../models/missions/dock-monitoring.sysml) allocate
schedule, guidance, capture, charging, reference and operator roles. The
[configuration](../../models/configurations/dock-monitoring.sysml) owns provisional
resources, force assumptions, geometry and envelopes. [Native calculations](../../models/analyses/dock-monitoring.sysml)
own force combination, storage, return allowance and capture admission.
[Verification](../../models/vehicle/verification/dock-monitoring.sysml) separates
executable boundary objectives from planned physical/data acceptance.

The [source register](../../models/evidence/dock-monitoring.sysml) retains Zhang
et al.'s model-sailboat tacking and Roboat III's canal docking precedent with
explicit transfer limits. Neither calibrates this boat's wave, propulsion or dock
parameters. The prior HAB/methane scientific products and evidence remain intact.

## Numerical interpretation

Both concepts share the original screen's hypothetical battery, PV and payload
allowances. The rigged concept has a provisional 1.15 resistance multiplier.
Forces combine along one heading; motor power comes from an uncalibrated
thrust-equivalent cubic map. The sail contribution is inferred from the shared
unassisted conceptual polar, not a coupled apparent-wind/lateral equilibrium.
Heading slew is bounded; acceleration, roll/pitch, ventilation, wave surfing,
rig actuator duty and real capture geometry are not modeled.

The existing persistent sea history and native WaveScreen supply directional
mean added resistance and domain checks. Local wind seas are not amplified by
an invented transition from zero current. River current is explicitly westward;
this differs from the undocked synthetic fixture. Shelter factors are continuous
with distance to the dock, but remain hypotheses. No contact or six-DOF
seaworthiness acceptance is inferred from the mean-resistance screen.

One sortie can launch per six-hour window. A transect visits start/end/start;
station sorties last at most two hours including the outbound leg. Continuous
dwell, return and charging gaps remain in the coverage denominator. A fixed
reference is an architectural role only, with no simulated observation credit.
The return allowance includes approach/retries and protected reserve, but is not
a proven reachable-set guarantee. Failed returns and capture exhaustion require
recovery; neither position nor battery is reset. Charger outage retains capture.
Provisionally observed circuits are not quality-accepted scientific records.

## Reproduction

Use the pinned OpenSysML v0.13.0 revision
`df402e904b2d227aef4718b908adcf3630241706` and matching client. The MCP workspace
and binary matched the Windows checkout and revision. Its edit endpoint refused
the existing document; the native Python editor succeeded when each edited file
was supplied as the primary source. No dependency pin or upstream PR changed.

Numerical execution uses the existing isolated Linux copy
`/home/david/bluedog-monitoring-20261211`, preserving the Windows checkout and
earlier retained evidence. The shared Windows MSVC adapter limitation remains
outside this change. Preparation, tests and campaigns run serially.

```sh
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.testing tests/tooling/runtime/test_dock_monitoring.py tests/tooling/runtime/test_monitoring.py
uv run python -m studies.dock_monitoring.run_campaign --output build/analysis/dock-monitoring
uv run python -m studies.dock_monitoring.run_campaign --refinement --output build/analysis/dock-monitoring-refinement
uv run python -m studies.persistent_monitoring.check_evidence build/analysis/dock-monitoring build/analysis/dock-monitoring-refinement
```

The campaign wrapper owns and stops a loopback pinned service with a four-model
cache. Full comparison covers 40 cases: two horizons, five profiles, two tasks
and two concepts. Refinement covers eight 14-day baseline/adverse-wave cases.
Raw weather, trajectories, events, native AnalysisRecords, model/source snapshots
and kernel/runtime fingerprints accompany completed runs. Existing output paths
are refused. A single synthetic weather seed and imposed events do not estimate
seasonal probabilities. Native consistency verdicts are not mission feasibility.

## Results and checks

The [40-case comparison](../../evidence/runs/2026-12-11-dock-monitoring/provenance.json)
and [eight-case refinement](../../evidence/runs/2026-12-11-dock-monitoring-refinement/provenance.json)
completed. Both concepts navigate 56/56 and 112/112 baseline transects. At 14 days,
electric/motor-sailing use 1,820.65/462.76 Wh at the motor bus and
1,607.57/678.51 Wh from shore. At 28 days the respective values are
3,624.71/1,631.94 Wh and 3,212.85/1,857.93 Wh (rounded). Motor and grid figures
are different accounting boundaries; do not sum them as total consumption.
The fixed reference and full dock installation are outside this energy accounting.

The imposed wave case preserves circuit counts. The 14-day motor-sailing transect
baseline has no simultaneous-thrust intervals; the 28-day baseline has only 60 s.
Station maneuvers include 1,680 s. Most modeled energy benefit is wind substitution,
not evidence of a unique simultaneous-propulsion advantage in swell. The simple
wave screen cannot establish contact, stability or sampling performance in those
conditions. Low-wind and high-resistance combined-thrust measurements remain open.

The three-day shore outage gives 53/55 completed transects at 14 days and 109/111
at 28 days. Capture unavailability terminates both station deployments after
26.83 h and three failed attempts. Transect boats are already captured at the
specified fault onset and miss three subsequent releases instead. Fault timing
is explicit and has no estimated occurrence probability.

Halving the step preserves all eight compared circuit/capture counts and
termination reasons. Maximum absolute relative changes: motor energy 0.423%,
grid energy 0.683%, opportunity 0.536%, longest gap 0.096%. This is two-step
stability, not an asymptotic convergence study. Fault cases and 28-day cases were
not refined. Earlier undocked evidence keeps its original source/policy and its
26.5% hybrid energy sensitivity; it is not relabeled by this comparison.

Required preparation passed. [Focused regression](linux-test-summary.json)
passed 33 checks: 16 dock tests (including native boundary objectives) and 17
existing monitoring tests. [Test provenance](test-provenance.json) retains the
source identities and exact test fixtures. The [native evidence check](evidence-checks.json)
verifies archived artifact/source hashes and all 48 consistency objectives,
with physical acceptance false throughout. All 308 campaign source fingerprints
also match the current Windows checkout. This is neither full acceptance nor
physical or scientific validation; no commit, deployment or upstream PR was made.

The two focused documentation checks passed; their receipt is retained in
[documentation-test-summary.json](documentation-test-summary.json). A scoped
publishing build rendered all ten affected method articles, including native
model views. Browser review checked the numerical comparison, its accounting
and qualification limits, the native concept table and the transition into the
Gorge Challenge proposal. The preview omitted unchanged pages and generated
numerical assets; this was not a full-site publication or acceptance run.
Per-file Ruff 0.17.6 formatting/lint and the whitespace check passed.
