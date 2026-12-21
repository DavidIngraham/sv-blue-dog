// Black-box review and delivery in the packaged browser station. No events,
// permissions or tasks are injected. Only the user's GCS actions cause writes.
import assert from "node:assert/strict";

export async function commandReview(page, shot, { passageMode = false } = {}) {
  const loc = (selector) => page.locator(selector);
  const press = (selector) => loc(selector).click({ timeout: 12000 });
  // Both the title-bar close and "Back to vessel" dismiss a result.
  const inspect = (action) => press(
    `#inspect ${action === "cancel" ? ".bar " : ""}[data-act="${action}"]`
  );
  const snapshot = () => page.evaluate(async () => {
    const { fleet } = await import("./station.js");
    const result = await fleet({ op: "snapshot", limit: 2 });
    return result.vessels.find(v => v.id === "sc01");
  });
  const wait = (selector, text) => loc(selector).filter({ hasText: text })
    .first().waitFor({ timeout: 22000 });
  const change = async (path) => {
    // A fault can be visible before the station refresh finishes. While
    // the panel is inert its change handler will ignore a scripted selection.
    await loc("#sim-body:not([inert]) #link").selectOption(path);
    await page.waitForFunction(value => !document.querySelector("#sim-body").inert &&
      document.querySelector("#link")?.value === value &&
      document.querySelector("#preview").dataset.path === value, path);
  };
  const mark = async (offset) => {
    const map = loc("#map");
    const size = await map.boundingBox();
    await map.click({ position: {
      x: size.width * (0.5 + offset),
      y: size.height / 2,
    } });
    await inspect("quick");
  };
  const send = async (offset, expected, radius = 45, dwell = 120) => {
    await inspect("center");
    await inspect("loiter");
    for (const [key, value] of [["radius", radius], ["dwell", dwell]]) {
      await press(`#inspect [data-${key}="${value}"]`);
    }
    await mark(offset);
    await wait("#inspect-content", `${radius} m · ${dwell} s dwell`);
    await inspect("dispatch");
    await wait("#inspect [data-receipt=sc01]", expected);
    const boat = await snapshot();
    const issued = boat.tasks.find(t => t.kind === "command");
    assert.equal(issued.metadata.command, "loiter");
    assert.equal(issued.metadata.args.radius_m, radius);
    assert.equal(issued.metadata.args.dwell_s, dwell);
    assert.equal(issued.state, expected);
    return issued;
  };

  assert.equal(await loc("[data-toggle=bench]").count(), 0);
  const initial = await snapshot();
  assert.equal(initial.blocked.loiter, null, JSON.stringify(initial.blocked));
  assert.equal(initial.tasks.length, 0);
  assert(!("bench" in initial.status.payload));
  assert(!("solar_w" in initial.status.payload));
  await wait("#truth-boot", /Modeled solar [\d.,]+ W/);
  await press("[data-view=ops]");
  await press("#manifest [data-vessel=sc01]");
  await wait("#inspect-content", /Solar —/);
  assert(await loc("#simulation").isHidden());

  // Follow the public blog journey in Operations, leaving the link and
  // simulated boat run settings untouched. Check each delivered report.
  if (passageMode) {
    const reports = [];
    const report = async (state) => {
      await wait("[data-receipt=sc01]", "applied");
      await wait("[data-reason=sc01]", new RegExp("· " + state + "\\b", "i"));
      const { tasks: [task], status: { seq, payload } } = await snapshot();
      assert.equal(task.state, "applied");
      assert.equal(payload.task_id, task.id);
      assert.equal(payload.goal_state, state);
      assert(task.id > (reports.at(-1)?.id ?? 0));
      assert(seq > (reports.at(-1)?.seq ?? -1));
      reports.push({ id: task.id, seq, state, mode: payload.mode,
        goal: payload.goal, dwell_left_s: payload.dwell_left_s, leg_target: payload.leg_target });
      await shot("passage-" + state);
      return { task, payload };
    };
    const loiter = await send(0.008, "applied", 20, 5);
    await wait("[data-reason=sc01]", /· transit\b/);
    await shot("passage-transit");
    await loc("[data-reason=sc01]").filter({hasText: /· loiter\b/})
      .waitFor({timeout: 120000});
    const first = await report("loiter");
    assert.equal(first.task.id, loiter.id);
    assert(first.payload.dwell_left_s > 0);
    await page.waitForFunction(async id => {
      const { fleet } = await import("./station.js");
      const { vessels } = await fleet({op:"snapshot", limit:2});
      const report = vessels.find(v => v.id === "sc01").status.payload;
      return report.task_id === id && report.goal_state === "loiter" && report.dwell_left_s === 0;
    }, loiter.id, {timeout: 30000});
    await press("#hold-passage");
    await wait("#inspect [data-act=dispatch]:enabled", "Hold SC-01");
    await inspect("dispatch");
    const held = await report("hold");
    assert.equal(held.task.metadata.args.mode, "hold");
    assert.equal(held.payload.mode, "Hold");
    for (const key of ["goal", "leg_start", "leg_target", "dwell_left_s", "return_wh"])
      assert(held.payload[key] == null, "Old guidance after Hold · " + key);
    await inspect("cancel");
    await inspect("center");
    await press('#inspect [data-tool="Objective"]');
    await mark(0.045);
    await inspect("dispatch");
    const next = await report("active");
    assert.equal(next.task.metadata.command, "objective");
    assert.notEqual(next.payload.mode, "Hold");
    assert(next.payload.dwell_left_s == null);
    assert(next.payload.leg_target);
    for (const key of ["lat_deg", "lon_deg"])
      assert.equal(next.payload.goal[key], next.task.metadata.args[key]);
    assert.notEqual(next.payload.goal.lon_deg, loiter.metadata.args.lon_deg);
    return { url: page.url(), vessel: "sc01", reports };
  }

  await press("[data-view=sim]");
  await loc("#session-type").selectOption("Timed trial");
  await press('[data-run="conditions"]');
  await loc("#sim-body:not([inert])").waitFor();
  await wait("#truth-boot", /restarted/);
  await press("[data-view=ops]");

  // Focus sets 4.3 km across the chart. The first mark is about 300 m
  // east of the latest report, with too little time for the round trip.
  const refused = await send(0.07, "rejected");
  const detail = /BD02 9 · Too little time for passage, dwell and return/;
  assert.match(refused.detail, /BD02 (?:veto )?9\b/);
  await wait("#inspect [data-reason=sc01]", detail);
  await shot("loiter-refused");
  await inspect("cancel");
  await wait("[data-last-refusal=sc01]", detail);
  await wait("#ticker [data-vessel=sc01]", detail);
  await press("#manifest [data-vessel=sc02]");
  assert.equal(await loc("[data-last-refusal]").count(), 0);
  await press("#manifest [data-vessel=sc01]");
  await wait(`.receipt[data-task="${refused.id}"] .refusal`, detail);
  assert.equal((await snapshot()).tasks.at(0).detail, refused.detail);

  // Near the observed boat at the 1.2 km review zoom. Keep the operator's
  // default 45 m disk and 120 s dwell and verify the actual command receipt.
  const accepted = await send(0.02, "applied");
  await wait("#inspect [data-reason=sc01]", /loiter|transit|accepted/);
  assert.equal((await snapshot()).status.payload.task_id, accepted.id);
  await shot("loiter-applied");
  await inspect("cancel");

  // No radio contact. Keep a real order pending, then interrupt a second
  // (multi-recipient) draft from the toolbar. Only the focus may be stopped.
  await press("[data-view=sim]");
  await change("Offline");
  await inspect("controls");
  await press("#inspect [data-order=heading]");
  await inspect("review");
  await inspect("dispatch");
  await wait("[data-receipt=sc01]", "queued");
  const queued = await snapshot();
  assert.equal(queued.tasks[0].metadata.command, "heading");
  assert.equal(queued.status.payload.task_id, accepted.id);
  const pending = queued.tasks[0].id;
  await inspect("cancel");
  await inspect("controls");
  await press("#inspect [data-order=heading]");
  await press("#inspect [data-target=sc02]");
  assert.equal(await loc("#inspect [data-target].assigned").count(), 2);
  await wait("#hold-passage", "Hold SC-01");
  await press("#hold-passage");
  await wait("#inspect [data-act=dispatch]:enabled", "Hold SC-01");
  assert.equal(await loc("#inspect [data-target], #inspect [data-act=all]").count(), 0);
  assert.equal((await snapshot()).tasks[0].id, pending);
  await shot("interrupt-review");
  await inspect("dispatch");
  await wait("[data-receipt=sc01]", "queued");
  await wait("[data-reason=sc01]", /Awaiting receipt/);
  const held = await snapshot(), stop = held.tasks[0];
  assert.equal(stop.metadata.args.mode, "hold");
  assert.equal(held.tasks.find(t=>t.id===pending).state, "superseded");
  assert(held.blocked.motion);
  assert.equal(held.status.payload.task_id, accepted.id);
  assert.equal(held.status.seq, queued.status.seq);
  assert.equal(await loc("[data-receipt]").count(), 1);
  await shot("interrupt-queued");
  await change("LTE");
  await wait("[data-receipt=sc01]", "applied");
  await wait("[data-reason=sc01]", /· hold\b/i);
  const stopped = (await snapshot()).status.payload;
  assert.equal(stopped.task_id, stop.id);
  assert.equal(stopped.goal_state, "hold");
  assert.equal(stopped.mode, "Hold");
  for (const k of ["goal", "leg_start", "leg_target", "dwell_left_s", "return_wh"])
    assert(stopped[k] == null, "Old guidance after interruption · " + k);
  await shot("interrupt-reported");
  await inspect("cancel");
  await wait(`.receipt[data-task="${pending}"]`, /superseded/i);
  await press("[data-view=ops]");
  // Changing the simulation dock restores fleet zoom. Center limits it
  // to 4.3 km across, so 0.006 puts the next mark about 26 m to the east.
  const fresh = await send(0.006, "applied");
  await wait("#inspect [data-reason=sc01]", /loiter|transit|accepted/);
  assert.equal((await snapshot()).status.payload.task_id, fresh.id);
  assert(fresh.id > stop.id);
  await inspect("cancel");

  // A steering latch asserted across a complete outage must not appear
  // in Operations or change an open review before its report arrives.
  await press("[data-view=sim]");
  await change("Offline");
  await inspect("controls");
  await press("#inspect [data-order=heading]");
  await inspect("review");
  await loc("#inspect [data-act=dispatch]:enabled").waitFor();
  const before = await snapshot();
  await press("#sim-body [data-run=helm_fault]");
  await wait("#sim-link", /Helm/);
  assert.equal((await snapshot()).status.seq, before.status.seq);
  assert(await loc("#inspect [data-act=dispatch]").isEnabled());
  assert.equal(await loc("#review-invalid").count(), 0);
  await change("LTE");
  await wait("#review-invalid", "Eligibility changed");
  assert(await loc("#inspect [data-act=dispatch]").isDisabled());
  const latch = /Helm fault latched/;
  await wait("#inspect [data-reason=sc01]", latch);
  await wait("#manifest [data-vessel=sc01] .status", latch);
  await wait("#ticker [data-vessel=sc01]", latch);
  await wait("#inspect [data-act=dispatch]", "Send blocked");
  await shot("review-revoked");
  await inspect("cancel");
  await wait("#command-reason", latch);
  const after = await snapshot();
  assert.equal(after.tasks.length, before.tasks.length);
  assert(after.blocked.motion && after.blocked.heading);
  assert.equal(after.blocked.stop, null);
  await inspect("controls");
  await press("#inspect [data-order=heading]");
  assert(await loc("#inspect [data-target=sc01]").isDisabled());
  assert(await loc("#inspect [data-target=sc02]").isEnabled());
  await wait("#inspect [data-reason=sc01]", latch);
  await inspect("cancel");
  await loc("#cursor").focus();
  await page.keyboard.press("ArrowLeft");
  await wait("#command-reason", /Replay/);
  assert(await loc("#inspect [data-act=loiter]").isDisabled());
  await wait("#hold-passage", "Go live");
  await press("#hold-passage");
  await wait("#command-reason", latch);
  await page.setViewportSize({ width: 390, height: 844 });
  await press("[data-view=ops]");
  await press("#layout");
  await press("#panels [data-hide=inspect]");
  await loc("#command-reason").scrollIntoViewIfNeeded();
  await wait("#command-reason", latch);
  const fits = await loc("#command-reason").evaluate(el => {
    const rect = el.getBoundingClientRect();
    return el.scrollWidth <= el.clientWidth + 1 && rect.left >= 0 && rect.right <= innerWidth;
  });
  assert(fits, "Reason clipped in the phone inspector");
  await shot("commands-phone");
  // A latched steering fault blocks movement, not the authorized stop.
  // A second reviewed action is always required, including after Go live.
  await page.setViewportSize({ width: 320, height: 740 });
  assert(await loc("#hold-passage").evaluate(el => el.getBoundingClientRect().right <= innerWidth &&
    el.getBoundingClientRect().height >= 40 && el.scrollWidth <= el.clientWidth + 1 &&
    document.querySelector("#top").scrollWidth <= innerWidth + 1));
  await press("#hold-passage");
  await wait("#inspect [data-act=dispatch]:enabled", "Hold SC-01");
  await press("#inspect [data-act=offer-abort]");
  await wait("#inspect [data-act=dispatch]:enabled", "Abort SC-01");
  await wait("#inspect [data-stop=abort]", /latch/i);
  await shot("abort-phone");
  await inspect("cancel");
  assert.equal((await snapshot()).tasks.length, after.tasks.length);
  await page.setViewportSize({ width: 1560, height: 960 });
  return { refused: refused.detail, accepted: accepted.id, superseded: pending,
    held: stop.id, next: fresh.id, blocked: after.blocked.motion };
}
