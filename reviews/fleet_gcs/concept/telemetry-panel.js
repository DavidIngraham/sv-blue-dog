// Operations receives delivered observation frames only. Scenario edits enter
// the acquisition path on the next simulator tick. They never paint this panel.
const telemetry = (() => {
  "use strict";
  let node = null,
    renderer = null,
    last = null,
    dialMode = false,
    expanded = false,
    under = false;
  const packets = new Map(),
    deg = 180 / Math.PI;
  const stamp = (second) => observations.epoch + second * 1000;
  const packet = (v, second = state.sec - state.back) => {
    const key = v.id + "@" + second;
    if (!packets.has(key))
      packets.set(
        key,
        observations.read({
          vessel: v.id,
          utcMs: stamp(second),
          replay: second < state.sec,
          historical: true,
        }),
      );
    return packets.get(key);
  };
  function tick(headings) {
    const sim = state.env;
    observations.tick({
      utcMs: stamp(state.sec),
      link: sim.link,
      delayMs: sim.delay,
      lossPercent: sim.loss,
      faults: [...sim.faults],
      navLights: sim.navLights,
      headings,
    });
    packets.clear();
  }
  const fmt = (n, precision = 1) => {
    if (!Number.isFinite(n)) return "—";
    const value = +n.toFixed(precision);
    return (value > 0 ? "+" : "") + value.toFixed(precision).replace("-", "−");
  };
  const degrees = (n) =>
    Number.isFinite(n)
      ? fmt(n * deg, Math.abs(n * deg) >= 100 ? 0 : 1) + "°"
      : "—";
  const time = (ms) =>
    Number.isFinite(ms) ? new Date(ms).toISOString().slice(11, 19) + "Z" : "—";
  const ageLabel = (n) =>
    Number.isFinite(n)
      ? n < 60
        ? Math.round(n) + "s"
        : Math.floor(n / 60) + "m" + String(Math.floor(n % 60)).padStart(2, "0")
      : "—";
  const tags = {
    "Wind sensor": "W1G sensor reference",
    Helm: "Steering assembly",
    Leak: "Water detector location, not the leak origin",
    "Cat-M": "Radio assembly reference",
  };
  // Null slots are gaps. Never draw a baseline value to stand in for a gap.
  function trace(values, stale) {
    const n = values?.length || 0;
    const valid = (v) => Number.isFinite(v);
    const max = Math.max(0.2, ...(values || []).filter(valid).map(Math.abs));
    const x = (i) => 4 + (156 * i) / Math.max(n - 1, 1),
      y = (v) => 16 - (v / max) * 13;
    let p = "",
      tip = "";
    for (let i = 0; i < n; i++) {
      if (!valid(values[i])) continue;
      const xx = x(i).toFixed(2),
        yy = y(values[i]).toFixed(2);
      const single = !valid(values[i - 1]) && !valid(values[i + 1]);
      p += (valid(values[i - 1]) ? "L" : "M") + xx + " " + yy;
      if (single)
        tip += `<circle cx="${xx}" cy="${yy}" r="1.4" fill="currentColor"/>`;
      if (i === n - 1)
        tip += `<circle cx="${xx}" cy="${yy}" r="2.5" fill="currentColor"/>`;
    }
    const el = $("#heave-trace");
    el.classList.toggle("muted-trace", stale);
    el.dataset.samples = String(values?.filter(valid).length || 0);
    el.innerHTML = `<path d="M4 16H162M4 4V28M56 4V28M108 4V28M160 4V28" stroke="#294654" fill="none"/>
   <path d="${p}" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" fill="none"/>${tip}`;
    el.parentElement.dataset.tip = `30 one-second estimates at the selected clock. Centre line = 0 m. Scale ±${max.toFixed(2)} m. Breaks indicate missing reports.`;
  }
  function panel() {
    const host = document.createElement("section");
    host.id = "telemetry-panel";
    host.setAttribute("aria-label", "Received vessel state");
    host.innerHTML = `<div class="pose-stage">
   <canvas id="pose" tabindex="0" aria-label="3D reported vessel. Drag to orbit, scroll to zoom, double-click to reset."></canvas>
   <div id="pose-status" tabindex="0"></div>
   <span id="nav-state" tabindex="0" data-tip="Navigation light group indication. Symbols use port, starboard and stern references only. Hardware, sectors and visibility remain unverified."></span>
   <div id="missing-pose" hidden></div>
   <div id="fault-state" tabindex="0"></div>
   <div class="pose-actions">
   <button id="pose-under" data-tip="Check the underside and steering assembly" aria-label="View underside">${icon("underside")}</button>
   <button id="pose-expand" data-tip="Expand reported vessel" aria-label="Expand reported vessel">${icon("expand")}</button></div>
   </div>
   <div id="heave-row">
    <div tabindex="0" id="heave-read"><small>Heave est</small><b id="heave-value"></b></div>
    <div tabindex="0" class="history-plot"><svg id="heave-trace" viewBox="0 0 165 32" preserveAspectRatio="none"></svg><em>30 s</em></div>
   </div>
   <div id="pose-data"></div>
   <div id="pose-times"></div>`;
    host.querySelector("#pose-expand").onclick = () => {
      expanded = !expanded;
      layout();
    };
    host.querySelector("#pose-under").onclick = () => {
      if (!renderer) return;
      under = !under;
      under ? renderer.underside() : renderer.reset();
      layout();
    };
    host.querySelector("#pose").onkeydown = (e) => {
      if (["Enter", " "].includes(e.key)) {
        e.preventDefault();
        expanded = !expanded;
        layout();
      }
      if (e.key === "Home") {
        renderer?.reset();
        under = false;
        layout();
      }
    };
    new ResizeObserver(() => {
      if (host.isConnected && host.clientWidth && last) paint(last);
    }).observe(host);
    return host;
  }
  function update() {
    const parent = $("#telemetry-anchor");
    if (!parent) {
      document.body.classList.remove("large-pose");
      return;
    }
    node ??= panel();
    if (node.parentElement !== parent) parent.replaceChildren(node);
    const frame = packet(current());
    if (last && last.vessel !== frame.vessel) {
      under = false;
      renderer?.reset();
    }
    last = frame;
    layout();

    paint(frame);
  }
  function layout() {
    const visible = !!$("#telemetry-anchor");
    document.body.classList.toggle(
      "large-pose",
      visible && expanded && !dialMode,
    );
    if (!visible) return;
    document.body.classList.toggle("dial-mode", dialMode);
    const arrow = $("#pose-expand"),
      button = $("#pose-under");
    arrow.innerHTML = icon(expanded ? "contract" : "expand");
    arrow.dataset.tip = expanded
      ? "Compact reported vessel"
      : "Expand reported vessel";
    arrow.setAttribute("aria-label", arrow.dataset.tip);
    arrow.setAttribute("aria-pressed", String(expanded));
    button.setAttribute("aria-pressed", String(under));
    button.innerHTML = icon(under ? "back" : "underside");
    button.dataset.tip = under
      ? "Restore viewing angle"
      : "Check the underside and steering assembly";
    button.setAttribute("aria-label", button.dataset.tip);
    $("#instrument-switch").innerHTML = dialMode ? icon("cube") : icon("dial");
    $("#instrument-switch").setAttribute("aria-pressed", String(!dialMode));
    $("#instrument-switch").dataset.tip = dialMode
      ? "Show 3D vessel and reported state"
      : "Show heading and wind dial";
    $("#instrument-switch").setAttribute(
      "aria-label",
      $("#instrument-switch").dataset.tip,
    );
  }
  function switchView() {
    dialMode = !dialMode;
    expanded = false;
    update();
  }

  function paint(q) {
    // All properties in this section come from one packet and identity.
    if (!node?.isConnected || !q || q.vessel !== state.focus) return;
    const usable =
      !!q.valid &&
      !q.stale &&
      [q.heading, q.roll, q.pitch].every(Number.isFinite);
    const canvas = $("#pose");
    const stage = $(".pose-stage");
    node.dataset.vessel = q.vessel;
    node.dataset.capture = q.utcMs ?? "";
    node.dataset.received = q.receivedMs ?? "";
    node.dataset.stale = String(q.stale);
    let result = { absent: !usable, unlocated: q.faults || [] };
    if (
      window.poseView &&
      globalThis.poseGeometry &&
      !dialMode &&
      stage.clientWidth &&
      stage.clientHeight
    ) {
      if (!renderer) renderer = poseView(globalThis.poseGeometry, canvas);
      if (renderer) result = renderer.draw(q) ?? result;
    }
    const absent = result.absent || !usable;
    canvas.style.visibility = absent ? "hidden" : "visible";
    canvas.tabIndex = absent ? -1 : 0;
    $("#pose-under").disabled = absent;
    $("#missing-pose").hidden = !absent;
    $("#missing-pose").textContent = q.stale
      ? "Stale fix"
      : !usable
        ? "No pose"
        : "3D unavailable";
    const label = q.stale
      ? "Stale"
      : !usable
        ? "No report"
        : state.back
          ? "Replay"
          : state.paused
            ? "Paused"
            : "Sim RX";
    const age = ageLabel(q.age);
    const status = $("#pose-status");
    status.textContent = label + (age !== "—" ? " · " + age : "");
    status.className =
      q.stale || state.back ? "amber" : !usable ? "muted" : "violet";
    status.dataset.tip = `${q.vessel} · captured ${time(q.utcMs)}, received ${time(q.receivedMs)}. Simulated SC-01 WASM roll, pitch, heave and angle feedback. Scripted heading, link, light and fault indications.`;
    const lights = usable ? q.navLights : null;
    $("#nav-state").innerHTML =
      icon("lamp") +
      (lights === true ? "Nav on" : lights === false ? "Nav off" : "Nav ?");
    $("#nav-state").className = lights === true ? "lights-on" : "muted";
    const problems = usable && Array.isArray(q.faults) ? q.faults : null;
    const fault = $("#fault-state");
    fault.className = problems?.length ? "amber" : "muted";
    fault.textContent = problems?.length
      ? problems.join(" · ")
      : problems
        ? "Clear"
        : "Faults ?";
    fault.dataset.tip = problems?.length
      ? problems
          .map(
            (k) =>
              k +
              " · " +
              (result.unlocated?.includes(k)
                ? "Unlocated"
                : tags[k] || "Unlocated"),
          )
          .join(". ") +
        (q.helmInhibit
          ? ". Steering inhibit reported."
          : ". No steering inhibit reported.")
      : "Reported onboard diagnostics only. A missing report never means clear.";
    const heave = usable ? q.heave : null;
    $("#heave-value").innerHTML =
      fmt(heave, 2) + ' <span class="units">m</span>';
    $("#heave-read").dataset.tip =
      "Heave at centre of gravity, positive up relative to local mean. Simulated estimate " +
      (Number.isFinite(heave)
        ? `at ${time(q.heaveAtMs)} · age ${((stamp(state.sec - state.back) - q.heaveAtMs) / 1000).toFixed(2)} s.`
        : "unavailable.");
    trace(q.history, q.stale);
    const cell = (key, value, tip) =>
      `<div tabindex="0" data-tip="${tip}"><small>${key}</small><b>${value}</b></div>`;
    const read = (key) => (usable ? q[key] : null);
    const display = [
      cell(
        "HDG",
        plotter.bearing(read("heading")),
        "Received scripted true heading. Yaw is clockwise from north. Course over ground is independent.",
      ),
      cell(
        "Roll",
        degrees(read("roll")),
        "Reported roll. Positive starboard down.",
      ),
      cell("Pitch", degrees(read("pitch")), "Reported pitch. Positive bow up."),
      cell(
        "Wing est",
        degrees(read("wing")),
        "Simulated wing encoder feedback. Positive counterclockwise from above. No commanded angle shown.",
      ),
      cell(
        "Rud est",
        degrees(read("rudder")),
        "Simulated rudder position feedback. Positive counterclockwise from above. No commanded angle shown.",
      ),
    ].join("");
    if ($("#pose-data").childElementCount) {
      const template = document.createElement("template");
      template.innerHTML = display;
      const cells = $$("#pose-data b");
      template.content
        .querySelectorAll("b")
        .forEach((x, i) => (cells[i].textContent = x.textContent));
    } else $("#pose-data").innerHTML = display;
    $("#pose-times").innerHTML =
      `<span>Capture <time>${time(q.utcMs)}</time></span><span>RX <time>${time(q.receivedMs)}</time></span>`;
  }
  return { packet, tick, update, switchView };
})();
