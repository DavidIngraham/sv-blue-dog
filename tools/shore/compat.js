// Old /fleet/{ops,sim}/ bookmarks only. Never forward free-form targets,
// tokens, body state or fragments to the canonical public document.
const incoming = new URLSearchParams(location.search);
const target = new URL("../", location.href);
if (incoming.get("view") === "watch") {
  target.searchParams.set("view", "watch");
} else {
  const size = incoming.get("boats");
  target.searchParams.set(
    "boats",
    /^(?:[3-9]|1[012])$/.test(size) ? size : "3",
  );
  if (incoming.get("fresh") === "1") target.searchParams.set("fresh", "1");
  if (incoming.get("profile") === "platform")
    target.searchParams.set("profile", "platform");
  else if (["h1", "solar"].includes(incoming.get("experiment")))
    target.searchParams.set("experiment", incoming.get("experiment"));
}
location.replace(target);
