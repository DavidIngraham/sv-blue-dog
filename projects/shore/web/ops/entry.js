// Choose a capability boundary before loading any station code. A query
// string cannot change an anonymous hosted request into an operator request.
const recording = document.querySelector('meta[name="recording"]')?.content;
const embedded =
  document.querySelector('meta[name="blue-station"]')?.content === "static";
const query = new URLSearchParams(location.search);
const exercise =
  query.get("mode") === "sim" ||
  /^(?:[3-9]|1[012])$/.test(query.get("boats")) ||
  query.get("profile") === "platform" ||
  ["solar", "h1"].includes(query.get("experiment"));
const watch = embedded
  ? !!recording && (query.get("view") === "watch" || !exercise)
  : ["/", "/index.html"].includes(location.pathname);
if (watch) {
  document.querySelector("#service").remove();
  document.querySelector("#service-style").media = "not all";
  for (const style of document.querySelectorAll("link[data-console]"))
    style.media = "all";
  const root = document.querySelector("#station");
  root.hidden = false;
  root.dataset.view = "public";
  root.dataset.source = recording ? "recording" : "hosted";
  document.title = "River Watch · Blue Dog";
  try {
    const { mountWatch } = await import("./watch.js");
    await mountWatch({ root, recording });
  } catch {
    root.textContent = "Chart unavailable";
  }
} else {
  await import("./ops.js");
}
