// Demonstration receipts only. A chart render never advances time or reads
// simulation controls. Replaying a clock can expose only then-delivered data.
(function (root) {
  "use strict";
  const epoch = Date.parse("2027-01-15T14:32:10Z");
  const source = "SC-01 WASM replay · scenario heading, lights and faults";
  const ids = ["Wind sensor", "Helm", "Leak", "Cat-M"];
  const finite = Number.isFinite;
  const heading = (d) => (finite(d) ? ((d % 360) + 360) % 360 : null);
  const mod = (n, m) => ((n % m) + m) % m;
  const clips = root.poseReports ?? [];

  // The estimator validity bit is authoritative at the original grant. Only
  // accept matching capture timing. Never apply radio delay to this check.
  function decode(sample, profile) {
    if (!sample || !profile || sample.valid !== true) return null;
    const { ms, navMs, heaveMs, roll, pitch, yaw, sail, rudder, heave } =
      sample;
    const recent = (t, limit) =>
      Number.isSafeInteger(t) && t >= 0 && t <= ms && ms - t <= limit;
    if (
      !Number.isSafeInteger(ms) ||
      !recent(navMs, profile.envelopeAgeMs) ||
      ![roll, pitch, yaw].every(finite)
    )
      return null;
    const usable =
      sample.heaveValid === true &&
      finite(heave) &&
      heaveMs >= profile.warmupMs &&
      recent(heaveMs, profile.maxAgeMs);
    return {
      roll,
      pitch: -pitch,
      fixtureHeading: heading(90 - (yaw * 180) / Math.PI),
      wing: finite(sail) ? sail : null,
      rudder: finite(rudder) ? -rudder : null,
      heave: usable ? heave : null,
      heaveLagMs: usable ? ms - heaveMs : null,
    };
  }

  // Only the first boat has interactive impairment controls. The other
  // identities are independent scripted channels, including one with no pose.
  const channels = new Map([
    ["SC-01", { heading: 42, lights: true, delay: 2 }],
    ["SC-02", { heading: 126, lights: false, delay: 9 }],
    ["SC-03", { heading: 255, lights: true, delay: 4 }],
    ["SC-04", { heading: 94, lights: null, delay: 3 }],
    ["SC-05", { heading: 50, lights: true, delay: 2 }],
    ["SC-06", { heading: 266, lights: null, delay: 13 }],
  ]);
  function capture(c, sec, controls = {}) {
    const primary = c.id === "SC-01";
    const override = primary ? controls : {};
    const f =
      override.faults === undefined
        ? c.id === "SC-03"
          ? ["Helm"]
          : []
        : override.faults;
    const faults = Array.isArray(f) ? ids.filter((k) => f.includes(k)) : null;
    if (faults && f.some((k) => !ids.includes(k))) faults.push("Other fault");
    const lights =
      override.navLights === undefined ? c.lights : override.navLights;
    const clip = clips[c.index % 2];
    // Replay the 30 post-warmup grants at different phases. The trace breaks
    // at every wrap. Neither the site nor the orientation of a trial moves
    // the chart fixture. Keep archived yaw separate from its scripted bow.
    const sample = clip?.samples[7 + mod(sec + 5 * c.index + 8, 30)];
    const pose = c.id === "SC-06" ? null : decode(sample, clip?.profile);
    const utcMs = epoch + sec * 1000;
    return {
      vessel: c.id,
      utcMs,
      source,
      valid: !!pose,
      site: pose ? clip.site : null,
      fixtureMs: pose ? clip.utcMs + sample.ms : null,
      heading: pose
        ? heading(controls.headings ? controls.headings[c.id] : c.heading)
        : null,
      fixtureHeading: pose?.fixtureHeading ?? null,
      roll: pose?.roll ?? null,
      pitch: pose?.pitch ?? null,
      wing: pose?.wing ?? null,
      rudder: pose?.rudder ?? null,
      heave: pose?.heave ?? null,
      heaveAtMs: pose?.heaveLagMs != null ? utcMs - pose.heaveLagMs : null,
      navLights: pose && typeof lights === "boolean" ? lights : null,
      faults: pose ? faults : null,
      helmInhibit: pose && faults ? primary && faults.includes("Helm") : null,
    };
  }

  let last = 0;
  function reset() {
    last = 0;
    let index = 0;
    for (const [id, c] of channels) {
      c.id = id;
      c.index = index++;
      c.sent = new Map();
      c.pending = [];
      const end = id === "SC-05" ? -158 : -c.delay;
      for (let sec = -1840; sec <= end; sec++) {
        if (id === "SC-02" && mod(sec + c.delay, 5)) continue;
        const row = capture(c, sec);
        row.receivedMs = row.utcMs + c.delay * 1000;
        c.sent.set(sec, row);
      }
    }
  }
  reset();

  // One whole-second source snapshot per tick. Nothing is synthesized across
  // skipped ticks. Dropouts leave gaps. Keep only the bounded replay horizon.
  function tick(q) {
    const sec = (q?.utcMs - epoch) / 1000;
    if (!Number.isSafeInteger(sec) || sec <= last) return false;
    const skipped = sec > last + 1;
    last = sec;
    for (const c of channels.values()) {
      if (c.id === "SC-05") continue;
      const primary = c.id === "SC-01";
      const lora = primary
        ? q.link === "LoRa" ||
          (Array.isArray(q.faults) && q.faults.includes("Cat-M"))
        : c.id === "SC-02";
      const loss = primary ? (q.lossPercent ?? 0) : 0;
      const delay = primary ? (q.delayMs ?? 160) : 0;
      if (
        (primary && (q.link === "Offline" || q.link === "Lost")) ||
        !finite(loss) ||
        loss < 0 ||
        loss >= 100 ||
        !finite(delay) ||
        delay < 0 ||
        delay > 3000
      ) {
        c.pending = [];
        continue;
      }
      if (skipped) c.pending = [];
      const wait = primary ? (lora ? 8000 : 1000) + delay : c.delay * 1000;
      if ((!lora || mod(sec + 9, 5) === 0) && mod(sec * 37 + 11, 100) >= loss) {
        const row = capture(c, sec, q);
        row.receivedMs = q.utcMs + wait;
        c.pending.push(row);
      }
      c.pending = c.pending.filter((row) => {
        if (row.receivedMs > q.utcMs) return true;
        c.sent.set((row.utcMs - epoch) / 1000, row);
        return false;
      });
      for (const t of c.sent.keys()) {
        if (t >= sec - 2000) break;
        c.sent.delete(t);
      }
    }
    return true;
  }

  function read({ vessel, utcMs, replay = false, historical = false } = {}) {
    const c = channels.get(vessel);
    const sec = Math.floor((utcMs - epoch) / 1000);
    const history = Array(30).fill(null);
    const empty = {
      vessel,
      source,
      utcMs: null,
      receivedMs: null,
      age: null,
      stale: false,
      site: null,
      fixtureMs: null,
      fixtureHeading: null,
      heading: null,
      valid: false,
      heave: null,
      heaveAtMs: null,
      roll: null,
      pitch: null,
      wing: null,
      rudder: null,
      navLights: null,
      faults: null,
      helmInhibit: null,
      history,
    };
    if (
      !c ||
      !Number.isSafeInteger(utcMs) ||
      sec > last ||
      sec < last - 1800 ||
      (replay && !historical)
    )
      return empty;
    let row, newer;
    for (let i = 0; i < history.length; i++) {
      const q = c.sent.get(sec - i);
      if (!q || q.receivedMs > utcMs) continue;
      if (!row) row = q;
      if (!newer || q.fixtureMs < newer.fixtureMs)
        history[history.length - i - 1] = q.heave;
      newer = q;
    }
    if (!row)
      for (const q of c.sent.values())
        if (q.receivedMs <= utcMs && (!row || q.utcMs > row.utcMs)) row = q;
    if (!row) return empty;
    const age = (utcMs - row.utcMs) / 1000;
    if (age > 120)
      return {
        ...empty,
        utcMs: row.utcMs,
        receivedMs: row.receivedMs,
        age,
        stale: true,
      };
    return {
      ...row,
      age,
      history,
      stale: false,
      faults: row.faults?.slice() ?? null,
    };
  }
  root.observations = Object.freeze({ epoch, tick, read, reset, decode });
})(globalThis);
