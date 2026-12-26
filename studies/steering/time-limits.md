# How many apparent losses come from the clocks?

I revisited all 252 departures of the [antenna-corrected, minimum-speed pilot](steerage.md). These include the same six Gorge sites, weather settings and draws, with the same fixed 0.28 m² wing and 80 m downwind leg. This is a sensitivity check on the existing study. It adds no independent wave draws.

## What each cutoff means

The [Gorge comparison](../../models/configurations/gorge-waves.sysml) uses 150 seconds for an 80 m leg. That corresponds to roughly 0.53 m/s straight-line progress over the ground, or 0.71 m/s through the water in the specified 0.18 m/s opposing current, before allowing for launch time and the finish radius. The 0.65 m/s control target is a steering-speed hypothesis. Holding that speed directly east throughout gives 0.47 m/s over the ground and about 170 seconds for 80 m. A boat capable of steering can therefore miss the cutoff.

[SIM-011](../../models/verification-system/requirements.sysml) treats a simulation horizon as censoring unless a requirement sets a deadline. Censored means the outcome was still unknown. The [command boundary](../../models/science/command-boundary.sysml) separates the recorder from onboard deadlines. The chart policy used in this study carries a separate 900 s duration. The 150 s window never specified a mission need to arrive that fast. A real time-critical order would need its own deadline.

The pilot declares a non-home arrival at an estimated range of at most 3 m. The [independent scorer](../../projects/simulation/src/river/reach.rs) checks true range against the historical 4 m mark. A boat passing near the objective without making that declaration does not earn a verified arrival. Five of six arrivals on every draw is a study screen. It gives the weakest draw a veto. Neither the mark tolerance nor the screen demonstrates safety or mission reliability.

## Two separate experiments

First I extended the recording to 300 s wherever the outcome was still open. Then I built a separate simulator with only the [turn timeout](../../libraries/autonomy/src/guidance.rs) changed from 18 to 36 seconds. Both are diagnostic choices. I left the vessel implementation, mission policy, sensors, power limits and independent finish test in the checkout unchanged.

| Allowed turn time | Recording window | Verified arrivals | Recorded stops | Open |
| --- | --- | ---: | ---: | ---: |
| 18 s | 150 s | 154 | 88 | 10 |
| 18 s | 300 s | 162 | 90 | 0 |
| 36 s | 150 s | 159 | 81 | 12 |
| 36 s | 300 s | 168 | 84 | 0 |

At 150 s the current pilot had ten open departures. Six finished by 180 s. Two more finished at 222.7 and 243.6 s. The others lost wind freshness or ran out of time in a turn. With the original controller, even counting all ten as eventual successes would have capped this particular mix at 164 of 252.

Every original turn stop came on the first 100 ms control tick after 18 s. The route controller labeled 25 of these turns as tacks and six as jibes, despite the downwind objective. These are controller classifications. I would review the selected heading and wind side during large excursions before assuming that all 25 were intentional upwind maneuvers.

With 36 s available, 13 of 31 recovered enough to register a completed maneuver. Six reached the destination. The other 25 departures ended in 13 turn stops, seven domain stops, four servo stops and one stale-input stop. The six eventual arrivals completed the delayed maneuver in 18.6 to 33.0 s. The highest heel on the 31 extended runs was 76.6°. I would check whether heading error is shrinking, the rudder is effective and the boat still has clearance before considering extra time. I would retain a bounded stop.

## How much does a pass depend on the rule?

At 10 m/s and 75% of local wave height, one Hood River Bridge turn on draw 734 completed after 18.6 seconds in the diagnostic version. That boat arrived at 78.5 s. This single change took the draw from four to five arrivals and the whole setting from five to six passing draws. The original recorder already allowed ample time for the leg.

Each cell gives arrivals divided by attempts. The same seeds appear across weather settings. This mix is deliberately difficult and cannot estimate annual reliability.

| Wind and waves | Original | Longer recording | Longer turns only | Both extended |
| --- | ---: | ---: | ---: | ---: |
| 4 m/s, 6 cm | 11/12 | 11/12 | 11/12 | 11/12 |
| 7 m/s, 14 cm | 12/12 | 12/12 | 12/12 | 12/12 |
| 8 m/s, 100% | 7/12 | 8/12 | 7/12 | 8/12 |
| 10 m/s, 62.5% | 11/12 | 11/12 | 11/12 | 11/12 |
| 10 m/s, 75% | 34/36 | 34/36 | 35/36 | 35/36 |
| 10 m/s, 81.25% | 30/36 | 31/36 | 32/36 | 33/36 |
| 10 m/s, 87.5% | 26/36 | 28/36 | 27/36 | 29/36 |
| 10 m/s, 100% | 21/36 | 23/36 | 22/36 | 25/36 |
| 10 m/s, 125% | 0/12 | 2/12 | 0/12 | 2/12 |
| 12 m/s, 100% | 2/36 | 2/36 | 2/36 | 2/36 |
| 12 m/s, 125% | 0/12 | 0/12 | 0/12 | 0/12 |

The recorded stops at 150 seconds deserve separate interpretation.

* **31 turns** reached the maneuver timer. Their original outcomes describe performance under a particular controller policy.
* **20 domain stops** coincided with estimated roll above 1.1 rad in magnitude or pitch above 0.95 rad in magnitude. These are the pilot's [attitude limits](../../libraries/autonomy/src/observation.rs). A domain exit does not establish capsize.
* **20 servo stops** included 19 drive health reports of stall. The [simulated drive](../../projects/simulation/src/river/worm.rs) checks encoder progress against the requested direction over a 500 ms stall window. A stall indication justifies withdrawing the grant in this model but cannot establish a jam in physical hardware. One servo stop had no reported wing stall.
* **16 stale stops** had expired wind information. Removing a recording cutoff cannot restore that observation.
* **One knockdown** met the [simulator's tilt criterion](../../projects/simulation/src/river/sea.rs). The event occurred at 62.02 s and the batch engine reported it at the end of the run. It is separate from an unresolved leg.

I would report cumulative arrivals, arrivals by draw, open legs and cause-specific stops alongside speed, heel, drive effort and progress. The same boat can have adequate steering at one instant, miss a schedule and still require later retrieval. These trials stop at the first recorded outcome and do not establish the outcome of a subsequent rescue.

## Reproduction and applicability

The [timing archive](time_limits.json.gz) records both solver digests, the input and extended job digests, the [source study](steerage.json.gz) digest, paired outcomes and scores. The [runner](time_limits.mjs) reconstructs each job and checks the original input digest before varying the recording length. At the original endpoint it checks elapsed time, eastward position, peak heel and drive consumption. I replayed all 98 original non-arrivals, preserving the original window for definitive stops. I reran the 31 turn cases and ten initially open legs with the longer maneuver setting. All other outcomes precede either change and carry forward. The original arrival and stopping criteria remain in the baseline. A batch knockdown can be reported later than its first physical occurrence, so intermediate counts describe recorded results.

Use the exact solver and prepared Fleet inputs from the steering study. The [isolated build](turn_window.sh) copies the Rust crate to a generated directory and uses the locked dependencies. Build under Linux or WSL and run the remaining commands from the same repository root as the original trial. Use a fresh timing directory. The last two runner arguments are the zero-based shard and shard count.

```sh
bash studies/steering/turn_window.sh
FLEET=build/analysis/codesign/publication/fleet
OUT=build/analysis/timing
node studies/steering/time_limits.mjs "$FLEET" "$OUT" standard 0 1
node studies/steering/time_limits.mjs "$FLEET" "$OUT" turn36 0 1
uv run python -m studies.steering.time_score
node studies/steering/time_report.mjs "$OUT/report"
```
