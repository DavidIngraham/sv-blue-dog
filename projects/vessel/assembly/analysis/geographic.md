# Geographic navigation in the sailing lab

This is an SC-01 software experiment. It supplies no reviewed Columbia River site, gauge conversion, field clearance, radio delivery guarantee or operating permission. VC1 is still a candidate. The STM32 bench mailbox has no chart provisioning or live telemetry driver. The embedded interface is `Chart::open`, `Navigator::receive` and `execute_chart`. Keep the accepted chart and navigator alive across grants. Require a valid chart before permitting movement on a charted mission. The historic `execute` entry point remains available for the original bench fixtures.

## How to reproduce the experiment

Run after normal model preparation, using an unused output directory. The solar flag selects PV2 and W1G. The archived PV1 comparison retains its original installation. To reproduce the short chart and stress screens run the following commands.

```sh
uv run python -m projects.vessel.assembly.analysis.coverage_trade
uv run python -m projects.vessel.assembly.analysis.geographic build/analysis/pv2-gorge --solar --seeds 4 --cases "Gorge ENC" "Gorge offset" "Gorge weeds"
uv run python -m projects.vessel.assembly.analysis.geographic build/analysis/pv2-hatchery --solar --seeds 4 --cases "Hatchery ENC" "Hatchery offset"
uv run python -m projects.vessel.assembly.analysis.geographic build/analysis/pv2-stress --solar --seeds 4 --cases "Hatchery marginal" "Hatchery classic" "Hatchery extreme"
```

For the full baseline navigation fixtures use the following commands.

```sh
uv run python -m projects.vessel.assembly.analysis.geographic build/analysis/geo-pv1 --solar --seeds 8 --workers 8
uv run python -m projects.vessel.assembly.analysis.geographic_report build/analysis/geo-pv1
uv run python -m projects.vessel.assembly.analysis.geographic_mission build/analysis/geo-pv1 build/analysis/geo-mission
```

The PV2 installation uses the solar lab's **long** sampling variant, planetary reduction, phase shorting, intermittent holding and existing stall protection. Omit `--solar` for I1. For each pilot and fixture the same seeds drive both arms. **Guard off** keeps the ordinary bank and traffic response. **Guard on** adds chart-aware guidance and the independent geographic veto. Both arms score against the same physical rectangles and water levels. All jobs run as unreleased single legs, even after a preflight rejection, so the in-motion guard and consequences of drift can be observed. The separate admission field reports only the geographic screen. A full mission must also satisfy the normal SC-006 gate.

The report checks pairing and exports comparison.json and attempts.csv. The mission command independently screens the clear, bar, blocked and adverse cases, then runs authorized legs. Each fixture file includes the job template, geographic decision, per-seed rows and controller journal. The inputs file supplies map bytes, config, seeds, runtime, compiler, executable digest and source fingerprints. Net Wh includes the CAD-based PV2 section shading model. Gross Wh adds delivered solar energy back. Incremental board compute and storage energy remains unmeasured. The reported safe finish requires the finish radius without recorded ground, vegetation, collision or restricted-water events. Also check minimum bottom clearance separately. Valid readings are simulated payload records. They do not establish accepted science windows or successful recovery.

## Shore data

1. Export [NOAA ENC](https://nauticalcharts.noaa.gov/charts/noaa-enc.html) features as WGS84 GeoJSON with the same properties as the retained course extract. Check edition, updates and sounding reference before use.
2. Review the local origin, datum, limits and survey provenance. Register any [Portland District XYZ](https://hydrosurvey.nwp.usace.army.mil/_hydrosurveys.asp) data to that same frame and vertical reference in metres. Raw State Plane survey feet cannot be passed directly. Spot soundings can decrease depth. They cannot fill an unsurveyed area. Overlay local polygons in metres for vegetation, suspected weeds, land and closures.
3. Run `uv run python -m tools.boat_analysis.environment.reach input.geojson review.json reach.bin`. The required review fields are longitude, latitude, datum, survey, rights, reviewer, reach, reference and valid_to. The last three are positive integers. Use a new reference for a change of station, datum, mapping or epoch. Optional arrays are `usace_xyz_m` and `overlays` with kind and GeoJSON geometry. Keep the returned manifest with the reviewed materials. The checksum detects accidental corruption. It cannot authenticate the package.
4. Configure [the backend adapter](../../../../tools/boat_analysis/environment/levels.py) with the series, reach, reference, station, source and chart datums, revision, valid_from, valid_to, ttl_s, offset_m, error_m and allowable min_stage_m and max_stage_m. Use UTC seconds. Use `USGS` with allowed_status for [continuous gage height 00065](https://api.waterdata.usgs.gov/docs/ogcapi/migration/) or `USACE` with office and allowed_quality for [CWMS](https://cwms-data.usace.army.mil/cwms-data/data-query) Elev or Stage. The example mappings in the tests are synthetic. A constant offset is only appropriate when the site transfer has been demonstrated within the stated error. Otherwise withhold updates.
5. Run `uv run python -m tools.boat_analysis.environment.levels gauge.json` on the server for each poll. Preserve receipts, including agency time. Reject duplicate, unqualified, mismatched and stale records. A failed pull produces no update. Relay the level object through the trusted link. The [installation helper](../../../../tools/boat_analysis/environment/deployment.py) binds an approved manifest, bytes, policy, timestamped receipts and independent truth to the native job's `reach` field. Keep vehicle and reach identifiers bound at deployment. Never infer chart depth from stage alone.

## Controller contract

The journal uses numeric decision codes for efficient recording.

| Code | Meaning |
| --- | --- |
| 0 | No geographic veto recorded |
| 1–5 | Unknown, land, vegetation, exclusion or insufficient depth |
| 6–7 | Expired mission envelope or no valid stage basis |
| 8–9 | No connected candidate or insufficient time |
| 10–11 | Insufficient energy or no permissible immediate maneuver |
| 12 | Insufficient headway on a candidate segment |

The BD01 package covers 128 × 96 m, east from −32 m and north from −48 m. Each 2 m cell stores a little-endian 16-bit depth in centimetres rounded down. Zero means unknown. Values 65535, 65534 and 65533 mark land, vegetation and exclusion. Each 8 × 8 tile occupies 128 bytes. The 6,168-byte package fits in one bounded in-memory window. The caller supplies the window and trusted checksum. Larger reaches require more windows and validated transitions. Grid spacing does not establish survey accuracy.

The [trial model](../../../../models/science/mission.sysml) provides motion, survey, horizontal and depth margins, low-stage fallback, planning speed, power and time assumptions. The controller deducts transfer error and projected fall through the mission horizon. It checks a square around the estimated position and samples swept segments with extra overlap. It searches eleven lateral corridors in each direction. Wind angle, current projection, speed and maneuver allowances estimate time and Wh. This is a bounded search for a short eastbound reach. It can reject valid passages. When sailing upwind, a blocked lateral edge in the next 16 m tightens the approached side's nominal tack corridor to at most 7 m. Those distances are trial heuristics. The tactical veto checks two seconds of measured momentum followed by six seconds of commanded travel with drift. Neither the heading projection nor the return estimate guarantees that the boat can execute the turn. The scoring model uses a conservative horizontal envelope and simplified vertical motion, without shoaling wave transformation, bottom impact dynamics, plant drag or snag forces.

In mission mode [run_legs](integrated.py) screens charted jobs before the existing reciprocal headway probes and energy gate. The return frame rotates the chart query and current together. Forecasts omit future gauge messages and encounter truth. The browser's chart fixtures use synthetic overlays and scripted levels, never a live river feed. The simulated chart does not change the rendered 3D terrain.

The [verification cases](../../../../models/science/requirements.sysml) remain open pending independent survey comparisons, hardware resource measurements, loss-of-control drift tests and recovery evidence.
