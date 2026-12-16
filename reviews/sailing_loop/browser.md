# Can one river model drive browser trials and native batches?

**12 December 2026 · Partial virtual evidence for SIM-022, SIM-023, SIM-026, SIM-027 and SIM-028.** [Launch instructions and equations](../../packages/sailing/README.md) · [Model objective](../../models/verification-system/sailing-loop.sysml) · [Results and fingerprints](browser-results.json)

I use the same Rust binary source for both targets. The browser receives the model-derived configuration and a v1 job, then computes the trajectory locally. Native runs omit Three.js, all graphics, browser calls and per-frame trace construction in batch mode. Neither target runs a replacement SysML evaluator. The broader campaign studies and the C++ sensor-renderer direction retain their own responsibilities.

## Measurements

- The [offline Chrome check](../../packages/sailing/replay/check.mjs) exercises a local file with networking disabled. It pauses, changes cameras and viewport, rewinds, resumes and launches an ensemble run with GNSS loss, seed 812, 0.10 m wind sea and 0.12 m crossing swell. Telemetry marks the two independent mast coordinates. The 20 ms browser job and native re-execution agree on all 267 frame times and control modes, 998 packet capture and arrival times, and five eligible sampling times. Peak position disagreement was below 10⁻¹² m. The team request at 11.6 s is followed by 11.35 m drift before scoring ends at 26.6 s. Actual rescue is outside the model.
- [Focused tests](../../tests/tooling/runtime/test_sailing_loop.py) compare native and WebAssembly calm, rough, crossing and fault runs, including restart and out-of-order rejection. They check the centre mesh vertex against Rust and offset vertices against the direct phase sum. Shifting the debug clock by 50 ms fails the parity check. Submitted geometry is sampled before rasterization. The screen image, optics, real-time frame rate and GPU precision remain unqualified.
- The two independent spectral systems use 64 modes each. Tests check each retained variance against Hs²/16, component dispersion, peak enhancement, unaffected first-system phases when enabling swell, and rejection of blocked propagation. The energy-weighted mean intrinsic frequency differs by less than 1% between 128 and 256 modes per system in the test. This is a moment check. It does not establish convergence of angular spreading, high-frequency accelerations, short individual trajectories or camera pixels.
- One 336-job pass at 20 ms took 40.219 s on one worker and 11.234 s on four, a **3.58×** throughput improvement for 17,657.5 simulated seconds. The driver measured local release execution including WSL launch, serialization and decoding, excluding compilation and native model loading. Timing is a single observation on this workstation. All ordered job, metric and trace fields repeated exactly across workers. The former coarse-grid rough trace also reproduced with the legacy job format.

## Engineering interpretation

The [earlier trial](README.md) and this comparison share 14 scenario families, six held-out seeds, two control policies and two plant brackets. Here I prescribe a peaked local sea plus a separately phased swell from another direction, with no shore charging. The comparison changes both spectrum and sea state. It cannot attribute differences solely to enhancement. The set deliberately overrepresents faults, so pooled outcomes are not field probabilities.

At 20 ms, 136 finish, 183 request retrieval, 12 collide and five time out. All collisions occur in the blind control. Its other 12 crossings come within 5 m. The 24 crossings with observation service have minimum modeled clearance 8.42 m. Only the injected low-reserve cases consume protected energy. The lowest margin is −0.096 Wh. Maximum drift after request reaches 20.8 m. An intervention is counted at the request.

There are 6,288 motion-eligible instants among 9,010 attempts, 1,139 of 2,016 possible cells visited at an eligible instant, 123 runs covering every cell, and a median longest gap of 134 s including the unobserved tail of each trial. Mean run cross-track RMS is 3.96 m. No accepted water samples can be inferred. Each controller finishes five of six nominal rough trials, but reaches all six cells in only two of those runs. I would measure local wave spectra, wing moments and low-speed steering response before relying on the sailing results.

**Time resolution matters.** Repeating all 336 at 10 ms preserves terminal types, collision and near-miss flags, fault reasons and eligible cell sets. Nine end times, one request time, five sampling histories and two deck-contact flags change. The separate 36-run development refinement shows both rough jobs finishing at 47.6 s with a 20 ms maximum step and 47.8 s at 10 and 5 ms. The unequal endpoints differ by 0.25 m and 0.622°, exceeding the inherited 0.5° demonstration comparison. All twelve 10-to-5 ms pairs preserve the scored events checked by the [refinement procedure](summarize.py), with maxima of 2.92 mm and 0.00142°. Use 10 ms for interactive investigation and check finer resolution at decision boundaries. The default 20 ms batch grid remains a screening tool.

## Reproduce locally

Use the [dependency setup](../../packages/sailing/README.md) first. Chrome and Node on the host are needed only for the UI check. Use fresh output names in a new run and preserve existing evidence. The [review script](portable.py) expects the directory names below, checks source and artifact digests and regenerates the review JSON.

```sh
uv run python -m tools.boat_analysis.cli sail rough --swell --browser --output build/analysis/sailing-loop/live
node packages/sailing/replay/check.mjs build/analysis/sailing-loop/live
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/live/exported.json --output build/analysis/sailing-loop/from-browser
uv run python -m tools.boat_analysis.cli sail batch --count 6 --workers 4 --held-out --bracket --swell --output build/analysis/sailing-loop/sea4
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/sea4/batch.json --workers 1 --output build/analysis/sailing-loop/sea1
uv run python -m tools.boat_analysis.cli sail batch --step-ms 10 --count 6 --workers 4 --held-out --bracket --swell --output build/analysis/sailing-loop/sea10
uv run python -m tools.boat_analysis.cli sail refine --swell --workers 4 --output build/analysis/sailing-loop/sea-refine
uv run python -m reviews.sailing_loop.portable
```
