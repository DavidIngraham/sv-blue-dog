// Demo route selection. Health comes from independent simulated probes.
// A single lost exchange does not reconfigure the modem or the gateway.
export const RESTORE_MS = 3000;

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
