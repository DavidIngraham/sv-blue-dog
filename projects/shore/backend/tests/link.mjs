// Exercise the same deterministic selector that feeds the Rust host adapter.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const source = await readFile(new URL("../../web/sim/link.js", import.meta.url));
const {LinkSelector, RESTORE_MS} = await import("data:text/javascript;base64," + source.toString("base64"));

test("independent outage, flapping primary and stable recovery", () => {
  const selector = new LinkSelector();
  const sample = (cat, gateway, ms) => selector.sample("Auto",cat,gateway,ms).active;
  assert.equal(sample(true,true,0), "LTE");
  assert.equal(sample(false,true,1), "LoRa");
  assert.equal(sample(false,false,2), "Offline");
  assert.equal(sample(true,false,3), "Offline");
  assert.equal(sample(true,true,3+RESTORE_MS-1), "LoRa");
  assert.equal(sample(false,true,3+RESTORE_MS), "LoRa");
  assert.equal(sample(true,true,4000), "LoRa");
  assert.equal(sample(true,true,4000+RESTORE_MS), "LTE");
});

test("delayed packet cannot cross a path transition and forced paths still work", () => {
  const s = new LinkSelector();
  const frame = s.sample("Auto",true,true,0);
  assert.equal(s.exchange(frame,false).link,"LTE");
  assert.equal(s.exchange(frame,true).link,"Offline");
  for (const mode of ["LoRa", "Offline", "Dock", "LTE"]) {
    const forced = s.sample(mode,false,false,1);
    assert.deepEqual(s.exchange(forced,false), {link:mode});
  }
  assert.equal(s.exchange(frame,false).link,"Offline");
});
