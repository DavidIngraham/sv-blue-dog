# Inhibited VC1 laboratory duty replay

## What this checks

Can a scheduled laboratory load reproduce the SC-01 service allowance and stop under a lost return reserve or a wet main bay? The [host test](../../projects/vessel/avionics/controller/firmware/tests/duty.rs) integrates accessory energy on a synthetic clock. The [prepared model inputs](duty-inputs.json) come from the pinned OpenSysML client. It runs outside the sailing plant, with no drive, rail, pump, hardware or power-control output.

The loaded [plant](../../projects/simulation/src/river/integrated.rs) still charges 10 W while navigation and the laboratory are healthy. The [service model](../../projects/vessel/assembly/analysis/endurance.py) budgets four 300 s laboratory windows per day. This comparison isolates the power difference. It omits travel, communication, charging, duty-switch losses, standby current, thermal limits, battery cutoff and storage degradation. A positive synthetic supply and fresh segment reviews isolate switching time. The 14-day counter cannot establish a 14-day deployment.

## Clock and observation

Use a 24-hour synthetic day, starting at the dry fixture UTC of 1,800,000,000 (08:00 UTC, local midnight at a fixed UTC−8). The slots begin every six hours and run for 300 s including warm-up. Energy is the integral of the selected payload watts over one-second intervals. A known power failure or disabled output draws no hypothetical accessory load. Loss of immersion resets warm-up while the powered accessory still draws current.

The [survey and integration assumptions](../../models/science/hull.sysml) require a nominal 0.03 m depth and five continuous seconds of powered immersion. A full second of settling is a separate condition. Readiness is tested at the start of each interval, so a cold 300 s slot can expose at most 295 whole seconds after warm-up. The normalized response time of 3 s belongs to the plant filter. There is no calibrated response tolerance or additional time-to-accuracy claim.

An uninterrupted slot is a diagnostic of timing and availability only. No switched, incomplete or uninterrupted interval has a matched reference in this test. The generator checks the native [AcceptWindow](../../models/science/mission.sysml) decision for missing reference support. No interval earns product credit. The private `service` records carry `qualified=false`, zero accepted windows and the full uncredited run, including missed and aborted windows. A sealed blank has no science schedule or science exposure.

## Results over fourteen synthetic days

| Laboratory case | Enabled seconds | Payload Wh | Scheduled seconds after warm-up | After one additional response time | Accepted windows |
|---|---:|---:|---:|---:|---:|
| Always enabled | 1,209,600 | 3,360.000 | 16,795 | 16,792 | 0 of 56 |
| Four cold starts per day | 16,800 | 46.667 | 16,520 | 16,352 | 0 of 56 |
| Fitted and disabled | 0 | 0 | 0 | 0 | 0 of 56 |
| Sealed blank | 0 | 0 | 0 | 0 | No science schedule |

The integrated scheduled load agrees with the model allowance of 3.333 Wh/day. The continuous comparator draws 240 Wh/day. The 236.667 Wh/day difference is the gross accessory sensitivity before any engineering loss or reduced science yield. Neither comparator demonstrates sufficient battery life. In particular, a supply with only 350.784 Wh usable cannot power the continuous test for fourteen days alone.

One additional 3 s response time after warm-up leaves 292 whole seconds per cold slot. That is a sensitivity to an extra wait. The plant already responds during immersion. One time constant of response to a step covers about 63% of the change, with no evidence that the residual is acceptable for a given product. The guaranteed lower bound for **valid measurements remains zero**. To schedule 300 full post-warm-up seconds would require at least 305 s of continuous power, or 308 s in the additional-wait case, before travel, settling interruptions or a reference check. Neither extension has been applied.

## Protection and interruption tests

* In the first slot, step just below the immersion threshold at 8 s, interrupt power at 16 s, lose depth at 24 s, lose an observation at 32 s and lose settling at 40 s. Only the power interruption removes one second of load. Neither missing data nor a later good observation repairs the earlier interval.
* With usable energy exactly equal to next segment plus return and reserve, the real VC1 review predicate rejects the entire second slot under [SC-006](../../models/science/requirements.sysml). A fresh synthetic positive review in the third slot applies only to that slot. No fresh sunlight or dock credit is used.
* For [SC-020](../../models/science/requirements.sysml), test confirmed main-bay ingress separately from a disconnected detector. A third run injects a stale segment review. Use real inhibited controller grants at 100 ms and synthetic PS1, W1G, N1 and both S1 feedback paths. Confirm local retrieval, zero further requests and interruption of the laboratory slot. The fault and first-loss time survive a controller reboot. Replaying boot-one observations after reboot cannot enable motion or sampling.
* Keep the edge offline through the interruption, then replay the queued records over a simulated Cat-M connection. Repeat each batch before acknowledgment and check the retained acquisition identity and service snapshot. Exclude any claim of physical nonvolatile-memory performance, station reception or automatic reauthorization.

The interruption sequence regained timing availability at 5, 14, 22, 30, 33 and 42 s and again at 43,205 s in the third window. The three scheduled slots consumed 599 powered seconds, 1.664 Wh. Only the third remained uninterrupted. No replacement window was added.

The controller replay has a separate time basis. Starting cold with independent stationary shaft readings, the real controller requests retrieval for a servo fault **3.6 s after the first grant**, before a 5 s warm-up could finish. This negative result is asserted in the test. Requested angles are never supplied as measured angles. To exercise a fault during a sample, the accessory clock instead starts with five seconds of separately simulated thermal history. No continuous sailing clearance is inferred from that setup. The synthetic control fixture uses repeated dry sensor packets and cannot qualify physical acquisition timing.

Each of the three fault cases then accumulated one post-warm-up second and zero seconds after the extra response interval. The first grant was at 5,100 ms on boot one and the retrieval request at 6,100 ms. No more shaft requests were issued. The journal retained the first loss through boot two and the powered interval stayed at six seconds (0.0167 Wh). The stale review also violated the simultaneous shaft observation requirement. Each case recovered 12 distinct private records from the in-memory edge across two controller boots, despite duplicate batches. The gateway itself remained powered in this test.

## Repeat

From the repository root, use the prepared pinned runtime. The default verification compares the checked fixture, including source fingerprints. Use `--write` only when intentionally regenerating the model-bound fixture after reviewing its inputs.

```sh
uv run --locked python -m studies.steering.duty
cargo test --locked --release -p blue-vc1-bench --features host --test duty -- --nocapture
```

The [collector instructions](rust-baseline.md#repeat-and-inspect) also set `BLUE_DUTY_REPORT` to an absolute analysis output file. Inspect `payload_duty` in the [retained results](rust/results.json). Keep the original controller and first score frozen. To consider any physical switching, first measure cold and warm starts, inrush, true standby draw, time to a reference-matched stable result versus water temperature and depth, transition failures and safe isolation after a reset. No trial or unattended operation is authorized.
