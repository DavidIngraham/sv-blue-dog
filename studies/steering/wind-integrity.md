# Wind estimation through a missed W1G reading

25 December 2026 · SC-01-PV2-960 · simulation only

This check exercises [FleetWindIntegrity](../../models/configurations/gorge-waves.sysml) in the [Swell departure](../../docs/simulation-studies.md#can-heel-help-when-the-wind-head-loses-the-flow). It uses a preplanned 80 m route. No launch, clearance, sensor accuracy or recovery claim follows from it.

## What constitutes evidence of load?

The [onboard observer](../../libraries/autonomy/src/sonic.rs) transforms the most recent accepted horizontal wind into the moving rig and head frames. The head projection accounts for the installed shear factor. Both projections subtract translation and angular velocity crossed with the appropriate lever arm. The model assumes negligible vertical true wind. It cannot observe a sudden wind shift during a dropout.

I require two accepted directions within 20° and one second of one another, the latest speed at least 9 m/s and initial flow normal to the wing at least half the horizontal apparent speed at the rig. At least 300 ms of distinct poses must show 20° heel to the same side, including a one-lease projection. These are candidate screening choices. An exposed wing can feather during the roll. It cannot establish a new high-load event on stale data. Righting moment, wave torque and the aerodynamic polar are too uncertain to infer a unique speed from heel.

The [controller](../../libraries/autonomy/src/lib.rs) uses the projected wind for feedback only while the direct observation is fresh. A qualified high-load excursion permits an already sailing boat to wait passively past one second. The last capture expires at two seconds. A trip, location uncertainty, traffic threat, loss of reserve or projected exit from the tilt domain precludes the wait. A missed or rejected reply earns no observation credit. The coast ends without a drive grant unless a new accepted solution and all other prerequisites are available.

## Repeat the check

Run on the packaged site. Use the same cartridge in each comparison. The driver records the solver and adapter fingerprints, runtime revision, installed profile, backend, policy, site and seed. It scores simulator truth only after the controller has acted.

```powershell
$o = "build/analysis/wind-integrity"
$f = "$o/publication/fleet"
$env:WIND_BACKEND = "Compensated"
$env:WIND_CONTROL = "1"
node studies/steering/wind_integrity.mjs $f 8 > "$o/strict.json"
$env:WIND_CONTROL = "0"
node studies/steering/wind_integrity.mjs $f 8 > "$o/assisted.json"
foreach ($backend in "Firmware", "Behavioral") {
    $env:WIND_BACKEND = $backend
    node studies/steering/wind_integrity.mjs $f 4 > "$o/$backend.json"
}
```

For the 48 matched departures the site order determines the slot. The seed is the installed seed plus 101 per slot and 7,919 per draw, starting at zero. The first four draws per site are shared with the trim experiment. Draws four through seven exposed a case where waiting allowed the hull to cross the tilt limit. The current guard projects pitch and roll over the next 150 ms before and throughout a wait. Treat the entire set as development data.

Count one gap per continuous run of coast samples and a recovery only when the drives actually regain permission. Record stops and boats that never started. For mean absolute error, select the same coasting samples for the projection and the held capture. Wrap each direction difference into ±180°. The reference is horizontal apparent wind at the moving rig. Observations within a gap are correlated. The estimate remains diagnostic during the wait. A 5° comparison here does not qualify the installed observation chain.
