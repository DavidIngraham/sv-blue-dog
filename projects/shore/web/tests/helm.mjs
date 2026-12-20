// Exercise real independent sailing WASM devices, their messages through a
// disposable station, and the separate public, operator and simulator views.
import assert from "node:assert/strict";
import { join } from "node:path";

async function eventually(fn, name, ms = 20000) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    if (await fn()) return;
    await new Promise((r) => setTimeout(r, 220));
  }
  throw Error("Timeout · " + name);
}

export async function helm({
  browser,
  host,
  open,
  login,
  password,
  folder,
  linkOnly = false,
  poseOnly = false,
}) {
  const ctx = await browser.newContext({
    viewport: { width: 1600, height: 990 },
  });
  const anonymous = await browser.newContext({
    viewport: { width: 390, height: 840 },
  });
  const sim = await open(ctx, host + "/sim/?boats=3");
  const shot = (p, n) => p.screenshot({ path: join(folder, n + ".png") });
  const records = async (path) => {
    const r = await ctx.request.get(host + "/api/v1/" + path);
    assert(r.ok(), path + " " + r.status());
    return r.json();
  };
  const events = async (id = "sc01") =>
    (await records("events?kind=status&vessel_id=" + id + "&limit=500")).events;
  const current = async (id = "sc01") =>
    (await events(id)).sort((a, b) => b.utc_s - a.utc_s || b.seq - a.seq)[0];
  const tasks = async () => (await records("tasks?vessel_id=sc01")).tasks;
  const last = async () => (await tasks()).at(-1);
  const loc = (q) => sim.locator(q),
    press = (q) => loc(q).first().click();
  const panel = loc("#received-vessel");
  const truth = async () =>
    Number(await loc("#preview").getAttribute("data-clock"));
  const frame = async () => Number(await panel.getAttribute("data-frame"));
  const after = async () =>
    sim.waitForFunction(() => !document.querySelector("#sim-body")?.inert);
  const change = async (q, v) => {
    await loc(q).selectOption(v);
    await after();
  };
  const toggle = async (q) => {
    await press("[data-toggle=" + q + "]");
    await after();
  };
  const range = async (selector, value) => {
    await loc(selector).evaluate((node, v) => {
      node.value = v;
      node.dispatchEvent(new Event("input", { bubbles: true }));
      node.dispatchEvent(new Event("change", { bubbles: true }));
    }, value);
    await after();
  };
  const delivery = async (value) =>
    eventually(
      async () => (await current()).payload.path === value,
      value + " status",
    );
  const vessel = async (id) => {
    await press("#manifest [data-vessel=" + id + "]");
    await loc("#received-vessel[data-vessel=" + id + "]").waitFor();
  };
  try {
    await login(sim, "reviewer", password);
    await loc("#run-trial").waitFor({ timeout: 60000 });
    await eventually(async () => (await frame()) > 0, "first valid pose");
    assert.equal(await loc("#link").inputValue(), "Auto");
    assert.equal(await loc("#nav").inputValue(), "Unknown");
    assert.equal((await current()).payload.pose.l, null);
    const start = await truth(),
      first = await current();
    await toggle("catm");
    await loc('#preview[data-path="LoRa"]').waitFor();
    await delivery("LoRa");
    await shot(sim, "gcs-fallback");
    await toggle("lora");
    await loc("#preview[data-path=Offline]").waitFor();
    await sim.waitForTimeout(1700);
    const held = (await current()).id;
    await eventually(
      async () => (await truth()) > start + 4,
      "concurrent physics",
    );
    assert.equal((await current()).id, held);
    await toggle("catm");
    await loc('#preview[data-path="LTE"]').waitFor();
    await delivery("LTE");
    await toggle("lora");
    await eventually(
      async () =>
        Number(await loc("#preview").getAttribute("data-queued")) === 0,
      "reconnected queue",
    );
    console.log(
      "Automatic Cat-M failover, offline acquisition and recovery passed",
    );
    if (linkOnly) return;
    const before = await frame();
    await eventually(async () => (await frame()) > before, "advancing heave");
    assert.match(await panel.locator("output").textContent(), /\d+\.\d{2} m/);
    assert.equal(await panel.locator(".rx-angles b").count(), 5);
    await change("#nav", "On");
    await panel.locator(".rx-lights.lit").waitFor();
    await press(".pose-expand");
    await shot(sim, "gcs-expanded");
    await press(".pose-expand");
    await change("#nav", "Off");
    await panel.locator(".rx-lights").filter({ hasText: /off/i }).waitFor();
    await change("#nav", "On");
    await panel.locator(".rx-lights.lit").waitFor();
    await toggle("run");
    await press("#advance");
    await after();
    const stopped = await current(),
      obs = stopped.payload;
    assert.equal(obs.pose.l, true);
    await eventually(async () => (await frame()) === obs.pose.ms, "same frame");
    const hdg =
      String(Math.round(obs.heading_deg) % 360).padStart(3, "0") + "°";
    assert.equal(
      await panel.locator(".rx-angles b").first().textContent(),
      hdg,
    );
    assert(
      (await panel.locator(".rx-origin").textContent()).includes(
        (obs.pose.ms / 1000).toFixed(2),
      ),
    );
    assert((await panel.locator(".rx-heave svg circle").count()) > 0);
    await shot(sim, "gcs-pose");
    const still = await truth();
    await sim.waitForTimeout(1900);
    assert.equal(await truth(), still);
    assert.equal((await current()).utc_s, stopped.utc_s);
    await toggle("run");
    const ops = await open(ctx, host + "/ops/?boats=3");
    await ops
      .locator('#received-vessel[data-vessel=sc01]:not([data-frame=""])')
      .waitFor();
    assert(await ops.locator("#simulation").isHidden());
    await shot(ops, "gcs-standalone");
    await ops.locator("#manifest [data-vessel=sc02]").click();
    await ops
      .locator("#received-vessel[data-vessel=sc02] .rx-lights")
      .filter({ hasText: /\?/ })
      .waitFor();
    await ops.setViewportSize({ width: 390, height: 840 });
    await ops.locator("#layout").click();
    await ops.locator("#panels [data-hide=inspect]").click();
    await shot(ops, "gcs-phone-instrument");
    await ops.close();
    console.log(
      "Received heave and CAD pose, withheld light, on/off indication, held UTC, independent focus and mobile passed",
    );
    if (!poseOnly) {
      const watch = await open(anonymous, host + "/");
      await watch.locator("#terrain").click();
      await watch.locator("#terrain-layer[data-ready=true]").waitFor();
      assert.equal(
        await watch.locator("input[type=password],form,#command").count(),
        0,
      );
      const publicData = await (
        await anonymous.request.get(host + "/api/v1/public/tracks")
      ).json();
      assert(publicData.tracks.length >= 3);
      for (const point of publicData.tracks)
        for (const field of Object.keys(point))
          assert(
            [
              "id",
              "vessel_id",
              "utc_s",
              "lat_deg",
              "lon_deg",
              "heading_deg",
              "speed_mps",
            ].includes(field),
            "private track field " + field,
          );
      await watch.close();
      for (const label of ["Reach", "W1G", "Chase"]) {
        const before = await truth();
        await change("#camera", label);
        await eventually(
          async () => (await truth()) > before + 0.3,
          "camera update",
        );
        await shot(sim, "gcs-" + label);
      }
      assert.notEqual((await current()).payload.lon_deg, first.payload.lon_deg);
      // Pause telemetry on one radio only. Apply a fresh mission through the
      // service and assert no rescue by direct simulator access.
      assert.equal(await loc("[data-toggle=bench]").count(), 0);
      await change("#link", "Offline");
      await loc("#preview[data-path=Offline]").waitFor();
      await sim.waitForTimeout(1750);
      const latest = await current();
      const target = {
        lat_deg: latest.payload.lat_deg,
        lon_deg: latest.payload.lon_deg + 0.001,
      };
      async function order(lat, lon) {
        await press("#inspect [data-act=controls]");
        await loc("#latitude").fill(String(lat));
        await loc("#longitude").fill(String(lon));
        await press("[data-order=objective]");
        await press("[data-act=review]");
        await press("[data-act=dispatch]");
        await loc("#inspect-content")
          .getByText("Dispatch", { exact: false })
          .first()
          .waitFor();
        await press("#inspect [data-act=cancel]");
        return last();
      }
      const prior = await truth();
      const plan = await order(target.lat_deg, target.lon_deg);
      assert.equal(plan.state, "queued");
      await eventually(
        async () => (await truth()) > prior + 2,
        "physics advances during outage",
      );
      assert.equal((await current()).id, latest.id);
      assert.equal((await last()).state, "queued");
      await shot(sim, "gcs-outage");
      await range("#env-delay", 600);
      await change("#link", "LTE");
      await eventually(
        async () => (await last()).state === "applied",
        "protected objective",
      );
      await eventually(
        async () => (await current()).payload.task_id === plan.id,
        "control report",
      );
      await shot(sim, "gcs-objective");
      const goal = (await current()).payload.goal;
      assert(Math.abs(goal.lon_deg - target.lon_deg) < 0.000001);
      await range("#env-delay", 0);
      await order(45.77, -121.35);
      await eventually(
        async () => (await last()).state === "rejected",
        "unsafe target refused",
      );
      const rejected = await last();
      assert.match(rejected.detail, /BD02|guard|protected/i);
      await loc(`.receipt[data-task="${rejected.id}"] .refusal`).filter({hasText:/BD02|guard|protected/i}).waitFor();
      await loc("[data-last-refusal=sc01]").filter({hasText:/BD02|guard|protected/i}).waitFor();
      await sim.locator("#ticker [data-vessel=sc01]").filter({hasText:/rejected.*(BD02|guard|protected)/i}).first().waitFor();
      assert.equal((await current()).payload.task_id, plan.id);
      await shot(sim, "gcs-rejected");
      await loc("#cursor").focus();
      for (let i = 0; i < 8; i++) await sim.keyboard.press("ArrowLeft");
      await loc(".rx-mode").filter({ hasText: "Replay" }).waitFor();
      await loc("#command-reason").filter({hasText:/Replay/}).waitFor();
      assert(await loc("#inspect [data-act=loiter]").isDisabled());
      await press("#latest");
      await loc(".rx-mode").filter({ hasText: "Sim" }).waitFor();
      await change("#link", "Offline");
      await loc("#preview[data-path=Offline]").waitFor();
      await sim.waitForTimeout(1750);
      const stamp = (await current()).id,
        other = (await current("sc02")).id;
      await panel
        .locator(".rx-message")
        .filter({ hasText: "Stale pose" })
        .waitFor({ timeout: 132000 });
      assert.equal((await current()).id, stamp);
      assert.equal(await frame(), 0);
      assert.equal(await panel.getAttribute("data-samples"), "0");
      assert((await current("sc02")).id > other);
      await shot(sim, "gcs-stale");
      await loc("#command-reason").filter({hasText:/Stale report/}).waitFor();
      await press("#inspect [data-act=loiter]");
      await loc("#map").click({ position: { x: 198, y: 264 } });
      assert(await loc("#inspect [data-act=quick]").isDisabled());
      await press("#inspect [data-act=cancel]");
      assert.equal((await last()).id, rejected.id);
      await change("#link", "LTE");
      await eventually(
        async () => (await current()).id > stamp && (await frame()) > 0,
        "reconnected pose",
        25000,
      );
      await shot(sim, "gcs-restored");
    }
    await press("[data-run=helm_fault]");
    await after();
    await panel.locator(".rx-alarms").filter({ hasText: /helm/i }).waitFor();
    assert((await panel.getAttribute("data-mapped")).includes("Helm"));
    await shot(sim, "gcs-fault");
    await vessel("sc02");
    assert(!(await panel.getAttribute("data-mapped")).includes("Helm"));
    console.log(
      "Separate authority, fresh/held pose and fault geometry verified" +
        (poseOnly
          ? ""
          : " including outage, signed controls, stale lock and recovery"),
    );
  } catch (error) {
    await shot(sim, "failed-gcs");
    console.error((await loc("body").innerText()).slice(-1730));
    throw error;
  } finally {
    await anonymous.close();
    await ctx.close();
  }
}
