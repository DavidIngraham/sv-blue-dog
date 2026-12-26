# Following-sea trim check

25 December 2026 · SC-01-PV2-960 · virtual departure only

The question is whether a downwind gust should cause a large shaft reversal while the boat is rolling. The comparison keeps the new [regional wave forcing](../../models/configurations/gorge-waves.sysml) in **both** runs. Changing the sea and the controller in the same comparison would confound their effects.

The [driver](swell_trim.mjs) runs the delivered trial with compensated W1G paths, the original launch trim and the six chart origins in fleet order. Slot indices begin at zero. Add 101 per slot and 7,919 per draw to the site's base seed. Draw zero was used for tuning. Each departure aims 80 m east. End the comparison at 60 seconds or at the first withdrawal, including a boundary violation. A separate exercise leaves the boat in Hold for seven seconds before screening an objective. Neither exercise sends radio traffic.

## Observations

The corrected run reduced root mean square heel from 34.6° to 17.5° over 671 paired samples. On draws one through three alone, the change was from 33.7° to 19.4° over 437 paired samples. Seventeen of those eighteen departures had lower root mean square heel. These samples are correlated within a departure.

Both pilots stopped short of 80 m in all 24 attempts. The control had 17 stale and seven domain stops. With the correction 23 runs stopped with a 1,100 ms old wind solution and one crossed the domain limit. In twelve of the stale runs the simulated head had rejected no attempts. Every one of those twelve had at least two samples outside the flow-angle envelope in the simulated air. That count alone cannot distinguish a receiver rejection from a transport delay. Retain the capture times, path measurements, receiver decisions and reference angles together in a moving-head test.

The December run used OpenSysML `df402e904b2d227aef4718b908adcf3630241706` and Node v24.24.0. The cartridge SHA-256 was `862bcb2959ce44ce6ba3efd9a35552c2bc980cbaa0938b3bc3ccbd77b2fdb632` and the driver SHA-256 was `5ff860049984a80469f9764fbdc4636940fbea758bba6be8968ebd9d65262a25`.

## Reproduce the comparison

Use the packaged site from the publishing build and the retained pre-change river module. The original control binary has SHA-256 `9d0a4cee3ebfbc576809c9826f6a81376db3decef64a7374a6f3d5a0c2af380f`. The trial binary has SHA-256 `59a57ccdbb57352692a29edc92cf2816e14f3ac293df4386afdb50b310326b8c`. Check both digests before attributing the results to this comparison. Without the control binary, run the current departure and Hold checks alone.

```powershell
$o = "build/analysis/swell"
$f = "$o/publication/fleet"
$env:SWELL_PLANNED = "1"
node studies/steering/swell_trim.mjs $f "$o/control.wasm" 4 > "$o/control.json"
node studies/steering/swell_trim.mjs $f - 4 > "$o/trim.json"
node studies/steering/compare_trim.mjs "$o/control.json" "$o/trim.json"
$env:SWELL_PLANNED = "0"
node studies/steering/swell_trim.mjs $f - 4 > "$o/hold.json"
```

Each JSON records the solver, cartridge, driver, adapter, weather and runtime identities. The [comparison](compare_trim.mjs) pairs enabled frames at identical times from the same draw. It pools absolute heel squared over those frames and counts command changes exceeding 90° between consecutive 100 ms samples. East progress is the sum of offsets at the last common sample of each pair. Longer runs therefore contribute more observations to the pooled heel, while the pair count gives each departure one vote. The wind head, foil response at high incidence and spray exposure need independent measurements. See the [study guide](../../docs/simulation-studies.md#can-the-wing-stay-trimmed-in-a-following-sea) for results and limits.
