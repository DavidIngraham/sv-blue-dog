# Can W105 run on the revised electronics allocation?

Yes, for a single current-model registration test. The immutable [wing selection](predictive-selection.json) belongs to the former equipment budget. Its configuration guard still rejects the newer model. The [current review](assembly_current.py) explicitly evaluates the same installation against the receiver and shared-electronics model `77cdecc5…`. The [matched campaign](worm_assembly_study.md) remains evidence on its own snapshot `8fc9b17e…`, including its three missed paired locations.

## What changed

| Quantity | Previous | Registered trial |
| --- | ---: | ---: |
| NR-01 electronics allocation, W | 17.04582 | 16.54582 |
| Perception load excluding companion, bus W | 6.55556 | 6.05556 |
| Service allowance, bus W | 4.93471 | 4.93471 |
| Nominal battery withdrawal, W | 30.45980 | 29.90424 |
| Safety hold withdrawal, W | 22.60614 | 22.05058 |
| Protected reserve, Wh | 54.25473 | 52.92140 |

The 0.5 W bus reduction corresponds to 0.556 W of battery withdrawal with the modeled 90% discharge efficiency. Service differences below 10⁻¹⁴ W are floating-point rounding. The change is an allocation assumption. No AIS receiver was added to the simulation or credited with a detection.

The review checks both sailing source inventories by digest, with seven changed sources in the old wing record and four additional receiver sources in the prior voyage. It checks the original rig input fingerprint using its original electronics value only for comparison. It then runs the native installation admission, generates the live station grid, validates the archived VSPAERO plan against the current 12 geometries and both edge solutions, and reruns the structural and static screening. It requires the entire candidate, including the mass roll-up, centre of gravity, shaft geometry, controls and both aerodynamic tables, to match W105. Sealed recovery remains unqualified. There is no new VSPAERO solve or mission-wide ranking.

The 35 ms challenger is built from the current native V2 motor grid. All job inputs apart from the listed power changes must reproduce the retained job digest. The actual voyage always uses the live values. The review checks the executed drive, electronics and health profiles, reconciles wing bus energy, and repeats the job with exact trace and metrics checks. A change to the reviewed source revision, accepted option, calibration or policy stops the test.

## Reproduce the check

From the prepared checkout, choose fresh output directories. PowerShell examples use the pinned OpenSysML service with the record cache disabled.

```powershell
$env:OPENSYSML_RECORD_CACHE = '0'
uv run python -m projects.sailing.analysis.assembly_current --output build/analysis/sailing-loop/assembly-current
uv run python -m tools.boat_analysis.cli sail beat --policy economy --seed 851640 --swell --step-ms 10 --drive-rate 1.45 --wing build/analysis/sailing-loop/assembly-current/wing.json --output build/analysis/sailing-loop/assembly-current-base
uv run python -m tools.testing projects/sailing/tests/test_assembly_current.py
```

The first command produces the **V2 worm** demonstration, `sail.html` for live sailing, `replay.html` for the native trace, and `provenance.json`, `wing.json`, `batch.json` and `results.json` alongside them. It calls the production runner and WebAssembly packager. The second command separately checks the newly admitted installation with the public **standard drive** path. It finished in 159.2 s with six cells and 69 eligible readings. The ordinary public `--worm-drive` and saved worm `--repeat` paths retain their explicit restriction to the original signed wing. Use the first command for this narrowly scoped challenger.

On seed 851640 the native V2 run finished in 159.9 s with six cells and 70 eligible readings. Its 8,636 received packets and full trace repeated exactly. The wing drew 171.75 mW on this leg, above the 150 mW mean goal. The updated electronics allowance lowered battery withdrawal from 1.36484 to 1.34017 Wh over the same leg. This single example tests registration and energy accounting. It cannot replace the full paired coverage, fault and upwind evidence.

Offline Chrome loaded both HTML files and completed the live run with the same six cells, 70 readings, healthy link and no trip. WebAssembly finished in 159.8 s and reported 176.32 mW. Cross-backend equality remains unproven. Use the native replay for numerical comparisons and the live run for exploration.
