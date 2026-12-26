import {
  collect,
  $,
  $$,
  post,
  notice,
  perform,
  esc,
  fmt,
  utc,
  now,
  badge,
  dl,
  json,
  options,
  confirmStep,
  sha256,
  commandDetail,
} from "../common.js";

const input = (label, name, value = "", attrs = "") =>
  `<label>${esc(label)}<input name="${name}" required value="${esc(value)}" ${attrs}></label>`;
// A grant is independent from motion and must advance its own sequence.
// Only the normal native approval path creates a signed grant.
function next(log, kind) {
  let previous = 0;
  for (const row of log)
    if (row.kind === kind && Number.isSafeInteger(row.metadata?.seq))
      previous = Math.max(previous, row.metadata.seq);
  if (previous >= Number.MAX_SAFE_INTEGER)
    throw Error("Activation sequence exhausted");
  return previous + 1;
}
const int = 'type="number" step="1"';
const positive = int + ' min="1"';
export function taskLog(log, user, actions = false) {
  const admin = user.role === "admin" && actions;
  const items = [...log].reverse().map((t) => {
    const size = t.metadata.bytes,
      at = t.next_byte ?? 0;
    const bulk = ["ota", "map"].includes(t.kind);
    const terminal = ["applied", "rollback", "rejected", "expired"].includes(
      t.state,
    );
    const stale = !terminal && now() >= t.expires_utc;
    const review = admin && t.state === "draft" && !stale;
    const stage = admin && t.kind === "ota" && t.state === "staged" && !stale;
    return `<details data-task="${t.id}"><summary>#${t.id} · ${esc(t.metadata.command || t.kind)} · ${esc(t.vessel_id)} ${badge(stale ? "Expired" : t.state, stale || ["rollback", "rejected"].includes(t.state) ? "fault" : terminal ? "" : "caution")} ${bulk && size ? `${fmt(at)} / ${fmt(size)} B` : ""}<br><small>${esc(commandDetail(t.detail, t.metadata.command) || "Waiting for station review or receipt")}</small></summary>
    ${bulk && size ? `<progress value="${at}" max="${size}" aria-label="Confirmed package bytes"></progress>` : ""}
    ${dl({ "Issued UTC": utc(t.issued_utc), "Expires UTC": utc(t.expires_utc), Transport: bulk ? "Cat-M or dock required" : "LoRa, Cat-M or dock", "SHA-256": t.sha256 || "No binary" })}
    <pre>${json(t.metadata)}</pre>
    ${review ? `<button data-approve="${t.id}">Approve ${esc(t.kind)}</button>` : ""}
    ${stage ? `<button data-stage="${t.id}">Request activation</button>` : ""}
    </details>`;
  });
  return `<section class="panel"><div class="box-title"><h2>Delivery and receipts</h2><small>Last checked ${utc(now())} UTC</small></div>
  <p class="muted">Queued tasks await the device. A staged image requires a separate activation grant. Use Refresh to retrieve new receipts.</p>${items.join("") || '<div class="empty">No deliveries recorded for this vessel.</div>'}</section>`;
}
// Match a prepared binary against its separate manifest before uploading.
// The server repeats all checks and requires its own independently installed pin.
export async function draftPackage(
  vessel_id,
  config_id,
  kind,
  image,
  manifest,
) {
  if (!image.length || image.length > 16 * 1024 * 1024)
    throw Error("Choose a nonempty package no larger than 16 MiB.");
  const sha = await sha256(image);
  if (sha !== manifest.sha256 || image.length !== manifest.bytes)
    throw Error("Digest or byte count differs from the reviewed manifest.");
  if (manifest.config_id && manifest.config_id !== config_id)
    throw Error("Configuration mismatch.");
  if (kind === "map") {
    const header = new DataView(
      image.buffer,
      image.byteOffset,
      image.byteLength,
    );
    if (
      image.length < 64 ||
      header.getUint32(0) !== 0x42443032 ||
      header.getUint32(8, true) !== manifest.reach_id ||
      header.getUint32(12, true) !== manifest.datum ||
      Number(header.getBigUint64(16, true)) !== manifest.valid_from ||
      Number(header.getBigUint64(24, true)) !== manifest.valid_to ||
      header.getUint32(56, true) !== image.length ||
      header.getUint32(60, true) !== manifest.revision
    )
      throw Error("BD02 header differs from the manifest.");
  }
  const { sha256: _, ...metadata } = manifest;
  const uploaded = await post("/artifacts?kind=" + kind, image);
  if (uploaded.sha256 !== sha || uploaded.bytes !== image.length)
    throw Error("Server digest differs. No draft was submitted.");
  return await post("/tasks", {
    kind,
    vessel_id,
    expires_utc: now() + 3600,
    sha256: sha,
    metadata: { ...metadata, config_id },
  });
}
export function transfers(root, user, vessel_id, status, log, refresh) {
  const config = status?.config_id;
  root.innerHTML = `<div class="columns"><section class="card"><div class="eyebrow">Cat-M or dock</div><h2>Review a prepared package</h2>
    <p class="muted">Supply a binary and its independently prepared JSON manifest. An administrator must approve each release. LoRa defers bulk transfers until a high-bandwidth path returns.</p>
    <form id="package">
    <label>Package type<select name="kind"><option value="map">BD02 chart</option><option value="ota">Firmware image</option></select></label>
    ${input("Configuration", "config_id", config)}
    <label>Package file<input type="file" name="image" required></label>
    <label>Reviewed JSON manifest<input type="file" name="manifest" required accept=".json,application/json"></label>
    <button>Check package</button></form>
    <div id="candidate"></div>
    <details><summary>Prepare a chart change</summary><p>Compile a closure with <code>uv run python -m projects.shore.gateway.prepare</code> using the reviewed BD02 source and a new revision. Check the polygon and validity period in its provenance record. An independent reviewer must install the digest pin on this station before signing. The simulation uses its own time and datum.</p></details></section>
    <section class="card"><div class="eyebrow">LoRa · Up to 1 KiB signed</div><h2>Level observation</h2><p class="muted">Use only a reviewed gauge conversion tied to the installed chart. Signed observations cannot authorize a different datum.</p>
    <form id="level">${input("Configuration", "config_id", config)}
    ${input("Installed chart SHA-256", "base_sha256", status?.payload?.chart_sha256, 'pattern="[0-9a-f]{64}"')}
    <div class="split">${input("Reach ID", "reach_id", status?.payload?.reach_id, positive)}${input("Datum ID", "datum", status?.payload?.chart_datum, positive)}
    <label>Gauge agency<select name="agency">${options(["USGS", "USACE"])}</select></label>${input("Station", "station")}
    ${input("Observation UTC", "utc", "", "type=datetime-local step=1")}${input("Level · mm", "level_mm", "", int)}
    ${input("Conversion · mm", "conversion_mm", "", int)}${input("Uncertainty · mm", "uncertainty_mm", "", int + ' min="0"')}</div>
    <button>Review observation</button></form></section></div>
    ${taskLog(
      log.filter((t) => t.kind !== "command"),
      user,
      true,
    )}`;
  const candidate = $("#candidate"),
    form = $("#package");
  form.onchange = () => candidate.replaceChildren();
  form.onsubmit = perform(async (f) => {
    const { kind, image, config_id, manifest } = Object.fromEntries(
      new FormData(f),
    );
    if (image.size > 16 * 1024 * 1024 || manifest.size > 65536)
      throw Error("Package or manifest too large.");
    const bytes = new Uint8Array(await image.arrayBuffer()),
      m = JSON.parse(await manifest.text());
    if (m.sha256 !== (await sha256(bytes)) || m.bytes !== bytes.length)
      throw Error("Review failed. Check the selected binary and manifest.");
    candidate.innerHTML = `<hr><h3>Matched package</h3><pre>${json(m)}</pre><button>Submit draft</button>`;
    $("button", candidate).onclick = perform(async () => {
      await draftPackage(vessel_id, config_id, kind, bytes, m);
      notice("Draft submitted for independent approval.");
      await refresh();
    });
  });
  $("#level").onsubmit = perform(async (f) => {
    const { utc, ...metadata } = Object.fromEntries(new FormData(f));
    metadata.utc_s = Date.parse(utc + "Z") / 1000;
    for (const k of [
      "reach_id",
      "datum",
      "level_mm",
      "conversion_mm",
      "uncertainty_mm",
    ])
      metadata[k] = Number(metadata[k]);
    if (metadata.utc_s > now())
      throw Error("Observation time must be in the past.");
    if (
      !(await confirmStep(
        "Submit level for review",
        JSON.stringify(metadata),
        "Submit draft",
      ))
    )
      return;
    await post("/tasks", {
      kind: "level",
      vessel_id,
      metadata,
      sha256: "",
      expires_utc: now() + 120,
    });
    notice("Observation awaiting review.");
    await refresh();
  });
  $$("[data-approve]").forEach(
    (b) =>
      (b.onclick = perform(async () => {
        const t = log.find((t) => String(t.id) === b.dataset.approve);
        if (
          !(await confirmStep(
            "Approve release",
            `${t.kind} · ${vessel_id} · #${t.id}\n${t.sha256 || ""}\n${JSON.stringify(t.metadata)}`,
            "Sign and release",
          ))
        )
          return;
        await post("/tasks/" + t.id + "/approve");
        notice("Release signed. Await the device receipt.");
        await refresh();
      })),
  );
  $$("[data-stage]").forEach(
    (b) =>
      (b.onclick = perform(async () => {
        const t = log.find((t) => String(t.id) === b.dataset.stage);
        if (
          !status?.payload.boot_epoch ||
          status.config_id !== t.metadata.config_id ||
          now() - status.utc_s > 120 ||
          now() < status.utc_s
        )
          throw Error(
            "Obtain fresh status for this configuration and boot epoch.",
          );
        const { config_id, serial, campaign } = t.metadata;
        const metadata = {
          config_id,
          authority_epoch: status.payload.boot_epoch,
          seq: next(log, "activate"),
          serial,
          campaign,
          target_id: t.id,
        };
        if (
          !(await confirmStep(
            "Prepare activation",
            `${serial} · campaign ${campaign}\n${t.sha256}\nA new grant and local safety checks are still required.`,
          ))
        )
          return;
        await post("/tasks", {
          kind: "activate",
          vessel_id,
          metadata,
          sha256: t.sha256,
          expires_utc: now() + 25,
        });
        notice(
          "Activation draft expires in 25 seconds. Review its separate grant.",
        );
        await refresh();
      })),
  );
}
