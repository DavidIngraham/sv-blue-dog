# Can motion identify aerodynamic roll load without W1G?

25 December 2026 · virtual diagnostic review · SC-01-PV2-960 and SC-01-PV2-960-BLANK

I would keep the [observer](../../libraries/autonomy/src/roll.rs) out of drive authorization. In 24 fresh Swell launches with the acoustic head disconnected, the observer indicated a direction in 31 of 901 overlapping windows. One indication had the wrong sign. At Koberg Beach, draw 21, the imposed wind was zero and the estimate reached −5.79 N·m against +0.08 N·m of simulated sail torque at 4.25 s. At 12 m/s imposed wind, only 26 of 86 windows with actual torque magnitude above 5.5 N·m had an indication. An uncertain reading cannot establish that the sail is unloaded.

## Method and scores

Use the [virtual profile](../../models/configurations/gorge-waves.sysml) on six starts with both drives off. The [driver](roll_observer.mjs) samples the simulator at 50 ms intervals for up to five seconds per launch. For each distinct observer capture it integrates the sail moment over the same trailing window. Count output windows, with longer surviving runs contributing more. The mean absolute errors include uncertain and wave-limited estimates. The [fit](roll_fit.py) also calibrates a single gain on sine of heel for comparison.

| Group | Launches | Windows | Heel error, N·m | Observer error, N·m | Above deadband | Indications after wave check | Wrong sign | Indicated with actual magnitude below 1 N·m |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gain fit | 48 | 1,673 | 1.344 | 1.022 | 75 | 61 | 0 | 0 |
| Mosier calibration | 16 | 556 | 1.188 | 0.905 | 30 | 28 | 0 | 0 |
| Two comparison sites | 32 | 1,227 | 1.336 | 1.041 | 40 | 24 | 0 | 1 |
| Wave check development | 24 | 852 | 1.735 | 1.646 | 68 | 46 | 0 | 0 |
| Fresh Swell seeds | 24 | 901 | 1.654 | 1.355 | 48 | 31 | 1 | 2 |

The first four groups informed the method. The vertical acceleration check blocked all six spurious crossings during the Memaloose Island reversal on draw 16. The last group uses new seeds and the same plant. The 1 N·m column is a descriptive count of small actual loads. Next compare against a synchronized mast-base balance in supervised turns and waves as described in the [validation plan](../../docs/validation-plan.md).

## Reproduction

From the repository root after building the site to `build/analysis/roll/publication`, run in PowerShell 7.4 or later.

```powershell
node studies/steering/roll_observer.mjs build/analysis/roll/publication/fleet > build/analysis/roll/samples.json
uv run python studies/steering/roll_fit.py build/analysis/roll/samples.json
```

The trace records calibration, seeds, configuration identities, runtime and artifact digests. OpenSysML revision `df402e904b2d227aef4718b908adcf3630241706`. SHA-256 for this run follows.

| Input | Digest |
| --- | --- |
| gorge-waves.sysml | `dd6fdfef2d8f92a612b136dab696f4bd14627d5a42b5447e912b30e6a825730c` |
| roll.rs | `3ac16543a44ed43b3084ae243b59fe9e740a4a36e99b20aabbeb1ddf4ce7a6b9` |
| roll_observer.mjs | `bd58b02d6c4df73c75a0d65c506614bc9335a4589d47793432faaacbe42e31fb` |
| roll_fit.py | `3ba35da870a3aac1fdb2a125fe05bf19ffb010fb3fde46c8667517dc451ae53c` |
| Solver | `d70a7a5c3105d98404ba8460a639d23a0fb8c864b4d7a983119ffff0d9fd2440` |
| Cartridge | `16c893715355facf764faefbe01f39b6bc0512b8a4c023e50c59216819cd3b33` |
| Platform | `4de4ac7985ef2d3ed2115ea6332c137047320605250fc386a3065605fb64aa43` |
