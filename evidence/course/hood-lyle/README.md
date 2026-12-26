# Hood River Bridge to Lyle Sandbar

The [source record](sources.json) identifies the geographic extent, six starts and retained source hashes. All six starts are charted-water trial points chosen near their named features. They imply no shore access. The offline trial spans the complete reach in one coordinate system. Real survey coverage varies. Unknown or obstructed areas cannot be used to join two disconnected routes.

## Visual layers and reference frames

The [NOAA chart extract](../2026-10-11/chart-features.geojson) supplies charted depth areas, land, shoreline and obstructions. The bridge alignment follows the three [bridge](https://www.portofhoodriver.com/hood-river-bridge) polygons in cell US5WA3DP. Truss, tower and support profiles are illustrative. The [NOAA ENC](https://www.nauticalcharts.noaa.gov/charts/noaa-enc.html) drying polygons near the Klickitat River delta indicate the charted extent of the Lyle bar. Neither bridge clearance nor sandbar exposure is inferred from the rendering.

[USGS 3DEP](https://data.usgs.gov/datacatalog/data/USGS%3A35f9c4d4-b113-4c8d-8691-47c428c29a5b) one arc-second relief and the [USGS and USDA NAIP mosaic](https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer) supply terrain and texture. Map services and data available from U.S. Geological Survey, National Geospatial Program. See the [public-domain terms](https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map). The terrain grid uses NAD83 coordinates treated as coincident with WGS84 for appearance. Visual surface zero at 24.05 m is independent of chart datum, surveyed water level, depth, bridge clearance and stage decisions. Flight times, shoreline, sediment and water levels differ.

All sailing positions and chart cells use the same WGS84 equirectangular frame around longitude −121.4°, latitude 45.70625°. X points east and Y north, in metres. A launch fixes the offset from the simulation origin. Picking another start explicitly restarts a trial. Tile changes preserve the position, clock, boat, estimator and controller. The six starts share the same chart. Local V1 rehearsals remain separate.

## BD02 offline storage

[The manifest](columbia.json) records the binary size, revision, CRC32, SHA-256, coverage and software identity. Revision 1 is a 2,254,064-byte trial image. The validity interval uses the simulation clock, UTC seconds 1800000000 to 1800086400. Datum 77 is the trial chart reference. No live USGS or USACE gauge conversion is approved. The source is a partial historical derivative, unsuitable for real navigation.

* All fields are little endian. Header layout `<4sHHIIQQiiiiHHHHII` is 64 bytes. In order it carries BD02, 64, zero flags, reach, datum, validity bounds, longitude and latitude in 10⁻⁷ degrees, west and south in metres, tile counts, cells per tile side, cell pitch in metres, byte count and nonzero revision.
* Directory rows run south to north, each from west to east. Tile ID is `x + y * nx`. Each record is `<IHHI` giving absolute payload offset, run count, coarse depth in centimetres and CRC32. An empty record means unknown. A mixed, dry or uncovered tile has no coarse passage. The grid origin is (−13632, −9068) m. It covers 426 by 283 tiles of 64 m each, with 32 by 32 cells per tile.
* Payload pairs `<HH` give a positive run length and a depth or status. Runs must decode exactly 1,024 cells in southwest-first row-major order. Depth values 1 through 65530 are conservative centimetres. Zero means unknown, 65533 closed, 65534 vegetation and 65535 land. Values 65531 and 65532 are invalid. Each nonempty tile CRC32 includes logical tile ID as a 32-bit word, the first eight directory bytes, then the payload. This detects an intact tile returned at the wrong address. It supplies no signing authority.
* The [reader](../../../libraries/autonomy/src/region.rs) verifies external revision, hash and CRC pins before admission. Read storage as an immutable snapshot. Stage any replacement separately, validate source and chart identity, switch only under approved quiescent conditions and reacquire the position, level, route and authority. Preserve the prior approved image until recovery is proven. This package has no hardware flash driver, monotonic secure counter or power-loss-qualified activation process.

The planner searches four-neighbour whole-water tiles and checks candidate shortcuts and the whole swept footprint on 2 m data. Six cached tiles support local passage, including a 12 s velocity look-ahead. Conservative misses are possible. Bounds on the search frontier and route length reject excessive searches. A read fault remains latched. Changed depth, lost level without a valid conservative bound, expiry or insufficient time and energy inhibit a passage. No fallback scene gives permission. The approximately 16.85 km preview also crosses charted traffic corridors. Its mission duration exceeds the 900 s trial budget. Assess the traffic and operating watch under SC-002 independently.

## Reproduction

From the repository root with the pinned model service installed, inspect the six departures and rebuild a comparison image in isolated output.

```sh
uv run python -m projects.vessel.assembly.analysis.hood_lyle
uv run python -m tools.boat_analysis.environment.region --out build/analysis/region-review
uv run python -m tools.testing projects/vessel/assembly/tests/test_region_package.py projects/vessel/assembly/tests/test_hood_lyle.py
```

Use `--crop PATH` on the first command only when recreating the [elevation crop](relief.npz) from the exact GeoTIFF named by the source record. The normal simulation and tests use the retained sources offline. Protect any separately approved package pins from changes by the image provider. See the [controller and U575 bring-up notes](../../../projects/simulation/README.md#regional-chart-and-drawing) for build commands and limits.
