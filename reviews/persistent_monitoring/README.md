# Persistent river monitoring comparison

Review date: 11 December 2026. The decision is whether weeks of station-area
observations and repeat transects justify sail-only, hybrid, solar-electric or
fixed moored concepts, and what the Gorge Challenge should demonstrate.

The [mission](../../models/missions/persistent-monitoring.sysml),
[configuration](../../models/configurations/persistent-monitoring.sysml),
[native calculations and assessment](../../models/analyses/persistent-monitoring.sysml)
and [regression objectives](../../models/vehicle/verification/regression/monitoring-cases.sysml)
identify the intended use, common assumptions and open acceptance criteria.
The existing sailing qualification policy is unchanged by this comparison.

The new execution mode reuses the passage simulator's weather history, current
direction, conceptual/candidate sailing performance and native storage arithmetic.
It adds bounded motor movement, hybrid mode selection, fixed retention, scheduled
circuits, continuous dwell, sensor outages and persistent mooring loss. Controller
turning/depowering is idealized. The common resource allowances are hypothetical;
they are not IC-01/NR-01 installation budgets or equal-mass/equal-cost designs.

The literature basis includes the methane sources retained in the
[earlier review](../methane_monitoring/README.md), plus Gentemann et al.'s ocean
observations and Yin et al.'s short station-area trials. The latter two are
transfer evidence with explicit limits, not a demonstration of river endurance.
No new methane dataset or measured flux is inferred from the motion simulation.

## Reproduction and evidence boundaries

The OpenSysML MCP workspace and executable matched this checkout and its pin:
v0.13.0, commit `df402e904b2d227aef4718b908adcf3630241706`, Go 1.27.4.
The native Python client uses that same pinned service. SysML owns energy,
reserve truncation, dwell accounting and assessment. Python owns trajectory
integration, schedule geometry and campaign orchestration.

Run the numerical commands on Linux with the pinned toolchain installed:

```sh
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.boat_analysis.mission.monitoring_study --output build/analysis/persistent-monitoring-20261211
uv run python -m tools.boat_analysis.mission.monitoring_study --refinement --output build/analysis/persistent-monitoring-refinement-20261211
```

The campaign retains native `AnalysisRecords`, raw trajectories, sampled
environment, exact model/source snapshots and hashes, runtime revision and the
selected seed, time step and weather offset. A single synthetic weather seed and
imposed events cannot estimate reliability probabilities. A completed navigation
circuit does not establish an uninterrupted or quality-accepted sampling circuit.

The Windows preparation completed, but the shared C adapter build failed under
MSVC before monitoring calculations executed: its forced-include flag and native
exported C constructs were unsupported. The Windows run passed native energy,
existing sailing integration and model-structure checks. Numerical validation uses
an isolated Linux source copy at `/home/david/bluedog-monitoring-20261211`, with the
same checksum-verified upstream archive, revision and Go 1.27.4. The original
checkout and the existing Linux validation checkout were not moved or replaced.
The Linux copy uses its matching native CLI/client rather than the MCP workspace
rooted at the Windows checkout. This is a toolchain workaround, not a dependency
pin change or an upstream contribution.

The proposed complementary Challenge track evaluates station coverage and repeat
spatial coverage separately, with longest gaps, independent measurement quality,
servicing effort and full campaign cost. Fixed-only observation is a legitimate
alternative; adding a mobile platform must demonstrate incremental scientific
value. Thresholds and formal rule changes require owner/data-user agreement.

## Retained comparison

The [48-run campaign](../../evidence/runs/2026-12-11-persistent-monitoring/provenance.json)
completed and reloaded its native records without diagnostics. All four station
concepts have 335.92/671.92 opportunity hours in the 14/28-day baselines. Sail-only
and hybrid navigate 56/112 circuits; the solar-electric concept reaches reserve
after 15 circuits, and fixed mooring has no transect capability. No station
concept completes the imposed three-day calm/cloud/current interval. These
results are conditional on the common hypothetical resources and controller.

The [eight-run refinement](../../evidence/runs/2026-12-11-persistent-monitoring-refinement/provenance.json)
halves the time step for the 14-day baseline. Station opportunity and navigation
counts remain unchanged, but hybrid transect motor energy falls by 26.5%
(1,085.72 to 798.34 Wh). Hybrid transect opportunity changes from 38.98 to 43.42 h.
These operating metrics are not converged and cannot size an installation. Stress
and fault cases were not refined. The next numerical investigation should address
mode switching and finite maneuver dynamics before a finer energy comparison.

[Linux focused checks](linux-test-summary.json): 18 passed, including the native
boundary objectives and 17 independent monitoring/adapter tests. The retained
JUnit files include native model/runtime/source provenance. The
[Windows focused run](windows-test-summary.json) passed 11 related native energy,
sailing and model-structure checks; 16 monitoring checks were blocked by the
shared MSVC adapter build, with one missing-input check passing. These are focused
checks, not full acceptance, hardware qualification or scientific validation.

The campaign's service cache accumulated many complete recorded models and caused
memory pressure during final recording. The completed trajectory and native
artifacts were retained; no interrupted run is represented as complete. Future
large campaigns should use the pinned service's bounded `-cache-size` setting.
For example, a separately managed loopback service can use `-host 127.0.0.1
-port 50061 -health-port 0 -cache-size 4`, with the numerical process's
`OPENSYSML_SERVICE=127.0.0.1:50061`. Stop that owned service after the campaign.
This controls retention of parsed models, not numerical results or policy.

## Evidence and document checks

[Evidence checks](evidence-checks.json) verify all 71 retained artifact hashes and
the 300 source fingerprints in each campaign, then read all 56 native records
through OpenSysML. Every transport-consistency objective is satisfied and every
physical-acceptance field is false. The full campaign's 300 source fingerprints
also match the current Windows checkout. This does not establish scientific
accuracy, physical endurance or numerical convergence of the hybrid controller.

```sh
uv run python -m reviews.persistent_monitoring.check_evidence evidence/runs/2026-12-11-persistent-monitoring evidence/runs/2026-12-11-persistent-monitoring-refinement
```

[Documentation checks](documentation-test-summary.json): two passed. Ruff checks
and formatting checks passed for the six affected Python files. Ten affected
articles built at `build/analysis/persistent-preview`; browser review confirmed
the native modality table, numerical comparison, convergence warning and link to
the current assessment. This article-only preview omits the full site's generated
numerical assets and unmodified pages. No full acceptance, publication, commit or
deployment was performed.
