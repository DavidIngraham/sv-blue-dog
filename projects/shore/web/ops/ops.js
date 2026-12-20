import {
  $,
  $$,
  api,
  post,
  put,
  collect,
  signIn,
  stop,
  notice,
  perform,
  esc,
  fmt,
  utc,
  now,
  badge,
  metric,
  table,
  json,
  options,
  dl,
  river,
  download,
  confirmStep,
  commandDetail,
} from "../common.js";
import { science } from "../science.js";
import { transfers, taskLog } from "./tasks.js";

import { bootStation, fleet } from "../station.js";
import { mountFleet } from "./fleet.js";
let workstation;
function switchTools(tools) {
  document.querySelector("#service").hidden = !tools;
  document.querySelector("#station").hidden = tools;
  document.querySelector("#service-style").media = tools ? "all" : "not all";
  for (const link of document.querySelectorAll("link[data-console]"))
    link.media = tools ? "not all" : "all";
}

let user,
  boats = [],
  boat = "",
  page = "Commands",
  seq = 0;
const admin = () => user.role === "admin";
const tabs = () => [
  "Commands",
  "Overview",
  "Science",
  "Transfers",
  ...(admin() ? ["Review", "Access", "Audit"] : []),
];
const filter = () => ({ vessel_id: boat });
const vesselNames = () => boats.map((b) => b.vessel_id);
const events = (kind) =>
  collect("/events", "events", { ...filter(), ...(kind ? { kind } : {}) });
const tasks = () => collect("/tasks", "tasks", filter());

async function init() {
  if (!document.querySelector('meta[name="blue-station"]')) switchTools(true);
  const opened =
    location.pathname.endsWith("/sim/") ||
    location.pathname.endsWith("/sim/index.html");
  user = (await bootStation(api)) || (await signIn(opened));
  if (!user) return;
  if (!user.static) boats = (await api("/vessels")).vessels;
  if (!boats.some((b) => b.vessel_id === boat))
    boat = boats[0]?.vessel_id || "";
  const target = decodeURIComponent(location.hash.slice(1));
  if (tabs().includes(target)) page = target;
  document.body.classList.add("operations");
  if (window.self !== window.top) document.body.classList.add("embedded");
  $("#main").innerHTML = `<div class="station-nav row">
    <h1>Ground control</h1>
    <label><span class="sr-only">Active vessel</span><select id="vessel" ${boats.length ? "" : "disabled"}>${boats.map((b) => `<option value="${esc(b.vessel_id)}" ${boat === b.vessel_id ? "selected" : ""}>${esc(b.label)} · ${esc(b.vessel_id)}</option>`).join("")}</select></label>
    ${user.demo ? '<span class="badge caution" title="Isolated accounts, simulated devices and test releases only">Simulation only</span>' : '<span class="badge">Station</span>'}
    <button class="ghost" id="refresh">Refresh</button>
    </div>
    <nav class="row" aria-label="Station sections">${tabs()
      .map((tab) => `<button>${tab}</button>`)
      .join("")}</nav>
    <div id="view"></div>`;
  $("#vessel").onchange = (e) => {
    boat = e.target.value;
    render();
  };
  $("#refresh").onclick = () => render();
  $$("#main nav button").forEach(
    (el) =>
      (el.onclick = () => {
        page = el.textContent;
        history.replaceState(null, "", "#" + page);
        notice("");
        render();
      }),
  );
  switchTools(false);
  workstation = await mountFleet(user, {
    openSim: opened || user.static,
    tools: tabs().filter((t) => t !== "Commands"),
    manage(section, id) {
      if (user.static || !tabs().includes(section)) return;
      page = section;
      boat = id || boat;
      $("#vessel").value = boat;
      switchTools(true);
      render();
    },
  });
  if (page !== "Commands" && !user.static) {
    switchTools(true);
    await render();
  }
}
function ageOf(e) {
  const p = e.payload,
    age = now() - e.utc_s,
    limit =
      p.low_energy === true && p.emergency === false && p.recovery === false
        ? 600
        : 120;
  return { age, limit, stale: !Number.isFinite(age) || age < 0 || age > limit };
}
function overview(e, log) {
  if (!e)
    return `<section class="panel"><h2>No status received</h2><p class="muted">Waiting for the first status from ${esc(boat)}. Check vessel assignment and telemetry transport.</p>${river()}</section>${taskLog(log, user)}`;
  const p = e.payload,
    a = ageOf(e);
  const faults = Array.isArray(p.faults)
    ? p.faults.map((f) => commandDetail(f)).join(", ")
    : String(p.faults || "");
  return `<div class="columns"><section class="card">
    <div class="box-title"><h2>${esc(boat)} · ${esc(p.mode || "Unknown mode")}</h2>${badge(a.age < 0 ? "Clock ahead" : (a.stale ? "Stale · " : "") + a.age + " s old", a.stale ? "fault" : "")}</div>
    <p class="muted">${utc(e.utc_s)} UTC · ${esc(p.path || "No path")}${p.link_reason ? ` · ${esc(p.link_mode)} · ${esc(p.link_reason)}` : ""} · stale after ${a.limit} s</p>
    ${a.stale ? '<p class="warn">Telemetry is outside its freshness window. Re-establish contact before relying on displayed values.</p>' : ""}
    ${faults || p.emergency || p.recovery ? `<p class="error">${esc([p.emergency ? "Emergency" : "", p.recovery ? "Recovery" : "", faults].filter(Boolean).join(" · "))}</p>` : ""}
    <div class="metrics">${metric("Usable energy", fmt(p.usable_wh, 1), "Wh")}${metric("Reserve", fmt(p.reserve_wh, 1), "Wh")}${metric("Speed", fmt(p.speed_mps), "m/s")}</div>
    ${dl({ Source: e.source_id, Clock: e.clock_id, Configuration: e.config_id, Record: `${e.epoch} / ${e.seq}`, "Device epoch": p.boot_epoch, "Chart revision": p.chart_revision, Gauge: p.gauge_qualified === true ? "Qualified" : "Unconfirmed", "Energy mode": p.low_energy ? "Low" : "Nominal" })}
    </section><section class="card"><h2>Last reported location</h2>${river([e])}<hr>${dl({ Latitude: fmt(p.lat_deg, 6), Longitude: fmt(p.lon_deg, 6), Datum: p.datum })}</section></div>
    <details class="panel"><summary>Original status and provenance</summary><pre>${json(e)}</pre></details>${taskLog(log.slice(-6), user)}`;
}
async function render(background = false) {
  if (page === "Commands") {
    ++seq;
    switchTools(false);
    workstation.resume(boat);
    return;
  }
  const n = ++seq,
    root = $("#view");
  if (!background)
    root.innerHTML =
      '<p class="muted" role="status">Loading station records…</p>';
  $$("#main nav button").forEach((el) =>
    el.setAttribute("aria-current", String(el.textContent === page)),
  );
  try {
    // Re-read the assigned roster on entry. A simulator in another window
    // may have enrolled additional devices since Operations was opened.
    if (!background) {
      const roster = await api("/vessels");
      if (n !== seq) return;
      boats = roster.vessels;
      if (!boats.some((b) => b.vessel_id === boat))
        boat = boats[0]?.vessel_id || "";
      const select = $("#vessel");
      select.disabled = !boats.length;
      select.replaceChildren(...boats.map(({ label, vessel_id }) =>
        new Option(label + " · " + vessel_id, vessel_id, false, vessel_id === boat)));
    }
    if (page === "Access") {
      const [people, devices] = await Promise.all([
        api("/users"),
        user.demo ? { devices: [] } : api("/devices"),
      ]);
      if (n === seq) access(root, people.users, devices.devices);
      return;
    }
    if (page === "Audit") {
      const rows = await collect("/audit", "entries");
      if (n === seq)
        root.innerHTML = `<section class="panel"><h2>Station audit</h2>${table(
          ["UTC", "Actor", "Action", "Target"],
          rows
            .reverse()
            .map(
              (e) =>
                `<tr><td>${utc(e.utc_s)}</td><td>${esc(e.actor)}</td><td>${esc(e.action)}</td><td class="snap">${esc(e.target)}</td></tr>`,
            ),
        )}</section>`;
      return;
    }
    document.body.classList.toggle("command-view", page === "Commands");
    if (!boat) {
      root.innerHTML = `<div class="empty">No vessels assigned. ${admin() ? "Register a vessel in Access." : "Contact your station administrator."}</div>`;
      return;
    }
    if (page === "Science" || page === "Review") {
      const observations = await events("science");
      if (n !== seq) return;
      if (page === "Review") {
        const tracks = await events("status");
        if (n !== seq) return;
        review(root, observations);
        const allowed = tracks.filter(
          (x) =>
            x.payload.datum === "WGS84" &&
            Number.isFinite(x.payload.lat_deg) &&
            Number.isFinite(x.payload.lon_deg) &&
            x.payload.position_valid !== false,
        );
        const preview = document.createElement("details");
        preview.className = "panel";
        preview.innerHTML = `<summary>Track publication · ${allowed.length} fixes</summary>

        ${table(
          ["Fix", "UTC", "Position", "Publication"],
          allowed
            .reverse()
            .map(
              (t) =>
                `<tr><td>#${t.id}</td><td>${utc(t.utc_s)}</td><td>${fmt(t.payload.lat_deg, 6)}, ${fmt(t.payload.lon_deg, 6)}</td><td><button data-fix="${t.id}">${t.track_published ? "Withdraw fix" : "Restore fix"}</button></td></tr>`,
            ),
        )}`;
        root.append(preview);
        for (const button of $$("[data-fix]", preview))
          button.onclick = perform(async () => {
            const t = allowed.find((x) => String(x.id) === button.dataset.fix);
            if (
              !(await confirmStep(
                button.textContent,
                `${t.vessel_id} · #${t.id} · ${utc(t.utc_s)} UTC`,
              ))
            )
              return;
            await put("/events/" + t.id + "/track", {
              published: !t.track_published,
            });
            await render();
          });
        return;
      }
      root.innerHTML = `<p class="info">Private archive · Includes unpublished and invalid values. A record does not establish scientific credit.</p><section id="science"></section><section class="panel"><div class="box-title"><h2>Source archive</h2><button class="ghost" id="download-all">Download all events</button></div><p>Includes original payloads, status, timestamps, source identities, sequence and epoch for this vessel.</p></section>`;
      science($("#science"), observations, "No numeric measurements available");
      $("#download-all").onclick = perform(async () =>
        download(
          "events.ndjson",
          "application/x-ndjson",
          (await events()).map((e) => JSON.stringify(e) + "\n").join(""),
        ),
      );
      return;
    }
    // Use exactly the current cut selected by Rust for both the overview
    // and activation defaults. Raw archive order cannot choose a controller.
    const [cut, log] = await Promise.all([fleet({op:"snapshot",limit:1}), tasks()]);
    if (n !== seq) return;
    const row = cut.vessels.find(v => v.id === boat);
    if (!row) throw Error("Vessel no longer assigned");
    const reason = !row.status && row.blocked?.motion !== "no status"
      ? commandDetail(row.blocked?.motion) : "";
    if (page === "Overview")
      root.innerHTML = reason ? `<p class="warn">${esc(reason)}</p>${taskLog(log, user)}`
        : overview(row.status, log);
    else {
      transfers(root, user, boat, row.status, log, render);
      if (reason) root.insertAdjacentHTML("afterbegin", `<p class="warn">${esc(reason)}</p>`);
    }
  } catch (e) {
    if (n !== seq) return;
    root.innerHTML = `<p class="error">Data unavailable. ${esc(e.message)}</p>`;
  }
}
function review(root, rows) {
  root.innerHTML = `<section class="panel"><h2>Science review</h2>
  ${
    rows.length
      ? rows
          .reverse()
          .map(
            (
              r,
            ) => `<details><summary>#${r.id} · ${esc(r.payload.product_id || r.schema)} · ${utc(r.utc_s)} UTC ${badge(r.published ? "Published" : r.credited ? "Credited" : r.payload.sample_valid ? "Pending" : "Invalid", r.credited ? "" : "quiet")}</summary><pre>${json(r)}</pre>
  <div class="row"><button data-id="${r.id}" title="Eligible samples appear automatically in River Watch on credit. Revoking credit withdraws the sample." data-kind="credit" ${r.credited || r.payload.sample_valid === true ? "" : "disabled"}>${r.credited ? "Revoke credit" : "Grant credit"}</button>${r.credited ? `<button data-id="${r.id}" data-kind="publication">${r.published ? "Withdraw" : "Restore"}</button>` : ""}</div></details>`,
          )
          .join("")
      : '<div class="empty">No science records to review.</div>'
  }</section>`;
  $$("[data-kind]", root).forEach(
    (b) =>
      (b.onclick = perform(async () => {
        const row = rows.find((r) => String(r.id) === b.dataset.id),
          kind = b.dataset.kind;
        if (
          !(await confirmStep(
            b.textContent,
            `Record #${row.id}, ${row.vessel_id}, ${utc(row.utc_s)} UTC · ${row.payload.product_id || row.schema}`,
          ))
        )
          return;
        await put(
          "/events/" + row.id + "/" + kind,
          kind === "credit"
            ? { credited: !row.credited }
            : { published: !row.published },
        );
        notice("Review saved for record #" + row.id);
        await render();
      })),
  );
}
function access(root, users, devices) {
  const roles = (role) => options(["operator", "admin"], role);
  const assigned = (selected) =>
    vesselNames()
      .map(
        (v) =>
          `<label class="row"><input type="checkbox" name="allowed" value="${esc(v)}" ${selected.includes(v) ? "checked" : ""}>${esc(v)}</label>`,
      )
      .join("");
  const fields = (u) =>
    `<label>Role<select name="role">${roles(u.role)}</select></label><fieldset><legend>Assigned vessels</legend>${assigned(u.vessels || []) || "Register a vessel first."}</fieldset>`;
  root.innerHTML = `<div class="columns"><div class="stack">
    <section class="card"><h2>Vessels</h2><p class="muted wrap">${esc(vesselNames().join(" · ") || "None registered")}</p><form id="new-vessel"><div class="split"><label>Vessel ID<input name="vessel_id" required></label><label>Display name<input name="label" required></label></div><button>Register vessel</button></form></section>
    <section class="card"><h2>Invite an account</h2><form id="new-user"><label>Username<input name="username" autocomplete="off" required></label>
    <label>Initial password<input type="password" name="password" autocomplete="new-password" required></label>${fields({})}<button>Create account</button></form></section></div>
    <section class="card"><h2>Station accounts</h2><p class="muted">Changes invalidate active sessions for this account. Administrators have access to every vessel.</p>
    ${users.map((u, i) => `<details><summary>${esc(u.username)} · ${esc(u.role)} ${u.enabled ? "" : badge("Disabled", "fault")}</summary><form data-user="${i}">${fields(u)}<label class="row"><input name="enabled" type="checkbox" ${u.enabled ? "checked" : ""}>Account enabled</label><button>Save access</button></form></details>`).join("")}</section></div>
    ${user.demo ? "" : `<section class="panel"><h2>Device credentials</h2><form id="issue" class="filters"><label>Vessel<select name="vessel_id">${options(vesselNames(), boat)}</select></label><label>Source ID<input name="source_id" required></label><label>Device scope<select name="scope">${options(["telemetry", "control"])}</select></label><button ${boats.length ? "" : "disabled"}>Issue credential</button></form>
    ${table(
      ["Vessel", "Source", "Scope", "Status"],
      devices.map(
        (d) =>
          `<tr><td>${esc(d.vessel_id)}</td><td>${esc(d.source_id)}</td><td>${esc(d.scope)}</td><td>${d.enabled ? `<button class="danger" data-revoke="${esc(d.id)}">Revoke</button>` : "Revoked"}</td></tr>`,
      ),
    )}</section>`}`;
  $("#new-vessel").onsubmit = perform(async (f) => {
    await post("/vessels", Object.fromEntries(new FormData(f)));
    boat = f.vessel_id.value;
    location.reload();
  });
  const account = (f) => ({
    role: f.role.value,
    vessels: new FormData(f).getAll("allowed"),
  });
  $("#new-user").onsubmit = perform(async (f) => {
    const payload = {
      ...account(f),
      username: f.username.value,
      password: f.password.value,
    };
    f.password.value = "";
    if (
      await confirmStep(
        "Create account",
        `${payload.username} · ${payload.role}`,
      )
    ) {
      await post("/users", payload);
      notice("Account created");
      await render();
    }
  });
  $$("[data-user]").forEach(
    (form) =>
      (form.onsubmit = perform(async (f) => {
        const u = users[Number(f.dataset.user)],
          body = { ...account(f), enabled: f.enabled.checked };
        if (
          !(await confirmStep(
            "Change access",
            `${u.username} · ${body.role} · ${body.enabled ? "enabled" : "disabled"}. Sessions will end.`,
          ))
        )
          return;
        await put("/users/" + encodeURIComponent(u.username), body);
        if (user.username === u.username) location.reload();
        else {
          notice("Access updated");
          await render();
        }
      })),
  );
  if (user.demo) return;
  $("#issue").onsubmit = perform(async (f) => {
    const body = Object.fromEntries(new FormData(f));
    if (
      !(await confirmStep(
        "Issue one-time credential",
        `${body.vessel_id} · ${body.source_id} · ${body.scope}`,
      ))
    )
      return;
    const result = await post("/devices", body);
    const d = document.createElement("dialog");
    d.innerHTML = `<h2>Save this credential now</h2><p>It is shown only once. Store it securely on the assigned device.</p><output>${esc(result.token)}</output><hr><form method="dialog"><button>Close and clear</button></form>`;
    d.onclose = () => {
      d.replaceChildren();
      d.remove();
      render();
    };
    document.body.append(d);
    d.showModal();
  });
  $$("[data-revoke]").forEach(
    (b) =>
      (b.onclick = perform(async () => {
        if (
          await confirmStep(
            "Revoke credential",
            "Disconnect device credential " +
              b.dataset.revoke +
              " immediately?",
          )
        ) {
          await api("/devices/" + encodeURIComponent(b.dataset.revoke), {
            method: "DELETE",
          });
          await render();
        }
      })),
  );
}
init().catch((e) => {
  switchTools(true);
  stop(e);
});
setInterval(() => {
  if (
    user &&
    page === "Overview" &&
    !document.hidden &&
    !document.querySelector("details[open]")
  )
    render(true);
}, 10000);
