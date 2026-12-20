import { $, collect, stop, now } from "./common.js";
import { science } from "./science.js";
import { traffic } from "./map.js";

let active;
async function show() {
  const events = await collect("/public/science", "events");
  active?.destroy();
  $("#main").innerHTML =
    `<div class="lead"><div class="eyebrow">Columbia River Gorge · Hood River to Lyle</div><div class="row"><h1>River watch</h1>${events.demo ? '<p class="badge caution">Local demonstration · Synthetic data only</p>' : ""}</div></div>
  <div id="traffic"></div>
  <h2>River observations</h2>
  <p class="muted">Review published measurements by location, collection time and unit. <a href="">Refresh observations</a></p>
  <div id="science"></div>`;
  active = traffic($("#traffic"), {
    load: () => collect("/public/tracks", "tracks"),
    clock: now,
  });
  science($("#science"), events, "No published observations yet");
}
show().catch(stop);
window.addEventListener("pageshow", (e) => {
  if (e.persisted) show().catch(stop);
});
