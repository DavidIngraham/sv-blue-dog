# Wave-coupled monitoring comparison

## Question and configuration

Does motor-sailing improve direct upriver/downriver survey progress or station
holding relative to dock-supported electric when apparent wind and wave motion
are coupled? The intended use is to locate conditional benefits and choose
physical experiments, not select hardware or establish performance in large waves.

[Native configuration](../../models/configurations/wave-monitoring.sysml) extends
the conceptual 1.2 m dock-monitoring craft. Common battery, motor, charger and
payload allowances remain unchanged. Equal allowances are not equal installed
mass, stability, cost or construction effort. [Study responsibilities](../../models/missions/wave-monitoring.sysml),
[calculations](../../models/analyses/wave-monitoring.sysml) and
[verification](../../models/vehicle/verification/wave-monitoring.sysml) connect
the comparison to the observation mission. Existing sailing qualification rules
and archived evidence are unchanged.

## Mechanism and limitations

Earth-relative wind minus ground velocity and rigid-body point velocity defines
apparent wind at the sail. A fixed trim is evaluated over each wave cycle, with
bounded attached-lift and separate hypothetical broadside-drag modes. A furled
sail is always available; the rig resistance penalty remains. Provisional keel
and heel authority limit sail force, and RMS lateral force determines induced
drag. No sail thrust is credited in zero earth wind from imposed motion alone.

The speed solve combines net sail and motor thrust against hull and wave
resistance. Geometric propeller immersion and axis projection reduce effective
thrust; bus power is charged on commanded thrust. This is not a measured
propeller map or ventilation model. Native SysML owns the governing equations;
Python owns phase quadrature, complex linear response, geometry and root search.

Local wave height is not amplified by an invented current transition. Local
earth-frame period and current determine the deep-water dispersion branch;
encounter frequency uses ground velocity. A regular wave of height equal to Hs
is a representative-cycle experiment, not a spectrum or extreme-wave estimate.
Heave/pitch/roll transfer functions use declared natural periods and damping.
They do not use the archived 1.4 m boat's BEM coefficients. Period/damping brackets
are hypotheses, not measured confidence intervals. No surge oscillation, yaw
control, full lateral/roll equilibrium, aeroelastic lag, sail-induced damping,
slamming, wave breaking or ventilation recovery is resolved.

Model guards check wave dispersion/steepness, angular motion, deck contact and
force closure. A calculation outside those guards is diagnostic only. The sail
is furled when its root clearance fails. Observation eligibility has additional
provisional tilt and vertical-acceleration limits at the response origin; it is
not an installed-instrument or chemical-quality verdict. A failed numerical
domain guard in a dock cycle terminates the screen, not a physical failure test.

Both river directions and station holding are compared. Direct survey headings
are maintained; this is not a tacking/routing optimizer. Dock simulations retain
finite heading slew, return reserve, capture/retry state and charging. They use
constant paired weather and zero PV to expose propulsion/shore-energy differences;
they are not seasonal reliability estimates. Capture remains a provisional
envelope, without relative dock/vessel motion or contact mechanics.

## Reproduction and evidence scope

Completed on 12 December 2026:

| Campaign | Native assessments | Retained evidence | Native replay receipt |
| --- | ---: | --- | --- |
| Operating map | 840 | [Manifest](../../evidence/runs/2026-12-12-wave-monitoring-map/provenance.json) | [Replay](map-checks.json) |
| 24/48-phase comparison | 96 | [Manifest](../../evidence/runs/2026-12-12-wave-monitoring-refinement/provenance.json) | [Replay](refinement-checks.json) |
| Individual parameter/motion sensitivity | 864 | [Manifest](../../evidence/runs/2026-12-12-wave-monitoring-sensitivity/provenance.json) | [Replay](sensitivity-checks.json) |
| 14-day dock cycles | 16 | [Manifest](../../evidence/runs/2026-12-12-wave-monitoring-cycles/provenance.json) | [Replay](cycles-checks.json) |
| 30/15-second cycle comparison | 8 | [Manifest](../../evidence/runs/2026-12-12-wave-monitoring-cycle-refinement/provenance.json) | [Replay](cycle_refinement-checks.json) |

All 1,824 native consistency assessments replayed successfully. Native physical
acceptance is false throughout. The [comparison](comparison.json) records continuous
changes and flags, and [timings](timings.json) identify the campaign execution costs.
The [48-test receipt](focused-tests/summary.json), JUnit files in that directory,
and [test sources](test-source-snapshot.json) retain focused software evidence.
Full acceptance and deployment were not run.

The [ten-page preview build](preview-build.json), [two documentation checks](documentation-tests.json)
and [scoped rendered-link/image check](preview-checks.json) passed. The latter
checks 122 rendered links and seven local images, and explicitly lists articles
omitted from the preview; it is not a complete-site link test. The preview copies
authored image bytes locally because new uncommitted figures do not yet exist at
the publishing build's Git-pinned image URLs. No publishing behavior was changed.
The study table, reading sequence and comparison figure were visually inspected.

The [study article](../../docs/simulation-studies.md#waves-apparent-wind-and-the-assistance-envelope)
interprets these values. The strongest illustrative case is 0.8 m/5 s upriver
waves, 0.8 m/s current and 8 m/s west wind: 0.8 m/s progress at 49.2 W assisted,
versus 0.695 m/s at the electric motor's 135 W limit. Weak-wind benefits reverse
under the declared sail-force and rig-drag brackets. No nominal paired case is observation-eligible for only one architecture. The 0.8 m/3 s cases are
outside the model domain. Both concepts complete the 56 long-wave transects;
the aligned-wind case saves about 2.96 kWh of shore energy, without adding surveys.

Phase refinement preserves all compared domain/observation flags; the largest
power and progress changes are 0.051 W and 0.00020 m/s. Cycle refinement preserves
circuits, provisionally observed circuits, captures and termination. Maximum
relative changes are 0.88% motor energy, 0.36% shore energy and 0.64% opportunity;
longest gaps differ by 15 s. No general convergence or physical validation follows.

The OpenSysML MCP workspace and v0.13.0 binary matched the Windows checkout and
the pin `df402e904b2d227aef4718b908adcf3630241706`. Numerical execution uses the
matching native runtime in the existing isolated Linux copy
`/home/david/bluedog-monitoring-20261211`; no dependency pin changed.

```sh
uv run python -m studies.wave_monitoring.run_campaign --prepare
uv run python -m tools.testing tests/tooling/runtime/test_wave_monitoring.py tests/tooling/runtime/test_dock_monitoring.py tests/tooling/runtime/test_monitoring.py
uv run python -m studies.wave_monitoring.run_campaign --mode map --output build/analysis/wave-monitoring-map
uv run python -m studies.wave_monitoring.run_campaign --mode refinement --output build/analysis/wave-monitoring-refinement
uv run python -m studies.wave_monitoring.run_campaign --mode sensitivity --output build/analysis/wave-monitoring-sensitivity
uv run python -m studies.wave_monitoring.run_campaign --mode cycles --output build/analysis/wave-monitoring-cycles
uv run python -m studies.wave_monitoring.run_campaign --mode cycle_refinement --output build/analysis/wave-monitoring-cycle-refinement
uv run python -m studies.wave_monitoring.check_evidence evidence/runs/2026-12-12-wave-monitoring-map
```

[run_suite.py](run_suite.py) runs all five campaigns and replay checks serially
under a fresh `--prefix`, then writes the comparison and timing receipts.

The wrapper owns a bounded-cache pinned loopback service and shuts it down on
completion or failure. Preparation, tests, campaigns and publication checks run
serially. Two early preparation attempts were interrupted when their source
inputs were superseded; they are not counted as completed checks. The subsequent
app update interrupted another preparation. The completed [preparation receipt](wave-preparation.json)
identifies the validated source snapshot; the run summary records the preparation outcome.
Per-row model recording was profiled at about 12 s per row. An attempted native
index-sweep transport left inherited inputs undecided, so those incomplete
attempts are excluded. Direct native AnalysisResult export and fresh native
replay are used for the completed campaigns; no substitute verdict engine was added.

The runner refuses existing output directories. Each campaign retains raw
diagnostics, a CSV inspection table, native AnalysisResult reports, exact input
bindings and source/model snapshots, runtime/kernel identity and artifact hashes.
The replay checker executes every saved assessment against its original model.
Earlier dock and undocked records retain their original assumptions and provenance. A native
consistency verdict does not accept physical feasibility or scientific data.

[Retention checks](retention.json) verify copied artifact bytes and source parity.
The runner's module docstring was corrected after execution to name AnalysisResult;
Python syntax excluding that docstring is identical to the executed snapshot.
The [presentation render](presentation.json) uses the archived table and unchanged
plot function with smaller category labels; the original campaign figure is retained.

## Physical evidence that could change the comparison

1. Weigh both installed arrangements and identify CG/inertia, righting response,
   towing drag and thrust/power versus advance speed, including the furled rig.
2. Measure free decay and wave response amplitude/phase, then synchronize mast
   wind, IMU, water speed, GNSS, sail/rig load, electrical power and propeller
   immersion in following, head and oblique waves. Check actuator duty and
   ventilation/re-entry; validate on cases not used to tune coefficients.
3. Measure instrument response, intake entrainment and motion bias against
   independent references. Concentration and flux products need separate tests.
4. Measure local joint wind/current/wave histories and dock-relative motion,
   then conduct paired repeat sorties with a fixed reference, recording missed
   observations, charging, maintenance and human intervention.

[Peer-reviewed sources](../../models/evidence/wave-monitoring.sysml) support the
coupling and test mechanisms; they do not calibrate this craft. Challenge scoring
should compare accepted products, both route directions, gaps and full campaign
cost, with propulsion left open until those measurements justify a choice.
