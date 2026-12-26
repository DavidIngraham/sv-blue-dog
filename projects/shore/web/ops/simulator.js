// Sandbox-only truth and controls. The operational view imports no sample,
// fault, radio or estimator from the simulator. Reports travel via the station.
import { esc, fmt } from "../common.js";
import { fleet as station, members } from "../station.js";

export function clockPanel({
  $,
  $$,
  state,
  current,
  fleet,
  user,
  notify,
  icon,
  clearDraft,
  render,
  refresh,
}) {
  let host,
    opening,
    focused,
    setting = false;
  const status = $("#sim-status"),
    body = $("#sim-body"),
    root = $("#preview");
  const drafts = new Map();
  const seaName = (s) => Object.keys(s.edits).length ? "Custom · " + s.preset : s.preset;
  const activeSea = (s) =>
    `${s.site} · ${s.wave ? fmt(s.period, 2) : "—"} / ${s.swell ? fmt(s.swellPeriod, 2) : "—"} s` +
    (s.wake ? " · Wake" : "");
  const options = (rows, value) =>
    rows
      .map(
        (x) =>
          `<option value="${esc(x)}" ${value === x ? "selected" : ""}>${esc(x)}</option>`,
      )
      .join("");
  const menu = (name, label, choices, value) =>
    `<label class="label">${label}<select id="${name}" data-setting="${name}" aria-label="${label}">${options(choices, value)}</select></label>`;
  const toggle = (id, label, value) =>
    `<button data-toggle="${id}" aria-pressed="${!!value}" class="outline ${value ? "on" : ""}">${label}</button>`;
  const limit = (
    name,
    label,
    min,
    max,
    step,
    units,
    value,
    commit = false,
  ) => `<label class="label" for="env-${name}">${label}<output>${fmt(value, 2)} ${units}</output></label>
 <input type="range" aria-label="${label}" data-unit="${units}" id="env-${name}" data-${commit ? "environment" : "setting"}="${name}" min="${min}" max="${max}" step="${step}" value="${value}">`;
  const active = () => !!host && focused && !setting;
  function read() {
    if (!host || !focused || $("#simulation").hidden) return;
    const s = host.snapshot(focused);
    if (!s) return;
    if (s.study) {
      const v = s.study, wavesOnly = v.observer != null;
      root.dataset.study = v.name;
      root.dataset.clock = v.seconds;
      status.innerHTML = `<b>${esc(v.name)}</b><span class="flex"></span><em>${wavesOnly ? "Waves only" : esc(v.terminal || v.mode)}</em><time>T+${fmt(v.observer ?? v.seconds, 1)} s</time>`;
      const clock = $("#study-rate");
      const stop = $("#study-stop");
      const wing = $("#study-trim");
      if (wing) wing.textContent = v.wing;
      if (stop) stop.textContent = v.terminal ? `Hull stopped · ${fmt(v.seconds, 2)} s · ${v.terminal}` : "";
      if (clock)
        clock.textContent = v.terminal && (!wavesOnly || v.observer >= v.seconds + 60)
          ? "Ended" : fmt(v.rate, 2) + "×";
      return;
    }
    delete root.dataset.study;
    root.dataset.clock = s.trial_s ?? "";
    status.innerHTML = `<b>${esc(current()?.name)}</b><span class="flex"></span><em>${esc(s.terminal || s.fault || (s.run ? "Running" : "Paused"))}</em><time>T+${fmt(s.trial_s, 1)} s</time>`;
    const values = $("#truth-data");
    if (!setting) body.inert = !!state.back;
    if (values)
      values.innerHTML = [
        ["HDG", fmt(s.heading_deg, 1) + "°"],
        ["SOG", fmt(s.speed_mps, 1) + " m/s"],
        ["Heel", fmt(s.heel_deg, 1) + "°"],
        ["Rate", fmt(s.rate, 2) + "×"],
        ["Lag", fmt(s.lag_s, 1) + " s"],
        ["Memory", fmt(s.memory_mb, 1) + " MiB"],
      ]
        .map(([k, v]) => `<span><small>${k}</small>${v}</span>`)
        .join("");
    const trim = $("#truth-wing");
    if (trim) trim.textContent = s.wing ?? "";
    const boot = $("#truth-boot");
    if (boot)
      boot.textContent = [
        user.platform ? "No lab" : "HAB-01A",
        "Trial boot " + (s.boot_epoch ?? "—"),
        s.rebooted ? "restarted" : null,
        s.edge?.running
          ? "FW v" + s.edge.running.version + " · slot " + s.edge.running.slot
          : null,
        "Modeled solar " + (Number.isFinite(s.solar_model_w) ? fmt(s.solar_model_w, 1) + " W" : "—"),
      ]
        .filter(Boolean)
        .join(" · ");
    root.dataset.cycle = s.cycle ?? "";
    root.dataset.queued = s.queued ?? "";
    root.dataset.path = s.linkActive ?? "";
    const spacing = $("#truth-spacing");
    if (spacing)
      spacing.textContent = Number.isFinite(s.nearest_m)
        ? `Near ${s.nearest_id} ${fmt(s.nearest_m, 0)} m · Min ${s.closest_id} ${fmt(s.closest_m, 0)} m`
        : "";
    const link = $("#sim-link");
    if (link)
      link.textContent = [
        s.linkActive,
        s.reason,
        s.fault,
        "Q " + (s.queued ?? "—"),
        s.cycle != null ? "#" + s.cycle : "",
      ]
        .filter(Boolean)
        .join(" · ");
    const display = $("#shared-radio");
    if (display) {
      const { report: g, local, fleetLoad } = s.gateway;
      display.hidden = !local;
      // This is an evidence warning for a tested traffic mix, never an
      // admission limit. Do not copy simulation queue depth to Operations.
      const pressure =
        local >= 12
          ? " · Overload in 12-boat test"
          : fleetLoad > 0 && g?.remaining_bytes === 0
            ? " · Window full"
            : "";
      display.classList.toggle("amber", !!pressure);
      display.textContent = local
        ? `LoRa · ${local} hulls · Q ${fleetLoad} · ${g ? `${g.used_bytes}/${g.budget_bytes} B in ${g.window_s}s` : "Awaiting"}${pressure}`
        : "";
      display.dataset.used = g?.used_bytes ?? "";
      display.dataset.total = g?.total_bytes ?? "";
      display.dataset.count = local;
      display.dataset.queued = fleetLoad;
      display.dataset.retry = g?.retry_utc ?? "";
    }
    if ($("#run-trial")) $("#run-trial").textContent = s.run ? "Pause" : "Run";
    if ($("#advance")) $("#advance").disabled = !!s.run || !!s.terminal;
  }
  const windModel =
    "Active weather, independent of pending edits. Compensated checks paths after motion correction. Behavioral checks modeled paths before correction. Firmware processes paired synthetic ADC shots first. Both serial modes check raw disagreement before motion correction and can reject more reports. Disconnected suppresses every head reply. The independent roll estimate uses measured motion. Positive torque lowers the starboard side. Uncertain means the estimate is within the calibration error band or vertical motion may dominate. A short passive coast may allow a fresh reading before retrieval. A return command does not confirm recovery.";
  const weatherHint = (name, p) =>
    (name === "Installed" ? "Gorge breeze" : name) +
    ` · ${p.site}. Wind sea ${fmt(p.wave, 3)} m at ${fmt(p.period, 3)} s. ` +
    (p.swell ? `Swell ${fmt(p.swell, 3)} m at ${fmt(p.swellPeriod, 3)} s. ` : "No incoming train. ") +
    (p.rain ? "" : "No imposed rain. Spray remains active. ") +
    (name === "Swell" ? "Incoming peak and height follow wind history and available fetch. " : "") +
    "Preview until Restart with conditions.";
  const stressHint =
    "Synthetic single train at the active start, using the Hatchery reference. Separate solver, no release or fleet telemetry. The fleet continues on its own clock.";
  function stressControls(s) {
    if (s.study.wing) {
      const wave = s.study.swell;
      body.innerHTML = `<section class="section">
        <button class="wide" id="leave-stress" data-run="leave">← Return to fleet simulator</button>
        <div class="row reason amber"><b>Virtual · No release</b><output id="study-rate"></output></div>
        <div class="reason">${esc(s.site)} · ${esc(s.study.comparison)}${s.study.comparison.startsWith("Reference") ? "" : " · " + esc(s.windHead) + " W1G"}</div>
        <div class="reason">Incoming Hs ${fmt(wave.hs, 3)} m · Tp ${fmt(wave.period, 2)} s</div>
        <div class="reason">80 m east from launch · Swell preset · First stop or 60 s maximum</div>
        <div class="reason" id="study-trim"></div>
        <div class="reason amber" id="study-stop"></div>
        <button class="outline wide" data-run="trim">Replay Swell trim</button>
        </section>`;
      body.scrollTop = 0;
      return;
    }
    const r = host.references[s.study.name], spec = r.jonswap;
    body.innerHTML = `<section class="section">
      <button class="wide" id="leave-stress" data-run="leave" data-tip="Close the isolated preview. The fleet keeps its active weather and clock.">← Return to fleet simulator</button>
      <div class="row reason amber" tabindex="0" data-tip="${stressHint}"><b>Virtual · No release</b><output id="study-rate"></output></div>
      <div class="reason amber" id="study-stop" tabindex="0" data-tip="After termination, the fixed camera shows only the exported wave field for 60 more seconds. No hull state is estimated after this point."></div>
      <div class="reason">${esc(s.site)} · 16 bins</div>
      <div class="truth-grid">${[
        ["Hs", r.hs + " m"], ["Tp", r.period + " s"], ["Spread", spec.stress_spread_deg + "°"],
        ["Wind E", r.wind[0] + " m/s"], ["Flow E", r.current[0] + " m/s"], ["Peak γ", spec.gamma],
      ].map(([k, v]) => `<span><small>${k}</small>${v}</span>`).join("")}</div>
      ${referenceButtons(s.study.name)}
      </section>`;
    body.scrollTop = 0;
  }
  function referenceButtons(selected) {
    return `<div class="segment">${Object.entries(host.references).map(([name, r]) =>
      `<button class="${name === selected ? "on" : ""}" data-stress="${esc(name)}" aria-label="${esc(name)}" data-tip="${esc(name)} · ${r.hs} m at ${r.period} s. ${stressHint}">${esc(name.replace("Hatchery ", ""))}</button>`,
    ).join("")}</div>`;
  }
  function controls() {
    if (!host || !focused) return;
    const s = host.snapshot(focused);
    if (!s) {
      body.innerHTML = '<div class="section">No simulation</div>';
      return;
    }
    if ($("#open-experiments")) $("#open-experiments").hidden = !!s.study;
    if (s.study) {
      $("#simulation .sim-label").textContent = s.study.wing ? "TRIM" : "STRESS";
      stressControls(s);
      read();
      return;
    }
    studyLabel();
    const y = body.scrollTop;
    const draft = drafts.get(focused);
    const pending = host.previewConditions(focused, draft);
    const preset = Object.keys(pending.edits).length ? null : pending.preset;
    body.innerHTML = `<section class="section">
    <div class="truth-grid" id="truth-data"></div>
    <div id="truth-model" tabindex="0" data-tip="${esc(windModel)}">${esc(seaName(s))} · W1G ${esc(s.windHead.toLowerCase())}</div>
    <div id="truth-sea" class="muted" tabindex="0" data-tip="Active start and intrinsic peak periods for wind sea / swell. The moving boat can encounter crests at different intervals.">${esc(activeSea(s))}</div>
    <div id="truth-wing" class="reason" tabindex="0" data-tip="Simulated shaft angle and requested angle relative to broadside. Wind age uses the last accepted W1G capture. Rig angle is relative to the bow, positive to port. The projected estimate cannot renew a drive command."></div>
    <div id="truth-boot" class="muted" tabindex="0" data-tip="Trial seconds start with seven seconds of estimator warm-up. The station UTC clock keeps running during a pause or a slow physics step."></div><div id="truth-spacing" data-tip="Paired simulator positions only. The minimum resets with a restart."></div>
    <div class="segment"><button id="run-trial" data-toggle="run">Run</button><button id="advance" data-run="advance">+5 s</button><button id="restart" data-run="reset" data-tip="Restart the active trial and discard pending conditions.">Restart</button></div>
    ${menu("camera", "Camera", s.cameras || ["Reach", "Chase", "Beam", "Aerial", "Bow", "W1G"], s.camera)}
    </section><section class="section">
    <div class="row"><small>Communications</small></div>
    ${menu("link", "Path", ["Auto", "LTE", "LoRa", "Dock", "Offline"], s.link)}
    ${s.link === "Auto" ? `<div class="twocol">${toggle("catm", "Cat-M", s.catm)}${toggle("lora", "LoRa", s.lora)}</div>` : ""}
    <div id="sim-link" class="reason"></div>
    <button class="wide outline" data-run="challenge" data-tip="Simulation only. Force every boat onto one LoRa gateway with a shared 1,536-byte window every 5 seconds. Restore prior link selections with a second click." aria-pressed="${!!s.gateway.challenge}">${s.gateway.challenge ? "Restore fleet links" : "Fleet on LoRa"}</button>
    <div class="reason" id="shared-radio" tabindex="0" data-tip="Simulation. Q counts queued reports. Twelve hulls recording every 7.5 s needed ≥125,200 B in five minutes against 92,160 B available. Four simultaneous holds and 10% lost acknowledgments gave a 32.3 s update gap. Six passed that software test. No field limit established."></div>
    ${limit("delay", "Latency", 0, 3000, 20, "ms", s.delay)}
    ${limit("loss", "Loss", 0, 100, 1, "%", s.loss)}
    <button data-run="step" class="wide outline" data-tip="Poll the active link for pending messages">Exchange</button>
    ${menu("nav", "Sim lights", ["Unknown", "On", "Off"], s.nav == null ? "Unknown" : s.nav ? "On" : "Off")}
    <button data-run="helm_fault" class="wide stop" data-tip="Latch steering overload on this simulated device. Survives a controller restart.">Latch helm fault</button></section>
    <details open class="section"><summary>Conditions <small id="env-state">${draft ? "· Preview" : ""}</small></summary>
    ${menu("site", "Start", s.sites, pending.site)}
    ${menu("wind-head", "W1G", ["Compensated", "Behavioral", "Firmware", "Disconnected"], pending.windHead)}
    ${menu("session-type", "Session", ["Free sailing", "Timed recording"], pending.timed ? "Timed recording" : "Free sailing")}
    <div class="twocol">${Object.entries(pending.presets)
      .map(
        ([k, p]) =>
          `<button class="outline ${preset === k ? "on" : ""}" data-weather="${k}" data-tip="${esc(weatherHint(k, p))}" aria-pressed="${preset === k}">${k}</button>`,
      )
      .join("")}<button class="outline ${pending.wake ? "on" : ""}" data-run="wake" aria-pressed="${pending.wake}" data-tip="Add one finite crossing wake to the trial. Off in all named weather cases.">Passing wake</button></div>
    ${[
      ["wind", "Wind E", -16, 16, 0.1, "m/s"],
      ["cross", "Wind N", -16, 16, 0.1, "m/s"],
      ["flow", "Current E", -2, 2, 0.01, "m/s"],
      ["drift", "Current N", -2, 2, 0.01, "m/s"],
      ["rain", "Rain forcing", 0, 1, 0.01, "×"],
      ["wave", "Wind sea Hs", 0, 0.6, 0.01, "m"],
      ["period", "Wind sea Tp", 1, 15, 0.01, "s"],
      ["swell", "Swell Hs", 0, 0.6, 0.01, "m"],
      ["swellPeriod", "Swell Tp", 1, 15, 0.01, "s"],
      ["duration", "Trial", 30, 900, 30, "s"],
    ]
      .filter(([key]) => (key !== "duration" || pending.timed) &&
        (!key.startsWith("swell") || pending.source.jonswap.swell !== null))
      .map((row) => limit(...row, pending[row[0]], true))
      .join("")}
    ${pending.source.jonswap.swell === null ? '<div class="reason" tabindex="0" data-tip="The current weather history has no incoming train here. Select Swell for a fetch-based comparison.">Swell · Absent</div>' : ""}
    <button class="outline wide" data-run="conditions" data-tip="Restart with the selected conditions. A timed recording stops the simulation; mission deadlines are set in Operations.">Restart with conditions</button>
    </details>
    <label class="reason" for="stability">Swell comparison · isolated</label>
    <select class="wide" id="stability">${["Standard", "Reference", "Reference + launch", "Reference + control", "Reference + balance", "W1G + control", "W1G + backup", "Combined"].map(x => `<option>${x}</option>`).join("")}</select>
    <div class="reason">Reference replaces W1G with ideal rig wind. Control includes a restrained launch. Combined adds backup wind and a mast balance to predictive control.</div>
    <button class="outline wide" data-run="trim" data-tip="Isolated 80 m eastbound trial from the active start with the selected wind model and standard Swell. The fleet keeps running. No orders sent.">Run Swell trim trial</button>
    <section class="section"><small tabindex="0" data-tip="${stressHint}">Hatchery · Virtual stress only</small>${referenceButtons()}</section>
    ${
      user.platform
        ? ""
        : `<details class="section" id="lab"><summary>Science</summary><label class="label">Product<input name="quantity" value="wind_speed" maxlength="60"></label>
    <label class="label">Units<input name="unit" value="m/s" maxlength="24"></label>
    <label class="label">Value<input name="value" type="number" step="any"></label>
    <label class="label">Uncertainty<input name="uncertainty" type="number" min="0" value="0.1" step="any"></label>
    <button class="outline wide" data-run="sample">Record sample</button></details>`
    }
    ${
      user.static || user.role !== "admin"
        ? ""
        : `<details class="section" id="test-updates"><summary>Update trials</summary>
    <div class="twocol">${Object.entries({
      base: "Chart",
      closure: "Closure",
      level: "Level",
      ota: "Firmware",
    })
      .map(
        ([k, v]) => `<button class="outline" data-package="${k}">${v}</button>`,
      )
      .join("")}</div>
    <button class="outline wide" data-boot="restart">Restart controller</button>
    <div class="twocol"><button class="outline" data-boot="healthy">Boot OK</button><button class="outline" data-boot="failed">Fail boot</button></div></details>`
    }`;
    body.scrollTop = y;
    read();
  }
  async function send(next) {
    if (!active() || state.back || !state.demo) return;
    setting = true;
    const id = focused;
    const details = $$("#sim-body details").map((d) => d.open);
    body.inert = true;
    try {
      await host.configure(id, next);
      if (next.reset) drafts.delete(id);
      if (next.package) notify("Draft ready · Transfers");
      if (id === focused) {
        controls();
        $$("#sim-body details").forEach((d, i) => (d.open = details[i]));
      }
      await refresh();
    } catch (e) {
      notify(e.message);
    } finally {
      setting = false;
      body.inert = !!state.back;
    }
  }
  async function viewStress(name) {
    const id = focused;
    if (!state.demo || (name && state.back)) return;
    const comparison = $("#stability")?.value ?? host.snapshot(id)?.study?.comparison;
    setting = true;
    if ($("#open-experiments")) $("#open-experiments").hidden = true;
    body.inert = true;
    clearDraft();
    render();
    try {
      await host.stress(id, name, comparison);
      if (id === focused) {
        controls();
        const target = name ? $("#leave-stress") : $("[data-stress]");
        body.inert = false;
        target?.focus();
      }
    } catch (e) {
      if (id === focused) controls();
      notify(e.message);
    } finally {
      setting = false;
      body.inert = !!state.back && !host.snapshot(focused)?.study;
    }
  }
  function preview(change, selector) {
    const draft = drafts.get(focused) || {};
    if (change.preset) {
      // Reset only weather overrides. A pending start/time remains explicit.
      drafts.set(focused, { site: draft.site, windHead: draft.windHead, duration: draft.duration, timed: draft.timed, ...change });
    } else drafts.set(focused, { ...draft, ...change });
    if (!selector) return;
    const open = $$("#sim-body details").map((d) => d.open);
    controls();
    $$("#sim-body details").forEach((d, i) => (d.open = open[i]));
    $(selector)?.focus({ preventScroll: true });
  }
  body.oninput = (e) => {
    const field = e.target;
    if (field.dataset.environment) {
      const key = field.dataset.environment;
      preview({ [key]: Number(field.value) });
      $("#env-state").textContent = "· Preview";
      if (key !== "duration")
        for (const b of $$("[data-weather]")) {
          b.classList.remove("on");
          b.setAttribute("aria-pressed", "false");
        }
    }
    if (field.type === "range")
      field.previousElementSibling.querySelector("output").textContent =
        field.value + " " + field.dataset.unit;
  };
  body.onchange = (e) => {
    const input = e.target,
      key = input.dataset.setting;
    if (!key) return;
    const v = input.value;
    if (key === "site") return preview({ site: v }, "#site");
    if (key === "wind-head") return preview({ windHead: v }, "#wind-head");
    if (key === "session-type") return preview({ timed: v === "Timed recording" }, "#session-type");
    send({
      [key]:
        key === "nav"
          ? v === "Unknown"
            ? null
            : v === "On"
          : input.type === "range"
            ? Number(v)
            : v,
    });
  };
  body.onclick = async (e) => {
    const b = e.target.closest("button");
    if (!b || !active()) return;
    const d = b.dataset;
    if (d.run === "trim") return viewStress("Swell trim");
    if (d.stress || d.run === "leave") return viewStress(d.stress);
    if (d.run === "challenge") {
      if (state.back || !state.demo) return;
      clearDraft();
      host.challenge();
      controls();
      render();
      return;
    }
    if (d.weather) {
      return preview({ preset: d.weather }, `[data-weather="${d.weather}"]`);
    }
    if (d.run === "wake")
      return preview({ wake: b.getAttribute("aria-pressed") !== "true" }, '[data-run="wake"]');
    if (d.run === "conditions")
      return send({ reset: true, ...drafts.get(focused) });
    if (d.run === "sample" && !user.platform) {
      const [name, unit, value, uncertainty] = $$("#lab input").map((el) =>
        el.value.trim(),
      );
      if (
        !name ||
        !unit ||
        !value ||
        !uncertainty ||
        !Number.isFinite(+value) ||
        !(+uncertainty >= 0)
      )
        return notify("Invalid sample");
      return send({
        sample: { name, unit, value: +value, uncertainty: +uncertainty },
      });
    }
    if (d.package) {
      const id = focused;
      const { confirmStep } = await import("../common.js");
      if (
        (await confirmStep(
          "Simulation · " + b.textContent,
          id + " · draft for approval",
          "Create draft",
        )) &&
        id === focused
      )
        return send({ package: d.package });
      return;
    }
    if (d.boot) return send({ boot: d.boot });
    if (d.toggle)
      return send({ [d.toggle]: !host.snapshot(focused)[d.toggle] });
    if (d.run) return send({ [d.run]: d.run === "advance" ? 5 : true });
  };
  function focus(id) {
    if (!id || focused === id) return;
    focused = id;
    if (host) {
      host.focus(id);
      if (loading) {
        if (experiments) experiments.focus(id);
        else closeExperiments();
        studyLabel();
      }
      controls();
    }
  }
  async function open() {
    if (!user.demo) return;
    if (!host) {
      if (opening) return opening;
      status.textContent = "Loading sailing model…";
      opening = (async () => {
        if (state.back) throw Error("Return to live reports first");
        // Enrol only at intentional simulator launch. A query string on
        // Operations or a saved panel layout cannot create demo devices.
        if (!user.static && user.role === "admin") {
          await station({ op: "init", vessels: members() });
          await refresh();
        }
        if (!state.connected || state.back) throw Error("No current station snapshot");
        const ids = fleet.map((v) => v.id);
        if (!ids.length) throw Error("No assigned devices");
        focused = current()?.id || ids[0];
        const { mountSimulator } = await import("../sim/host.js");
        host = await mountSimulator(root, user, {
          focus: focused,
          vessels: ids,
        });
        host.focus(focused);
        controls();
        experimentTabs();
        setInterval(read, 300);
        addEventListener("pagehide", () => host?.dispose(), { once: true });
        new ResizeObserver(() => {
          if (!root.hidden && root.clientWidth) host?.resize();
        }).observe(root);
      })();
      try {
        await opening;
      } catch (e) {
        status.textContent = e.message;
        throw e;
      } finally {
        opening = null;
      }
    } else {
      host.resize();
      read();
    }
  }
  let experiments, loading;
  function studyLabel() {
    $("#simulation .sim-label").textContent = loading
      ? "STUDY · " + (current()?.name || focused)
      : "TRUTH";
  }
  function closeExperiments() {
    if (!loading) return;
    loading.abort();
    loading = null;
    experiments?.dispose();
    experiments = null;
    const panel = $("#experiment-dock");
    panel.replaceChildren();
    panel.hidden = true;
    panel.dataset.ready = "false";
    $("#close-experiments").hidden = true;
    $("#open-experiments").hidden = false;
    $("#simulation").classList.remove("research");
    studyLabel();
    status.hidden = false;
    root.hidden = body.hidden = false;
    host?.resize();
  }
  function experimentTabs() {
    if (
      !user.static ||
      user.platform ||
      !document.querySelector('meta[name="blue-experiments"]')
    )
      return;
    const tab = document.createElement("div");
    tab.className = "sim-research";
    tab.innerHTML =
      '<button id="open-experiments" data-tip="Isolated numerical experiments using a copy of the selected trial">Experiments</button><button id="close-experiments" hidden data-tip="Discard this study and return to the running fleet exercise. Studies have their own clock and cannot issue fleet commands.">← Return to fleet simulator</button>';
    // Keep the weather and W1G model in view on a phone. Only a running
    // study needs a separate row for returning to the fleet.
    $("#simulation [data-hide=sim]").before(tab.firstElementChild);
    status.after(tab);
    const panel = document.createElement("div");
    panel.id = "experiment-dock";
    panel.hidden = true;
    body.after(panel);
    const requested = new URLSearchParams(location.search).get("experiment");
    async function start() {
      if (loading) return;
      const token = (loading = new AbortController());
      const tool = requested === "h1" ? "h1" : "solar";
      const mount = document.createElement("div");
      mount.className = "blue-experiment";
      panel.replaceChildren(mount);
      panel.dataset.experiment = tool;
      $("#open-experiments").hidden = true;
      $("#simulation").classList.add("research");
      studyLabel();
      status.hidden = true;
      panel.hidden = $("#close-experiments").hidden = false;
      root.hidden = body.hidden = true;
      mount.textContent = "Loading experiment…";
      try {
        const { mountExperiments } = await import("../sim/experiments.js");
        if (token.signal.aborted) return;
        mount.replaceChildren();
        const api = await mountExperiments(mount, {
          focus: focused,
          signal: token.signal,
          tool,
          snapshot: (id) => host.snapshot(id),
          job: (id) => host.experimentJob(id),
          close: () => {
            if (loading === token) closeExperiments();
          },
        });
        if (token.signal.aborted) {
          api?.dispose();
          return;
        }
        experiments = api;
        panel.dataset.ready = "true";
      } catch (e) {
        if (token.signal.aborted) return;
        closeExperiments();
        notify(e.message);
      }
    }
    $("#open-experiments").onclick = start;
    $("#close-experiments").onclick = closeExperiments;
    addEventListener("pagehide", closeExperiments, { once: true });
    if (["h1", "solar"].includes(requested)) start();
  }
  return { open, focus, closeExperiments };
}
