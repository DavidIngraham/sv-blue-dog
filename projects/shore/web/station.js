// The hosted client uses the authenticated origin. A static build sets its
// deployment marker before loading any module and has no HTTP fallback.
import { now as nativeNow } from "./common.js";
const embedded =
  document.querySelector('meta[name="blue-station"]')?.content === "static";
const edition = document.querySelector('meta[name="blue-edition"]')?.content;
// A URL choice starts a different isolated deployment. No live configuration
// or operator action can change the kit of an existing vessel.
export const platform = !!(embedded && edition &&
  new URL(location.href).searchParams.get("profile")==="platform");
const initial = embedded && edition ? 3 : 6;
const count = Number(new URL(location.href).searchParams.get("boats") || initial);
const size = Number.isInteger(count) && count >= 3 && count <= 12 ? count : initial;
export function members() {
  return Array.from({ length: size }, (_, index) => {
    const n = String(index + 1).padStart(2, "0");
    return { id: "sc" + n, label: "SC-" + n };
  });
}
let native,
  worker,
  init,
  epoch,
  anchor,
  serial = 0;
const pending = new Map();
export function stationNow() {
  if (!embedded) return nativeNow();
  return epoch + Math.floor((performance.now() - anchor) / 1000);
}

function request(payload) {
  return new Promise((resolve, reject) => {
    const id = ++serial;
    pending.set(id, { resolve, reject });
    worker.postMessage({ id, request: payload });
  });
}

export async function fleet(q) {
  if (!embedded) {
    if (!native) throw Error("Station not connected");
    return native("/fleet", { method: "POST", body: q });
  }
  if (!init) throw Error("Browser station not started");
  await init;
  if (q.op === "export" || q.op === "init")
    throw Error("Private station operation");
  return request(q);
}

// sessionStorage is cloned when a new tab opens from its parent. Hold an
// exclusive lock until navigation so two tabs never attach to the same boat.
async function sessionIdentity() {
  const key =
    "blue.demo.v1." + new URL(".", import.meta.url).pathname + "." + (edition || "local") +
    (platform ? ".blank." : ".") + size;
  let token = sessionStorage.getItem(key);
  const address = new URL(location.href);
  if (address.searchParams.get("fresh") === "1") {
    token = null;
    address.searchParams.delete("fresh");
    history.replaceState(history.state, "", address);
  }
  if (!navigator.locks || !token) token = crypto.randomUUID();
  if (navigator.locks) {
    let unlock;
    const wait = new Promise((resolve) => {
      unlock = resolve;
    });
    while (
      !(await new Promise((resolve, reject) =>
        navigator.locks
          .request("blue." + token, { ifAvailable: true }, (lock) => {
            resolve(!!lock);
            if (lock) return wait;
          })
          .catch(reject),
      ))
    )
      token = crypto.randomUUID();
    addEventListener("pagehide", unlock, { once: true });
  }
  sessionStorage.setItem(key, token);
  return token;
}
function disconnected() {
  const error = Error(
    "Browser station stopped. Reload to resume the last checkpoint.",
  );
  for (const call of pending.values()) call.reject(error);
  pending.clear();
  worker?.terminate();
  worker = null;
}
async function local() {
  if (platform && document.querySelector('meta[name="blue-platform"]')?.content!=="available")
    throw Error("No sealed-blank package in this edition");
  const session = await sessionIdentity();
  worker = new Worker(new URL("./station-worker.js", import.meta.url), {
    type: "module",
    name: "Station",
  });
  worker.onmessage = ({ data }) => {
    const call = pending.get(data.id);
    if (!call) return;
    pending.delete(data.id);
    if (data.error) call.reject(Error(data.error));
    else call.resolve(data.value);
  };
  worker.onerror = disconnected;
  addEventListener("pagehide", disconnected, { once: true });
  addEventListener("pageshow", (e) => {
    if (e.persisted) location.reload();
  });
  const seed = await request({ op: "init", vessels: members(), session });
  epoch = seed.now;
  anchor = performance.now();
  return {
    role: "operator",
    username: "visitor",
    demo: true,
    static: true,
    platform,
    station_utc: epoch,
  };
}
export function bootStation(api) {
  if (!embedded) {
    native = api;
    return Promise.resolve(null);
  }
  return (init ??= local());
}
