// No station API or journal. Replay the allowlisted public projection from
// this publication, including original scenario timestamps and units.
import { $, esc, utc, sha256 } from "./display.js";
import { science } from "./science.js";
import { traffic } from "./map.js";

async function openRecording() {
  const response = await fetch("./recording.json");
  if (!response.ok) throw Error("Missing public recording");
  const bytes = await response.arrayBuffer();
  if (await sha256(bytes) !== $('meta[name="recording"]').content)
    throw Error("Recording version mismatch. Reload this edition.");
  const data = JSON.parse(new TextDecoder().decode(bytes));
  if (!data.demo || !Array.isArray(data.tracks) || !Array.isArray(data.science))
    throw Error("Invalid simulation recording");
  const vessels = new Set(data.tracks.map((p) => p.vessel_id));
  const first = data.tracks[0]?.utc_s;
  $("#main").innerHTML = `
    <div class="lead">
      <div class="eyebrow">Hood River to Lyle</div>
      <div class="row"><h1>River Watch</h1>
        <span class="badge caution">Simulation replay</span>
        <span class="grow"></span>
        <a class="trial-link" href="../fleet/?boats=3">Sail a fleet <span aria-hidden="true">↗</span></a>
      </div>
      <p class="summary">${vessels.size} vessels · ${data.tracks.length} reported positions · ${data.science.length} wind estimates
        <span>Scenario UTC · ${utc(first)} – ${utc(data.now).slice(11)}</span>
      </p>
    </div>
    <div id="traffic"></div>
    <h2 id="data">Wind along the river</h2>
    <p class="muted">W1G wind estimates from three simulated boats under the ${esc($('meta[name="weather"]').content)} preset.
      The uncertainty is illustrative. No field data or algal bloom sampling credit.</p>
    <div id="science"></div>`;
  traffic($("#traffic"), { load: () => data.tracks, clock: () => data.now, recorded:true });
  science($("#science"), data.science, "No simulated observations");
}
openRecording().catch((error) => {
  $("#main").innerHTML = `<h1>Recording unavailable</h1><p class="error">${esc(error.message)}</p><a href="">Retry</a>`;
});
