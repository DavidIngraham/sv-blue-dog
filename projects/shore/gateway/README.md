# Local vessel and gateway exercise

The [station API](../API.md) can exercise a simulated vessel using this Rust library. The [science model](../../../models/science/updates.sysml) assigns separate responsibilities to the operator, station, gateway and VC1. The package issues no radio transmissions, actuator outputs, live gauge corrections or firmware writes. A station can run without a remote server.

## Prepare a restricted map

I start with the [pinned Columbia reach](../../../evidence/course/hood-lyle/columbia.json). The [compiler](prepare.py) checks the coordinate frame, hashes, native configuration and tile directory before applying additional exclusions. It accepts a GeoJSON FeatureCollection of WGS84 polygons or multipolygons, each with a written source and a kind of `closed`, `weed` or `suspected`. It enlarges each exclusion to cover intersected grid squares. It cannot reopen dry, unknown or closed water. A shorter validity interval is permissible within the trial clock.

From the repository root with the [pinned toolchain](../../../README.md), run

```sh
uv run python -m projects.shore.gateway.prepare \
  --out build/analysis/shore/maps --revision 2 \
  --valid-from 1800000000 --valid-to 1800086400 \
  --overlay projects/shore/gateway/tests/closure.geojson
```

The [example](tests/closure.geojson) adds a **synthetic** restriction near Koberg Beach. It closes 306 previously wet cells and produces a 2,254,332-byte BD02 package. The three output names begin with the package SHA-256. Review the base digest, added geometry, sources and changed cells in the provenance file. Independently check the result against the survey, intended recovery routes and applicable stage reference. A new proposal starts from the checked baseline, so include all restrictions that need to remain active.

The separate offline reviewer provisions only the reviewed `<sha256>.json` pin under the station's `map-pins` data directory. The operator uploads the corresponding `.bd02` file and requests release. The administrator checks the revision and signs the release. A browser upload cannot create the station's trust pin. VC1 uses the [actual regional reader](../../../libraries/autonomy/src/region.rs) to verify the signed context and bytes, including every candidate tile. The installed chart remains readable while the new copy arrives. The final swap requires the active reader to release its pin. A higher generation cannot be silently replaced with a lower one. Explicit restart verifies the saved copy and can fall back to the retained predecessor. A past or future validity interval prevents use. Neither a new package nor a recovered package grants permission to start a leg.

The dates above exercise the synthetic chart clock. Outside that period the real UTC check should withhold eligibility. A small signed level observation requires a matching chart digest, reach, datum, station, conversion, measurement time, uncertainty and expiry. The example tests exercise signed integer millimetres and conversion to the existing VC1 level input. No station-to-reach transfer has been established in the field.

## Data, commands and updates

- Pass immutable source records to [the journal](src/journal.rs) before transmission. The same code can retain a gateway copy on a separate path. Sequence starts at one in each source epoch. Retry on a lost reply. Mark delivery only after a durable station receipt. Out-of-order records cannot certify missing observations. A bounded replay request retains the original acquisition bytes and identity.
- Available paths are dock, LTE-M, local LoRa and offline. In the local link exercise one encoded observation or small signed message occupies at most 1,024 bytes. The [simulated frames](src/radio.rs) carry a 36-byte header and at most 92 data bytes. Reordering and identical duplicates are permitted, while missing or conflicting fragments withhold the record. The digest detects changed bytes. Independent signatures authenticate commands and updates. The physical radio, coding, link budget, key custody, energy and available airtime are unresolved.
- Send a current status first. After a confirmed status, give a waiting older record one turn even when another status fits. Changes to the task, boot, faults, emergency or recovery take priority. Only the actual receipt advances [that decision](src/radio.rs). The [mixed gateway test](../web/tests/gateway.mjs) checks science delivery under continuing status traffic. Retain larger records for LTE-M or dock.
- A complete map or firmware image needs a bulk path even when it fits in a single local frame. Verify a signed manifest before accepting aligned 16,384-byte ranges. A partial range is legal only at the end. Compare each range digest and the complete signed digest. Control, release and activation keys must differ.
- Reject missing, expired, future, wrong-epoch, wrong-vessel or replayed control. An exact retry can recover a previously durable receipt without reapplying the command. Local safety observations still control movement. A steering fault latches a hold. Remote commands, retries and reboots cannot clear it. This simulator gives no automatic motion authority.
- The simulated firmware target is a VC1-U575 image with a known initial digest, slot zero and version one. An already staged image needs a fresh, one-use activation for its exact digest and target. A trial interrupted before confirmation, a mismatched image, missing service or expired ten-second **fixture** timer keeps the previous version. The edge represents power interruption with an explicit restart. Host file close alone cannot simulate power loss. The [peripheral supervisor](../../../libraries/boot/README.md) is a separate implementation for target selection and flash recovery.

## Repeat the checks

```sh
cargo fmt --manifest-path projects/shore/gateway/Cargo.toml -- --check
cargo clippy --locked --manifest-path projects/shore/gateway/Cargo.toml --all-targets -- -D warnings
cargo test --locked --manifest-path projects/shore/gateway/Cargo.toml
```

Set `BLUE_EDGE_PIN` to the absolute path of a newly prepared review pin to repeat the map replacement check with an actual restriction. Otherwise the [software tests](tests/edge.rs) generate a revision of the same water. Their keys and timestamps are disposable test inputs. SQLite transactions represent durable host checkpoints. The exercise does not qualify target flash faults, independent reset timing, bounded storage over a campaign, key provisioning, hardware radio operation or recovery of every fitted firmware image.


## Simulated radio timing

A metered station exchange applies a per-vessel, per-path budget across both directions. One five-second local gateway window carries up to 1,536 wire bytes. One status, command or level record remains limited to 1,024 serialized bytes. At most 92 payload bytes fit beside each 36-byte reassembly header, so an uncompressed 1,024-byte record costs 1,456 bytes on this link. A lost reply leaves journal entries available to retransmit. A manual grant expires at the specified UTC second. Expiry and clock rewind latch a hold. A retry may recover an earlier receipt while the task remains valid. An expired task is refused even if the station can still accept a duplicate receipt.

In the shared-gateway simulation, [one scheduler](src/radio/gateway.rs) also enforces 1,536 bytes per five seconds across the fleet. Commands, changed safety state and boot transitions take priority. A new report becomes due when the latest acknowledged capture is at least 15 s old. Equivalent requests are served in arrival order. Held heartbeats do not refresh sensor time. The [BS1 codec](src/radio/compact.rs) applies only to status, after validating the original JSON size. It must round-trip to the exact same event. Unsupported values use JSON, oversize records remain queued for another link, and a failed or incomplete message never changes the confirmed sequence. The existing authentication and signature checks remain separate.

The [matched gateway tests](tests/capacity.rs) include a half-duplex airtime check, lost replies, delayed historical records, command receipts and a [24-hour multi-boot outage](tests/capacity/day.rs). Run `cargo test --locked --release --manifest-path projects/shore/gateway/Cargo.toml --test capacity -- --ignored --test-threads=1`. Keep the [limitations for twelve concurrent vessels](../../../studies/steering/rust-baseline.md#shared-gateway) visible when selecting a fallback link.

The [radio estimator](src/radio.rs) applies the [Semtech packet time equation](https://cdn.sparkfun.com/assets/7/7/3/2/2/SX1276_Datasheet.pdf#page=31) at spreading factor 7, 125 kHz, coding 4/5, eight preamble symbols, explicit header and CRC. A full frame occupies about 216 ms before contention or retries. LTE-M and dock fixtures allow 40,000 and 262,144 payload bytes per second, respectively. These are development loads. Measure actual range, access delays, antenna detuning, regulatory airtime, retransmission energy and outage behavior with the chosen radio and gateway before service.
