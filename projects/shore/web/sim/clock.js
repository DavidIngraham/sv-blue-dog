// A shared barrier for physics, separate from the uncapped command and
// communications clock. Rejected background-tab time is reported as lag.
export class FleetClock {
  constructor(stepMs) {
    if (!Number.isSafeInteger(stepMs) || stepMs < 1 || stepMs > 250)
      throw Error("Unsupported physics period");
    this.stepMs = stepMs;
    this.remainder = 0;
    this.rate = 1;
    this.lag_s = 0;
    this.elapsed = 0;
    this.paid = 0;
  }
  advance(deltaMs, active) {
    if (!(Number.isFinite(deltaMs) && deltaMs >= 0))
      throw Error("Non-monotonic simulation clock");
    const paid = Math.min(250, deltaMs);
    this.remainder += paid;
    // advance() reaches whole integration boundaries only. Retain fractional
    // clock credit instead of rounding every redraw up to a new step.
    const dt = Math.floor(this.remainder / this.stepMs) * this.stepMs;
    this.remainder -= dt;
    this.lag_s += (deltaMs - paid) / 1000;
    this.elapsed += deltaMs;
    this.paid += paid;
    if (this.elapsed >= 2000) {
      this.rate = this.paid / this.elapsed;
      this.elapsed = this.paid = 0;
    }
    return Object.fromEntries(active.map((id) => [id, dt]));
  }
}
