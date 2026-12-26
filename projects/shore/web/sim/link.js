// Demo route selection. Health comes from independent simulated probes.
// A single lost exchange does not reconfigure the modem or the gateway.
export const RESTORE_MS = 3000;

// One simulated hop with two independent endpoints. The wire format belongs
// to the peers. Link time is supplied explicitly so a replay can run without
// a browser clock. Each receive returns only frames delivered to that peer.
export function radioEndpoints({ latencyMs, queueBytes, drop = () => false }) {
  if (!Number.isSafeInteger(latencyMs) || latencyMs < 0 ||
      !Number.isSafeInteger(queueBytes) || queueBytes < 1)
    throw new RangeError("Invalid simulated link limits");
  const queues = [[], []];
  const used = [0, 0];
  let lastMs = 0;
  let serial = 0;
  let connected = true;
  function clock(nowMs) {
    if (!Number.isSafeInteger(nowMs) || nowMs < lastMs)
      throw new RangeError("Simulated radio clock moved backward");
    lastMs = nowMs;
  }
  function endpoint(id) {
    return Object.freeze({
      send(frame, nowMs) {
        clock(nowMs);
        if (!(frame instanceof Uint8Array) || !frame.length)
          throw new TypeError("Datalink frame must be nonempty bytes");
        const peer = 1 - id;
        if (!connected || used[peer] + frame.length > queueBytes) return false;
        if (drop({ from: id === 0 ? "shore" : "vessel", sequence: ++serial }))
          return false;
        queues[peer].push({ ready: nowMs + latencyMs, bytes: new Uint8Array(frame) });
        used[peer] += frame.length;
        return true;
      },
      receive(nowMs) {
        clock(nowMs);
        const ready = [];
        const queue = queues[id];
        while (queue[0]?.ready <= nowMs) {
          const { bytes } = queue.shift();
          used[id] -= bytes.length;
          ready.push(bytes);
        }
        return ready;
      },
    });
  }
  return {
    shore: endpoint(0),
    vessel: endpoint(1),
    setConnected(next, nowMs) {
      clock(nowMs);
      connected = Boolean(next);
      if (!connected) {
        for (const queue of queues) queue.length = 0;
        used.fill(0);
      }
    },
  };
}

// One virtual gateway across all hulls. The station already limits each
// radio window. Serialize access separately, using its measured wire cost.
// A failed request cannot permanently lock out the other vessels.
export class Gateway {
  constructor(
    now = () => performance.now(),
    wait = (ms) => new Promise((r) => setTimeout(r, ms)),
  ) {
    this.now = now;
    this.wait = wait;
    this.free = 0;
    this.tail = Promise.resolve();
  }
  use(exchange) {
    const task = this.tail.then(async () => {
      const remaining = this.free - this.now();
      if (remaining > 0) await this.wait(remaining);
      const cost = await exchange();
      this.free = this.now() + Math.max(0, cost || 0);
    });
    this.tail = task.catch(() => {});
    return task;
  }
}

export class LinkSelector {
  constructor() {
    this.reset();
  }

  reset() {
    this.failed = false;
    this.since = null;
    this.current = null;
    this.generation = 0;
  }

  sample(mode, catM, gateway, nowMs) {
    if (!catM) {
      this.failed = true;
      this.since = null;
    } else if (this.failed) {
      if (this.since === null || nowMs < this.since) this.since = nowMs;
      if (nowMs - this.since >= RESTORE_MS) {
        this.failed = false;
        this.since = null;
      }
    }

    const automatic = mode === "Auto";
    const recovering = catM && this.failed;
    let active = mode;
    let reason = "Forced";
    if (automatic) {
      active = catM && !recovering ? "LTE" : gateway ? "LoRa" : "Offline";
      reason =
        active === "LTE"
          ? "Cat-M ready"
          : recovering
            ? "Cat-M probing"
            : gateway
              ? "Cat-M down"
              : "Both links down";
    }
    if (this.current?.active !== active || this.current?.mode !== mode) {
      this.generation++;
    }
    this.current = {
      active,
      mode,
      reason,
      generation: this.generation,
      health: automatic ? { cat_m: catM, gateway, recovering } : null,
    };
    return this.current;
  }

  // Keep the frame on its acquisition path. A delay that spans a handoff
  // cannot teleport a command to the new link. Its next offer uses the
  // original task id, expiry and signature at the durable edge journal.
  exchange(route, lost) {
    const disrupted = lost || this.generation !== route.generation;
    return {
      link: disrupted ? "Offline" : route.active,
      ...(route.health ? { automatic: { ...route.health, disrupted } } : {}),
    };
  }
}

// Each modem owns its queues. The worker and the Rust device journal are
// two halves of the virtual vessel. Only radio() can change the station's
// received projection. A device call has no transport or receipt budget.
export function radioSession(call, worker, utc, {
  now = () => Math.floor(performance.now()),
  sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms)),
} = {}) {
  const encode = new TextEncoder();
  const decode = new TextDecoder("utf-8", { fatal: true });
  let ack, edge, network, generation, latency;
  return {
    async poll({ id, settings, channel, extra = {}, initial = false, events, route, lost }) {
      const delay = initial ? 0 : settings.delay;
      if (!network || generation !== channel.generation || latency !== delay) {
        generation = channel.generation;
        latency = delay;
        network = radioEndpoints({ latencyMs: delay, queueBytes: 512 * 1024 });
      }
      let dropped = false;
      const transfer = async (from, to, payload, direction) => {
        const start = now();
        network.setConnected(channel.active !== "Offline", start);
        if (!from.send(encode.encode(JSON.stringify(payload)), start)) return;
        while (now() < start + delay) await sleep(start + delay - now());
        const loss = !initial && lost(direction);
        if (route(loss).link === "Offline") {
          dropped = true;
          network.setConnected(false, now());
          return;
        }
        const [bytes] = to.receive(now());
        return JSON.parse(decode.decode(bytes));
      };
      const { shore, vessel } = network;
      if (!initial && events.length < 100) {
        const report = await worker.send({
          op: "report", id, path: channel, lights: settings.nav, at: now(), now: utc(),
        });
        if (report) events.push(report);
      }
      if (initial || extra.restart) ack = null;
      const address = { vessel_id: id, config_id: settings.config };
      const received = await transfer(vessel, shore, { events, ack }, 0);
      const delivery = route(false);
      // A lost uplink leaves events in the Rust device journal. Shore can
      // still transmit a stop on the intact downlink. A path change breaks both.
      const result = await call({
        op: "radio", ...address, ...delivery, ...extra,
        shared_gateway: delivery.link === "LoRa",
        epoch: edge?.boot_epoch, events: received?.events ?? events,
        uplink_lost: !received, ack: received?.ack,
      });
      events.length = 0;
      if (result.receipts.some(r => r.id === ack?.id)) ack = null;
      edge = result.status;
      const frame = result.frame && await transfer(shore, vessel, result.frame, 1);
      if (frame) {
        const inbound = await worker.send({ op: "downlink", id, frame });
        const local = await call({
          op: "device", ...address, link: delivery.link, epoch: edge.boot_epoch, inbound,
        });
        edge = local.status;
        ack = local.frame;
      }
      await worker.send({
        id, op: "accept", status: edge, initial,
        reset: extra.condition_reset === true, now: utc(),
      });
      return { delivery, result: { ...result, status: edge }, dropped };
    },
  };
}
