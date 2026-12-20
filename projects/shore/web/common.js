export * from "./display.js";
import { $, esc } from "./display.js";
// Same-origin station requests. CSRF state lives only in this page instance.
let offset = 0;
export const now = () => Math.floor(Date.now() / 1000) + offset;
export function notice(text, severity = "info") {
  $("#alerts").innerHTML = text
    ? `<div class="row ${severity}"><span>${esc(text)}</span><button type="button" class="ghost">Dismiss</button></div>`
    : "";
  const close = $("#alerts button");
  if (close) close.onclick = () => notice("");
}
export function perform(task) {
  return async (event) => {
    event?.preventDefault();
    const form = event?.currentTarget;
    const trigger = event?.submitter || form;
    if (trigger?.disabled) return;
    if (trigger) trigger.disabled = true;
    try {
      await task(form, event);
    } catch (e) {
      notice(e.message, "error");
    } finally {
      if (trigger) trigger.disabled = false;
    }
  };
}
let session;
export async function api(endpoint, { method = "GET", body, signal } = {}) {
  if (document.querySelector('meta[name="blue-station"]')?.content === "static")
    throw Error("No hosted API in a browser-only station");
  const headers = { Accept: "application/json" };
  const binary = body instanceof Uint8Array;
  if (method !== "GET") {
    if (session) headers["X-CSRF-Token"] = session.csrf;
    if (body !== undefined)
      headers["Content-Type"] = binary
        ? "application/octet-stream"
        : "application/json";
  }
  const response = await fetch("/api/v1" + endpoint, {
    method,
    credentials: "same-origin",
    body: binary ? body : JSON.stringify(body),
    headers,
    cache: "no-store",
    signal,
  });
  const result =
    response.status === 204
      ? {}
      : await response
          .json()
          .catch(() => ({ error: "Station returned an unreadable response." }));
  if (!response.ok || result.error) {
    if (session && response.status === 401) {
      session = undefined;
      location.reload();
    }
    const error = Error(result.error || "Station unavailable");
    error.status = response.status;
    throw error;
  }
  return result;
}
export const post = (path, body = {}) => api(path, { method: "POST", body });
export const put = (path, body) => api(path, { method: "PUT", body });
export async function collect(path, key, filters = {}) {
  const out = [];
  let after = 0;
  while (true) {
    const response = await api(
      path + "?" + new URLSearchParams({ ...filters, limit: 500, after }),
    );
    const page = response[key];
    if (response.demo === true) {
      out.demo = true;
      if (Number.isFinite(response.station_utc))
        offset = response.station_utc - Math.floor(Date.now() / 1000);
    }
    out.push(...page);
    if (!page.length || !response.next || response.next <= after) return out;
    after = response.next;
  }
}
export function confirmStep(title, body, action = "Confirm") {
  return new Promise((resolve) => {
    const d = document.createElement("dialog");
    d.setAttribute("aria-label", title);
    d.innerHTML = `<h2>${esc(title)}</h2><p class="wrap">${esc(body)}</p><form method="dialog" class="row"><button class="ghost" value="cancel" autofocus>Cancel</button><button value="yes">${esc(action)}</button></form>`;
    d.onclose = () => {
      resolve(d.returnValue === "yes");
      d.remove();
    };
    document.body.append(d);
    d.showModal();
  });
}
export async function signIn(demo = false) {
  try {
    session = await api("/session");
  } catch (e) {
    if (e.status !== 401) throw e;
  }
  if (!session) {
    $("#main").innerHTML =
      `<section class="panel signin"><img width="89" height="80" src="/brand/blue-dog.svg" alt="SV Blue Dog"/><div class="eyebrow">${demo ? "Local test station" : "Protected station"}</div><h1>Sign in</h1><p class="muted">Use your ${demo ? "disposable simulation" : "operator or administrator"} account.</p><form id="sign-in"><label>Username<input name="username" autocomplete="username" required></label><label>Password<input type="password" name="password" autocomplete="current-password" required></label><button>Sign in</button></form></section>`;
    $("#sign-in").onsubmit = perform(async (form) => {
      const payload = Object.fromEntries(new FormData(form));
      form.password.value = "";
      await post("/session", payload);
      location.reload();
    });
    return null;
  }
  if (demo && !session.demo)
    throw Error("Simulation is disabled on this station.");
  const u = session;
  if (u.demo && Number.isSafeInteger(u.station_utc))
    offset = u.station_utc - Math.floor(Date.now() / 1000);
  $("#session").innerHTML =
    `<span>${esc(u.username)} · ${esc(u.role)}</span>${demo ? '<a href="/ops/">Operations</a>' : u.demo ? '<a class="split-launch" href="/sim/">Open split simulator</a>' : ""}<button id="logout">Sign out</button>`;
  $("#logout").onclick = perform(async () => {
    await api("/session", { method: "DELETE" });
    location.reload();
  });
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) location.reload();
  });
  window.addEventListener("pagehide", () => {
    document.body.replaceChildren();
  });
  const expiration = setInterval(() => {
    if (u.expires_utc <= now()) {
      clearInterval(expiration);
      location.reload();
    }
  }, 1000);
  return u;
}
export function stop(e) {
  $("#main").innerHTML =
    `<div class="error"><h2>Station unavailable</h2><p>${esc(e.message)}</p><a href="">Retry</a></div>`;
}
