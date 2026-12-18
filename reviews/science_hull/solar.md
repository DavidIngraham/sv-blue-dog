# H1 solar trade · 17 December 2026

**Decision for bench work.** Try eight matched electrical sections in two deck laminates and one tracker. Keep a second input available for an alternate tracker or a wing experiment. The comparison addresses SC-006 reserve exposure under SC-01 sail duty. The site, operating season, hardware, actual return reserve and deployment decision remain open.

## Reproduce

Run `uv run python -m reviews.science_hull.solar` from the repository root after normal project preparation. Inspect `build/analysis/h1-solar/results.json` and compare the generated `h1-solar.svg` with the [article figure](../../docs/figures/h1-solar.svg). The result includes the [SC-01 model](../../models/science/solar.sysml) snapshot hashes, pinned runtime revision, hull driver, weather, study and manifest hashes. The [checks](../../tests/tooling/runtime/test_h1_solar.py) cover the native budget, clipping and event order, missing values, geometry, moving shade, current limits and tracker bounds. No launch or installed charge credit.

The [gzip snapshot](solar-era5.json.gz) contains the original [Open-Meteo ERA5 response](https://archive-api.open-meteo.com/v1/archive?latitude=45.71&longitude=-121.50&start_date=2022-01-01&end_date=2025-01-01&hourly=direct_radiation,diffuse_radiation,wind_direction_10m,wind_speed_10m&wind_speed_unit=ms&timezone=Etc%2FGMT%2B8&models=era5). Weather data by [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), using ECMWF ERA5 reanalysis. Returned grid location 45.75° N, 121.50° W. This regional proxy cannot resolve gorge terrain or local shade. Use the snapshot for exact replay. Its compressed SHA-256 is `54f2c0d199ae9dcea70922c29449701cffab63336f5fba0c661abb238e75f749`.

## Conditions and scoring

- Use 26,304 consecutive hourly intervals in 2022–24, UTC−8 throughout. Use preceding-hour horizontal direct and diffuse means ending at hours 01 through the following midnight. Project the midpoint sun using the [NOAA fractional-year approximation](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) with a 365.25-day divisor. Preserve supplied horizontal totals. For vertical direct light, floor the solar elevation sine at 0.05 and cap normal irradiance at 1,000 W/m². No direct wing light below the horizon. Give each vertical face half the diffuse sky and omit reflection and diffuse occlusion.
- Use equal time on headings 60° either side of hourly wind direction, chord turned 35° back toward wind. East and north fixed headings with chord fore and aft bracket different exposures. Ignore wind speed, pointing transients, heel and performance. These poses exercise shadow geometry without predicting a route. Hourly averaging precedes clipping.
- Start full at midnight. Debit native continuous loads and one five-minute visit at 00, 06, 12 and 18. Assistance charges 20 Wh at noon. Use a 20 W net storage limit and discard energy beyond usable capacity. Compare the largest cumulative drop from any earlier high to the 280.63 Wh available above reserve. Equality fails. Arithmetic past first breach sizes a deficit only. There are 1,083 overlapping starts, grouped by starting month. Daily PV means average the available net energy of those windows before storage curtailment.
- Trial gross-area efficiency 20%, environmental and wiring factor 85%, conversion 90%, extra wing transfer factor 95%. Daytime 40 mW shared plus 20 mW per tracker, dark 5 mW per tracker. Vary production by −25%, continuous load by +250 mW, both together, net charging cap down to 5 W and complete generation loss on the first three days of every repeating 14-day block anchored on 1 January 2022. These are sensitivities. No measured charger curve or battery temperature model.

## What does the shadow cost?

Two 600 × 90 mm lanes span x = −400 to +200 mm, at 55–145 mm either side of centre. The fitted deck edge leaves at least 11.8 mm transverse margin. Check access, hatches, seals and fasteners on a template. Moving 40 mm aft increased the eight-section summer mean from 87.3 to 88.6 Wh/day but left 4.3 mm edge margin. Moving forward gave 83.5 Wh/day and 2.7 mm. I would retain the central trial placement.

Cast rays through a 31 mm radius shaft envelope and the H1 1.20 m high, 333 mm chord, 12% thick rectangular wing envelope at x = +105 mm. The 12% allowance comes from the chassis inversion trial. Bounding the whole section that way is conservative for direct obstruction. The shaft alone intercepts 3.89% of horizontal energy, the wing 16.77% and their union 16.81%. Almost all mast shadow coincides with wing shadow. The eight-section summer sequence gives 116.1 Wh/day unobstructed, 95.5 with shadow and ideal cell independence, 87.3 with matched parallel branches, 74.4 in a single series chain.

| Total deck sections | Length per section, mm | One tracker | One per side | One per section | Finer grid, one tracker | Finer grid with 25% loss, worst margin Wh |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 600 | 62.23 | 67.61 | 67.61 | — | — |
| 4 | 300 | 79.30 | 79.94 | 80.15 | 78.1 | −3.9 |
| 6 | 200 | 78.44 | 78.41 | 80.95 | 78.3 | −2.4 |
| 8 | 150 | 87.31 | 86.97 | 85.85 | 85.9 | +36.0 |
| 12 | 100 | 87.80 | 87.45 | 84.94 | 87.7 | +44.9 |

Power columns show available summer Wh/day including controller cost. Increase 2 × 4 rays per cell to 4 × 8. With four sections and lower generation the worst margin changes from +2.2 to −3.9 Wh. Do not rank close cases on the coarse grid. Eight is the first tested split to retain a substantial margin on the refined loss case. Twelve offers some additional margin at the expense of four more branches. With eight, the second tracker needs to recover about 0.35 Wh/day in summer just to offset its modeled draw.

Each section has 12 transverse cell stripes in series, three groups of four with bypass paths. The weakest cell limits each group. At each possible active group count the current equals the weakest of the strongest active groups. Deduct 0.6 cell voltage per bypassed group. Parallel isolated branches share one voltage. Maximize the sum across allowed voltage steps per tracker. This simplified treatment of [partial shading and bypass](https://www.nrel.gov/docs/fy14osti/62024.pdf) assumes perfect tracking and matched cell voltages. It cannot establish cold open-circuit limits, low-light startup, reverse stress, hot spots, thermal mismatch or actual converter efficiency. Uniform illumination across each wing face makes a second wing tracker unproductive by construction.

Opening each deck branch in turn retained all summer starts with at least 112 Wh above reserve rounded to the nearest Wh. Losing one side with the other tracker still operating retained 209. The periodic three-day outage retained 273 on deck and 276 combined. Protect branches separately. A shared tracker failure can remove all deck generation.

## When does the wing pay?

Fit one 1,000 × 100 mm laminate per face, centered in span and offset 40 mm from the axis along the chord. Check curvature and balance before bonding. A single face cleared 194 summer starts, both cleared 276. With both and the deck, a common tracker cleared 966 starts overall against 964 for separate deck and wing trackers. I would test separate paths to isolate the rotary interface and allow different operating voltages. The model gives no energy justification for ten trackers.

With deck solar and daily assistance, 269 summer starts cleared. Even 20 mm per wing face, the narrowest hybrid sensitivity, cleared 276 with 107 Wh worst margin under assistance. That assumes unchanged voltage and proportional active area. Check cell availability. Added mass is 496 g and initial metacentric height 43.5 mm for that option. For full-width combined solar they are 816 g and 32.8 mm. The mass screen adds 2 kg/m² and 200 g shared hardware, recomputes upright displacement and adjusts equipment trim. It omits wing imbalance, angular inertia changes in steering, drag, dynamic righting, structural checks and actual harness mass.

For every summer start the coarse eight-section case requires about 69% of its modeled pre-overhead output at fixed exposure. For every start year-round even the combined case needs about 2.31 times its modeled production at the same hourly shape, or over 245 Wh more deployable storage at unchanged production. These sensitivities do not prove room for that array or battery. Consider service or a seasonal operating envelope.

## Bench allocation

Relative to the proposed nine-board boat, a removable charger adds one assembly and one design, taking the count to ten assemblies and nine designs. Integrating on PD1 retains nine and eight. Two trackers can share a PCB. The count excludes purchased module internals and assumes passive laminates, branch isolation on the charger and a suitable dedicated rotary feed. Separate conversion aloft adds another assembly. Keep PS1 protection and VC1 reserve decisions independent of solar availability.

Compare the same two strips on one and two trackers while sweeping actual mast angle, shade, temperature and heading. Measure branch current, voltage sweeps, hot spots, net pack Wh and night draw. Disconnect one branch, lose a side, interrupt rotary power, remove the pack in daylight and verify inhibited restart and independent protection. Measure charge limits and conversion into the 4S pack. Reopen the split if measured mismatch outweighs tracker overhead. Repeat the campaign with actual synchronized attitudes and load histories before crediting return energy.
