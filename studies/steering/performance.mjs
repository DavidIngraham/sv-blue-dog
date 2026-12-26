// Independent plant-side measurements. Attribute each interval to its left
// endpoint so an instantaneous stop contributes no fictitious sailing time.
export class Performance {
  constructor(grid) {
    this.cfg = grid.progress;
    this.speed = grid.minimumMps;
    this.data = {enabledMs:0, headingMs:0, speedMs:0, heelMs:0, controlMs:0,
      windGapMs:0, navGapMs:0, acquiredMs:null, recoveryMs:[], openRecoveryMs:null};
    this.good = this.bad = 0;
    this.lostAt = null;
    this.windSeen = this.navSeen = false;
  }

  observe(f, begin, end) {
    const d = this.data, dt = end - begin, p = this.cfg, hold = p.holdS * 1000;
    const heading = Math.abs(Math.atan2(Math.sin(f.command.heading-f.yaw),
      Math.cos(f.command.heading-f.yaw))) < p.headingRad;
    const speed = f.water_relative_flu[0] >= this.speed;
    const heel = Math.abs(f.roll) <= p.heelRad;
    const enabled = f.supervisor.enabled && !f.stability.restrained;
    if (enabled) d.enabledMs += dt;
    if (enabled && heading) d.headingMs += dt;
    if (speed) d.speedMs += dt;
    if (heel) d.heelMs += dt;
    if (f.wind_fresh) this.windSeen = true;
    else if (this.windSeen) d.windGapMs += dt;
    if (f.estimate.nav_valid) this.navSeen = true;
    else if (this.navSeen) d.navGapMs += dt;

    if (enabled && heading && speed && heel) {
      d.controlMs += dt;
      this.bad = 0;
      this.good += dt;
      if (this.good >= hold) {
        d.acquiredMs ??= end;
        if (this.lostAt != null) {
          d.recoveryMs.push(end - this.lostAt);
          this.lostAt = d.openRecoveryMs = null;
        }
      }
    } else {
      this.good = 0;
      this.bad += dt;
      if (d.acquiredMs != null && this.bad >= hold) this.lostAt ??= end - this.bad;
    }
    if (this.lostAt != null) d.openRecoveryMs = end - this.lostAt;
  }
}
