import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
const source = await readFile(new URL("../sim/link.js", import.meta.url));
const { radioEndpoints } = await import("data:text/javascript;base64," + source.toString("base64"));

const network = radioEndpoints({
  latencyMs: 50, queueBytes: 8, drop: ({ sequence }) => sequence === 3,
});
const { shore, vessel } = network;
const frame = Uint8Array.of(0x42, 0x44, 0x00, 0xff);
assert(shore.send(frame, 0));
frame[0] = 0;
assert(vessel.send(Uint8Array.of(7, 8), 0));
assert.deepEqual(shore.receive(49), []);
assert.deepEqual(vessel.receive(49), []);
assert.deepEqual(shore.receive(50), [Uint8Array.of(7, 8)]);
assert.deepEqual(vessel.receive(50), [Uint8Array.of(0x42, 0x44, 0, 0xff)]);
assert.equal(shore.send(frame, 50), false); // Injected loss.
assert(shore.send(frame, 50));
assert(shore.send(frame, 50));
assert.equal(shore.send(frame, 50), false); // Queue backpressure.
network.setConnected(false, 55);
assert.equal(vessel.send(frame, 55), false);
network.setConnected(true, 75);
assert.deepEqual(vessel.receive(100), []); // Old in-flight frames stay lost.
assert(vessel.send(frame, 100));
assert.deepEqual(shore.receive(150), [frame]);
assert.throws(() => shore.receive(149), RangeError);
