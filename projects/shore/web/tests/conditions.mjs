// Compare the same chart, current, navigation estimates, controller,
// 3 seeded sites and clocks. Only the selected weather preset changes.
// Read-only checks do not replace the mission or suppress failed grants.
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";

const sim = resolve(
  process.argv[2] || "build/analysis/shore/preview/fleet",
  "sim",
);
const input = await readFile(resolve(sim, "cartridge.json"));
const data = JSON.parse(input);
const binary = await WebAssembly.compile(Buffer.from(data.wasm, "base64"));
const { Vessel, conditions, weatherCases } = await import(
  pathToFileURL(resolve(sim, "vessel.js"))
);
const rows = [];
for (const name of ["Installed","Light","Light dry","Dry calm"]) {
  for (let slot = 0; slot < 3; slot++) {
    const config = weatherCases(conditions(Object.values(data.jobs)[slot], data))[name];
    const v = await Vessel.create(
      data,
      binary,
      "sc0" + (slot + 1),
      slot,
      config,
      1800000000,
    );
    const [lat_deg, lon_deg] = v.point([100, 0]);
    const result = {
      name,
      slot,
      seed: v.job.seed,
      site: config.site,
      wind: config.wind,
      wave: config.wave,
      swell: config.swell,
      rain: config.rain,
      ready: 0,
      denied: {},
      n: 0,
    };
    for (let t = 10; t <= 60; t += 5) {
      v.advance(t * 1000 - v.ms, 1800000000 + t - 7);
      result.n++;
      const q = v.preview({
        id: t,
        metadata: {
          command: "loiter",
          args: { lat_deg, lon_deg, radius_m: 20, dwell_s: 5 },
        },
      });
      if (q.ready) result.ready++;
      else result.denied[q.reason] = (result.denied[q.reason] ?? 0) + 1;
    }
    rows.push(result);
  }
}
console.log(
  JSON.stringify(
    {
      cartridge: createHash("sha256").update(input).digest("hex"),
      solver: data.wasm_sha256,
      rows,
    },
    null,
    2,
  ),
);
