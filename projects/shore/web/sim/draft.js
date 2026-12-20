// Authenticated local demonstration only. These are draft submissions.
// Approval, activation and onboard acceptance are independent station steps.
import { post, sha256, now } from "../common.js";
import { draftPackage } from "../ops/tasks.js";

const bytes = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));
const encode = (t) => new TextEncoder().encode(t);
export async function draft(kind, vessel_id, edge, data) {
  const config_id = "SC-01-PV2-960";
  if (kind === "base") {
    const {
      sha256,
      bytes: length,
      reference,
      reach,
      sourceSha256,
      revision,
      valid_from,
      valid_to,
      crc32,
    } = data.meta;
    return draftPackage(
      vessel_id,
      config_id,
      "map",
      bytes(data.batch.regional),
      {
        sha256,
        bytes: length,
        datum: reference,
        reach_id: reach,
        source_sha256: sourceSha256,
        revision,
        valid_from,
        valid_to,
        crc32,
      },
    );
  }
  if (kind === "closure" && data.review)
    return draftPackage(
      vessel_id,
      config_id,
      "map",
      bytes(data.review.blob),
      data.review.metadata,
    );
  if (kind === "level") {
    if (!edge?.map?.eligible)
      throw Error("Install a matching time-valid reviewed reach first.");
    const { sha256: base_sha256, reach_id, datum } = edge.map;
    return post("/tasks", {
      kind: "level",
      vessel_id,
      expires_utc: now() + 120,
      sha256: "",
      metadata: {
        config_id,
        base_sha256,
        reach_id,
        datum,
        station: "demo-station",
        agency: "USGS",
        utc_s: now(),
        level_mm: 150,
        conversion_mm: 0,
        uncertainty_mm: 50,
      },
    });
  }
  if (kind === "ota") {
    const running = edge.running,
      version = running.version + 1;
    const baseline = await sha256(encode("SC-01 simulation factory image v1"));
    const image = new Uint8Array(49152);
    image.set(
      encode(
        "Synthetic boot exercise v" + version + ". Inert test bytes only.",
      ),
    );
    return draftPackage(vessel_id, config_id, "ota", image, {
      sha256: await sha256(image),
      bytes: image.length,
      serial: vessel_id,
      hardware: "VC1-U575",
      baseline_sha256: running.sha256,
      version,
      model: "VC1",
      release: String(version),
      campaign: "demo-" + version,
      dependency_sha256: baseline,
      recovery_sha256: baseline,
      slot: 1 - running.slot,
    });
  }
  throw Error("No matching simulation package");
}
