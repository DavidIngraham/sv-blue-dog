// Real, separate demo + ordinary loopback station instances. Test credentials
// live in memory and are passed via stdin, never in the frontend or CLI flags.
import { chromium } from "../../../simulation/replay/node_modules/playwright-core/index.mjs";
import assert from "node:assert/strict";
import { helm } from "./helm.mjs";
import { verifyGuidance } from "./guidance.mjs";
import { execFileSync, spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { createInterface } from "node:readline";
import { mkdirSync } from "node:fs";
import { once } from "node:events";
import { join } from "node:path";
const [site, folder, binary, manifest, scope] = process.argv.slice(2);
if (
  scope &&
  ![
    "--link-only",
    "--pose-only",
    "--helm-only",
    "--radio-only",
    "--archive-only",
  ].includes(scope)
)
  throw Error("Unsupported test scope");
const win = process.platform === "win32";
mkdirSync(folder, { recursive: true });
const cartridge = join(folder, "cartridge.json");
const src = "projects/shore/web/";
if (process.env.BLUE_PREPARED_CARTRIDGE) {
  const { readFileSync } = await import("node:fs"),
    { createHash } = await import("node:crypto");
  assert.equal(
    createHash("sha256").update(readFileSync(cartridge)).digest("hex"),
    process.env.BLUE_PREPARED_CARTRIDGE,
    "prepared cartridge changed",
  );
} else {
  execFileSync(
    "uv",
    [
      "run",
      "--locked",
      "python",
      src + "cartridge.py",
      site,
      cartridge,
      "--overlay",
      manifest,
      ...(process.env.BLUE_RIVER_WASM
        ? ["--wasm", process.env.BLUE_RIVER_WASM]
        : []),
    ],
    { stdio: "inherit", timeout: 90000 },
  );
  execFileSync(
    "uv",
    [
      "run",
      "--locked",
      "python",
      src + "geography.py",
      join(folder, "geography"),
    ],
    { stdio: "inherit", timeout: 45000 },
  );
}
if (!scope || scope === "--helm-only") await verifyGuidance(cartridge);
const password = randomBytes(24).toString("hex"),
  guest = randomBytes(24).toString("hex");
const browser = await chromium.launch({
  channel: process.env.BLUE_BROWSER || "chrome",
  args: ["--enable-unsafe-swiftshader"],
});
const shot = async (page, name) =>
  page.screenshot({ path: join(folder, name + ".png"), fullPage: true });
const btn = (p, name) => p.getByRole("button", { name, exact: true });
const click = (p, name) => btn(p, name).click();
const by = (p, name) => p.getByLabel(name, { exact: true });
async function station(real = false) {
  const script = src + "tests/serve.py";
  const child = win
    ? spawn("wsl.exe", ["-d", "Ubuntu-24.04", "--", "python3", script], {
        stdio: ["pipe", "pipe", "inherit"],
      })
    : spawn("python3", [script], { stdio: ["pipe", "pipe", "inherit"] });
  const rl = createInterface({ input: child.stdout });
  child.stdin.write(
    JSON.stringify({
      password,
      binary,
      cartridge: cartridge.replaceAll("\\", "/"),
      manifest: manifest.replaceAll("\\", "/"),
      private: real,
    }) + "\n",
  );
  const port = await Promise.race([
    once(rl, "line").then(([x]) => Number(x)),
    once(child, "exit").then(() => {
      throw Error("Station exited during startup");
    }),
  ]);
  assert.ok(port > 0);
  const host = "http://127.0.0.1:" + port;
  return {
    host,
    async stop() {
      const closed = once(child, "exit");
      child.stdin.end("\n");
      await closed;
      rl.close();
    },
  };
}
const errors = [];
async function open(context, url) {
  const p = await context.newPage();
  p.setDefaultTimeout(20000);
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("request", (r) => {
    if (
      /^https?:/.test(r.url()) &&
      new URL(r.url()).origin !== new URL(url).origin
    )
      errors.push("External request");
  });
  for (let attempt = 0; ; attempt++) {
    try {
      await p.goto(url);
      break;
    } catch (e) {
      if (attempt >= 20 || !e.message.includes("ERR_CONNECTION_REFUSED"))
        throw e;
      await new Promise((r) => setTimeout(r, 250));
    }
  }
  return p;
}
async function login(p, name, pw) {
  await by(p, "Username").fill(name);
  await by(p, "Password").fill(pw);
  await click(p, "Sign in");
  await p.locator("#top").waitFor();
}
async function run({ host }) {
  const guestContext = await browser.newContext({
    viewport: { width: 390, height: 844 },
  });
  const anonymous = await open(guestContext, host + "/");
  await anonymous.getByText("No public reports").waitFor();
  assert.equal(
    await anonymous
      .locator("input[type=password],form,a[href*='ops'],button[data-approve]")
      .count(),
    0,
  );
  assert.ok(
    [401, 403].includes(
      (await guestContext.request.get(host + "/api/v1/tasks")).status(),
    ),
  );
  await anonymous.locator("#terrain").click();
  await anonymous.locator("#terrain-layer[data-ready=true]").waitFor();
  await anonymous.locator("#terrain").click();
  await shot(anonymous, "empty");
  const ctx = await browser.newContext({
    viewport: { width: 1400, height: 920 },
    acceptDownloads: true,
  });
  const ops = await open(ctx, host + "/ops/?boats=3");
  const onboard = await open(ctx, host + "/sim/?boats=3");
  try {
    await login(ops, "reviewer", password);
    await ops
      .locator("#manifest .member")
      .first()
      .filter({ hasText: "Awaiting" })
      .waitFor();
    await ops.locator("#access").click();
    await ops.locator('[data-manage="Overview"]').click();
    await onboard.reload();
    await onboard.locator("#run-trial").waitFor({ timeout: 60000 });
    await onboard.locator("#lab summary").click();
    await shot(onboard, "trial");
    await click(ops, "Refresh");
    await ops.getByText("Last reported location").waitFor();
    await shot(ops, "overview");
    console.log(
      "Isolated station, empty public, login, real WASM and current status passed",
    );
    async function cycle(action) {
      await onboard.waitForFunction(
        () => !document.querySelector("#sim-body").inert,
      );
      const before = Number(
        await onboard.locator("#preview").getAttribute("data-cycle"),
      );
      await action();
      await onboard.waitForFunction(
        (old) =>
          !document.querySelector("#sim-body").inert &&
          Number(document.querySelector("#preview").dataset.cycle) > old,
        before,
      );
    }
    const step = () =>
      cycle(() => onboard.locator('[data-run="step"]').click());
    const link = (value) =>
      cycle(() => onboard.locator("#link").selectOption(value));
    async function until(test, description, seconds = 30) {
      const end = Date.now() + seconds * 1000;
      while (Date.now() < end) {
        if (await test()) return;
        await onboard.waitForTimeout(200);
      }
      throw Error("Timeout · " + description);
    }
    const dialog = (page, action) =>
      page
        .getByRole("dialog")
        .getByRole("button", { name: action, exact: true })
        .click();
    const records = async (path) => {
      const result = await ctx.request.get(host + "/api/v1" + path);
      assert.ok(result.ok(), String(result.status()));
      return result.json();
    };
    await cycle(() => click(onboard, "Pause"));
    await cycle(() => click(onboard, "+5 s"));
    await cycle(() => click(onboard, "Run"));
    assert.equal(await onboard.locator("[data-toggle=bench]").count(), 0);
    // Isolate the outage from a Cat-M upload already in progress. A full
    // Cat-M status over the LoRa size limit must wait for a bulk link.
    const queueDepth = async () => Number(
      await onboard.locator("#preview").getAttribute("data-queued"),
    );
    await until(async () => (await queueDepth()) === 0, "initial Cat-M drain");
    await link("Offline");
    const quantity = "optical_backscatter_" + randomBytes(3).toString("hex"),
      unit = "mm^-1·sr^-1";
    await onboard.locator("#lab [name=quantity]").fill(quantity);
    await onboard.locator("#lab [name=unit]").fill(unit);
    await onboard.locator("#lab [name=value]").fill("17.524");
    await onboard.locator("#lab [name=uncertainty]").fill("0.8");
    await cycle(() => click(onboard, "Record sample"));
    assert.equal((await records("/events?kind=science")).events.length, 0);
    assert.ok(
      +(await onboard.locator("#preview").getAttribute("data-queued")) >= 2,
    );
    await shot(onboard, "offline");
    await link("LoRa");
    await ops.bringToFront();
    await click(ops, "Commands");
    await ops.locator("#inspect [data-act=controls]").click();
    await ops.locator("[data-order=hold]").click();
    await ops.locator("[data-act=review]").click();
    await ops.locator("[data-act=dispatch]").click();
    await onboard.bringToFront();
    let highWater = 0;
    await until(
      async () => {
        const n = await queueDepth();
        highWater = Math.max(highWater, n);
        assert(n <= 10, "unbounded LoRa queue");
        const order = (await records("/tasks")).tasks.find(
          (t) => t.kind === "command",
        );
        assert(
          !order || !["expired", "rejected"].includes(order.state),
          JSON.stringify(order),
        );
        return (
          order?.state === "applied" &&
          (await records("/events?kind=science")).events.length === 1
        );
      },
      "LoRa hold + science progress while reports continue",
      45,
    );
    console.log("LoRa command + science, backlog peak", highWater);
    await ops.locator("#access").click();
    await ops.locator("[data-manage=Overview]").click();
    const draining = [];
    try {
      await until(async () => {
        const n = await queueDepth();
        if (draining.at(-1)?.depth !== n)
          draining.push({ cycle: await onboard.locator("#preview").getAttribute("data-cycle"), depth:n });
        assert(n <= 10, "unbounded LoRa queue");
        return n === 0;
      }, "LoRa backlog drain", 45);
    } finally {
      console.log("LoRa drain", JSON.stringify(draining));
    }
    const science = (await records("/events?kind=science")).events;
    assert.equal(science.length, 1);
    assert.equal(await onboard.locator("#link").inputValue(), "LoRa");
    assert.equal(science[0].payload.measurements[0].unit, unit);
    assert.equal((await records("/public/science")).events.length, 0);
    if (scope === "--radio-only") {
      let samples;
      await until(
        async () => {
          const events = (await records("/events?vessel_id=sc01&kind=status"))
            .events;
          samples = events
            .filter((event) => event.payload.path === "LoRa")
            .map((event) => event.utc_s);
          return Math.max(...samples) > Math.min(...samples);
        },
        "continuing LoRa status after science and acknowledgement",
        25,
      );
      await shot(onboard, "lora-queue-drained");
      console.log(
        "LoRa history reports, science, acknowledgement and queue drain",
        samples.length,
      );
      assert.deepEqual(errors, []);
      return;
    }
    await click(ops, "Science");
    await ops
      .locator("#quantity")
      .selectOption({ label: quantity + " · " + unit });
    await click(ops, "Review");
    for (const label of ["Grant credit", "Withdraw", "Restore"]) {
      await ops.locator("#view summary").first().click();
      const reply = ops.waitForResponse((r) => r.request().method() === "PUT");
      await click(ops, label);
      await dialog(ops, "Confirm");
      assert.ok((await reply).ok());
      await ops.locator("#view details:not([open])").first().waitFor();
    }
    await anonymous.reload();
    await anonymous.locator('#drawbar [data-hide="inspect"]').click();
    await anonymous.locator("#watch-series")
      .selectOption({ label: quantity.replaceAll("_"," ") + " · " + unit });
    const approved = (await records("/public/science")).events;
    assert.equal(approved.length, 1);
    for (const field of [
      "source_id",
      "calibration_id",
      "config_id",
      "commission_id",
      "epoch",
      "link",
      "sensor_id",
      "quality",
    ]) {
      assert(!(field in approved[0]) && !(field in approved[0].payload));
    }
    assert.equal(
      await anonymous
        .locator("input[type=password],a[href*='ops'],form")
        .count(),
      0,
    );
    const file = anonymous.waitForEvent("download");
    await anonymous.locator("#watch-csv").click();
    const stream = await (await file).createReadStream();
    let download = "";
    for await (const chunk of stream) download += chunk.toString("utf8");
    assert(
      download.includes(quantity) &&
        download.includes(unit) &&
        download.includes("17.524"),
    );
    assert(!download.includes("virtual-bench"));
    await shot(anonymous, "published-phone");
    await anonymous.setViewportSize({ width: 1440, height: 900 });
    await shot(anonymous, "published");
    console.log(
      "Offline event, gateway catch-up, unit discovery, review, public projection and CSV passed",
    );
    const tasks = async () => (await records("/tasks")).tasks;
    const last = async () => (await tasks()).at(-1);
    async function approve(t) {
      await click(ops, "Transfers");
      const details = ops.locator("[data-task='" + t.id + "']");
      await details.locator("summary").click();
      await details.getByRole("button", { name: "Approve " + t.kind }).click();
      const response = ops.waitForResponse((r) => r.url().endsWith("/approve"));
      await dialog(ops, "Sign and release");
      assert.equal((await response).status(), 200);
      await details
        .locator("summary")
        .getByText("queued", { exact: true })
        .waitFor({ timeout: 1200 })
        .catch(async () => {
          assert(
            [
              "queued",
              "received",
              "applied",
              "staged",
              "rejected",
              "deferred",
            ].includes((await last()).state),
          );
        });
    }
    async function draft(label, kind) {
      await cycle(async () => {
        await click(onboard, label);
        const receipt = onboard.waitForResponse(
          (response) =>
            response.url().endsWith("/tasks") &&
            response.request().method() === "POST",
        );
        await dialog(onboard, "Create draft");
        const result = await receipt;
        assert(result.ok(), await result.text());
      });
      const t = await last();
      assert.equal(t.kind, kind);
      assert.equal(t.state, "draft");
      await approve(t);
    }
    await onboard.locator("#test-updates summary").click();
    await draft("Chart", "map");
    await step();
    assert.equal((await last()).next_byte, 0);
    await link("LTE");
    await until(
      async () => (await last()).next_byte > 0,
      "partial LTE transfer",
    );
    await link("LoRa");
    const offset = (await last()).next_byte;
    assert(offset > 0);
    await step();
    assert.equal((await last()).next_byte, offset);
    await shot(onboard, "deferred");
    await link("Dock");
    await until(
      async () => (await last()).state === "applied",
      "map installation after dock resume",
      55,
    );
    await link("LoRa");
    await draft("Level", "level");
    await until(
      async () => (await last()).state === "applied",
      "signed level over LoRa",
      35,
    );
    await draft("Closure", "map");
    await link("Dock");
    await until(
      async () => (await last()).state === "applied",
      "map installation after dock resume",
      55,
    );
    await shot(onboard, "updated-chart");
    console.log(
      "Map review, partial transfer, LoRa deferral, dock resumption, signed level and newer closure passed",
    );
    // A long held vessel may have reached the recovery terminal while
    // receiving two map packages. Start a fresh simulated controller before
    // requesting an activation pinned to its actual new boot epoch.
    await cycle(() => onboard.locator("#restart").click());
    await step();
    await draft("Firmware", "ota");
    await until(
      async () => (await last()).state === "staged",
      "inactive firmware staged",
      25,
    );
    async function activate() {
      await click(ops, "Transfers");
      const t = (await tasks()).find((t) => t.kind === "ota");
      const detail = ops.locator("[data-task='" + t.id + "']");
      await detail.locator("summary").click();
      await click(ops, "Request activation");
      const resp = ops.waitForResponse(
        (r) => r.url().endsWith("/tasks") && r.request().method() === "POST",
      );
      await dialog(ops, "Confirm");
      assert((await resp).ok());
      await approve(await last());
      await step();
    }
    await activate();
    assert.equal((await last()).state, "rejected");
    // The new boot starts without a signed Hold. A simulator switch cannot
    // authorize an update. Obtain a current stop receipt and retry at Dock.
    await click(ops, "Commands");
    await ops.locator("#inspect [data-act=controls]:enabled").click();
    await ops.locator("[data-order=hold]").click();
    await ops.locator("[data-act=review]").click();
    await ops.locator("[data-act=dispatch]").click();
    await until(async () => {
      const t = await last();
      return t.kind === "command" && t.metadata.args.mode === "hold" && t.state === "applied";
    }, "signed hold in current boot");
    await step();
    await ops.locator("#access").click();
    await ops.locator("[data-manage=Transfers]").click();
    await ops.locator("#package").waitFor();
    await activate();
    assert.equal((await last()).state, "received");
    await cycle(() => click(onboard, "Fail boot"));
    assert.equal((await last()).state, "rollback");
    assert.match(
      await onboard.locator("#truth-boot").innerText(),
      /v1 · slot 0/,
    );
    await shot(onboard, "rollback");
    console.log(
      "Firmware staging, activation veto, separate activation grant and trial rollback passed",
    );
    await cycle(() => onboard.locator('[data-run="helm_fault"]').click());
    await cycle(() => click(onboard, "Restart controller"));
    await step();
    await onboard.locator("#sim-link").filter({ hasText: /Helm/ }).waitFor();
    await click(ops, "Access");
    const account = ops.locator("#new-user");
    await account.waitFor();
    assert.equal(await ops.locator("#issue").count(), 0);
    await account.locator("[name=username]").fill("watch");
    await account.locator("[name=password]").fill(guest);
    await account.locator("[name=allowed]").first().check();
    await click(ops, "Create account");
    await dialog(ops, "Confirm");
    await ops.getByText("Account created").waitFor();
    const watch = await open(guestContext, host + "/ops/");
    await login(watch, "watch", guest);
    // The mobile drawer is collapsed and the authenticated snapshot
    // arrives after the header. Verify the actual assigned boat as well.
    await watch.locator("#manifest .member[data-vessel=sc01]").waitFor({ state: "attached" });
    assert.equal(await watch.locator("#manifest .member").count(), 1);
    await watch.locator("#access").click();
    assert.equal(await watch.locator("[data-manage=Review]").count(), 0);
    const session = await (
      await guestContext.request.get(host + "/api/v1/session")
    ).json();
    const refused = await guestContext.request.put(
      host + "/api/v1/events/" + science[0].id + "/publication",
      { headers: { "X-CSRF-Token": session.csrf }, data: { published: false } },
    );
    assert.equal(refused.status(), 403);
    await shot(watch, "operator-phone");
    await watch.locator("[data-manage=logout]").click();
    await btn(watch, "Sign in").waitFor();
    assert.equal(
      (await guestContext.request.get(host + "/api/v1/events")).status(),
      401,
    );
    console.log(
      "Latched fault after restart, denied admin action and post-logout denial passed",
    );

    assert.deepEqual(errors, []);
  } catch (e) {
    for (const [label, p] of Object.entries({ ops, onboard, anonymous })) {
      await shot(p, "failure-" + label);
      console.error(label, (await p.locator("body").innerText()).slice(0, 440));
    }
    console.error(errors);
    throw e;
  } finally {
    await guestContext.close();
    await ctx.close();
  }
}
try {
  if (!["--archive-only", "--radio-only"].includes(scope)) {
    const demo = await station();
    try {
      await helm({
        browser,
        host: demo.host,
        open,
        login,
        password,
        folder,
        linkOnly: scope === "--link-only",
        poseOnly: scope === "--pose-only",
      });
      assert.deepEqual(errors, []);
    } finally {
      await demo.stop();
    }
  }
  if (!scope || ["--archive-only", "--radio-only"].includes(scope)) {
    {
      const s = await station();
      try {
        await run(s);
      } finally {
        await s.stop();
      }
    }
    const privateStation = await station(true);
    try {
      const ctx = await browser.newContext();
      const p = await open(ctx, privateStation.host + "/");
      for (const path of [
        "/sim/",
        "/sim/cartridge.json",
        "/sim/engine.js",
        "/sim/river.js",
        "/sim/host.js",
        "/sim/solver.js",
        "/sim/vessel.js",
        "/sim/link.js",
      ]) {
        assert.equal(
          (await ctx.request.get(privateStation.host + path)).status(),
          404,
        );
      }
      await p.getByText("No public reports").waitFor();
      assert.equal(
        await p
          .locator("form,button[data-approve],input[type=password]")
          .count(),
        0,
      );
      await ctx.close();
      console.log("Ordinary station excludes demo routes");
    } finally {
      await privateStation.stop();
    }
  }
} finally {
  await browser.close();
}
