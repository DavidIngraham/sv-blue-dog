// Delivered GCS only. Enter through pages.mjs in "weather" mode after the
// network has been cut. The operator has issued no command or grant.
import assert from "node:assert/strict";

export async function weatherDock(p, shot) {
  const loc = (q) => p.locator(q);
  const active = loc("#truth-model"),
    sea = loc("#truth-sea");
  const info = async () =>
    p.evaluate(async () => {
      const { fleet } = await import("./station.js");
      const { vessels } = await fleet({ op: "snapshot", limit: 3 });
      return {
        epochs: vessels.map((v) => v.status?.epoch),
        tasks: vessels.reduce((n, v) => n + v.tasks.length, 0),
      };
    });
  const preview = loc("#preview"),
    canvas = loc("#preview canvas");
  const restart = async () => {
    await loc('[data-run="conditions"]').click();
    await p.waitForFunction(() => {
      const state = document.querySelector("#env-state");
      return (
        state &&
        !state.textContent &&
        !document.querySelector("#sim-body").inert
      );
    });
  };
  const reveal = async () => {
    await p.mouse.move(4, 4);
    await p.keyboard.press("Escape");
    await loc("#sim-body").evaluate((el) => (el.scrollTop = 0));
  };
  const original = await sea.innerText();
  await loc("#wind-head").selectOption("Firmware");
  assert.match(await active.innerText(), /compensated/i);
  await loc("#session-type").selectOption("Timed recording");
  await loc('[data-weather="Swell"]').click();
  await loc("#env-duration").press("Home");
  assert.equal(await loc("#env-duration").inputValue(), "30");
  assert.equal(await sea.innerText(), original);
  assert.match(await active.innerText(), /^Dry calm/);
  assert.equal(await loc("#env-state").innerText(), "· PREVIEW");
  await restart();
  assert.match(await active.innerText(), /^Swell.*W1G firmware/i);
  await loc("#wind-head").selectOption("Compensated");
  assert.notEqual(await sea.innerText(), original);
  await reveal();
  await shot("swell");

  const previous = await sea.innerText();
  await loc("#site").selectOption("Mosier");
  assert.equal(await sea.innerText(), previous);
  const pending = await loc("#env-period").getAttribute("value");
  await restart();
  assert.match(await sea.innerText(), /^Mosier/);
  assert.match(await active.innerText(), /compensated/i);
  assert.equal(await loc("#env-period").getAttribute("value"), pending);
  assert.match(await active.innerText(), /^Swell/);
  assert.equal(await loc("#env-duration").inputValue(), "30");
  const committed = await sea.innerText();
  await loc('[data-weather="Light"]').click();
  await loc("#restart").click();
  await p.waitForFunction(
    () =>
      !document.querySelector("#env-state")?.textContent &&
      !document.querySelector("#sim-body").inert,
  );
  assert.equal(await sea.innerText(), committed);
  // A condition restart clears the old station status. A radio exchange
  // can carry an acknowledgement before the new boot's first report.
  await p.waitForFunction(async () => {
    const { fleet } = await import("./station.js");
    const { vessels } = await fleet({ op: "snapshot", limit: 3 });
    return vessels.length === 3 && vessels.every(v => Number.isInteger(v.status?.epoch));
  }, undefined, { timeout: 30000, polling: 250 });
  const before = await info();
  assert.equal(before.tasks, 0);
  assert(before.epochs.every(Number.isInteger));
  await loc('[data-stress="Hatchery classic"]').click();
  await loc("#leave-stress").waitFor();
  assert.equal(await preview.getAttribute("data-study"), "Hatchery classic");
  assert.equal(await loc("[data-toggle=bench]").count(), 0);
  assert.match(await loc("#sim-body").innerText(), /No release/i);
  assert.match(await loc("#sim-body").innerText(), /3\.2 s/);
  await p.mouse.move(4, 4);
  await shot("classic");
  // The physical case can legitimately fail early. At most 30 s of
  // simulation, followed by a one-minute fixed observation at the origin.
  await p.waitForFunction(
    () => document.querySelector("#preview canvas")?.dataset.waveNs,
    undefined,
    { timeout: 150000 },
  );
  await loc("#sim-status em").filter({ hasText: "Waves only" }).waitFor();
  assert.match(await loc("#study-stop").innerText(), /Hull stopped/i);
  const finalNs = Number(await canvas.getAttribute("data-ns"));
  const firstWave = Number(await canvas.getAttribute("data-wave-ns"));
  assert(firstWave > finalNs && finalNs <= 30000000000);
  await p.waitForFunction(
    (n) =>
      Number(document.querySelector("#preview canvas")?.dataset.waveNs) >
      n + 1e9,
    firstWave,
  );
  assert.equal(Number(await canvas.getAttribute("data-ns")), finalNs);
  assert(Number(await canvas.getAttribute("data-error")) < 1e-5);
  await shot("waves");
  await loc("#leave-stress").click();
  await active.waitFor();
  assert.equal(await preview.getAttribute("data-study"), null);
  assert.equal(await canvas.getAttribute("data-wave-ns"), null);
  assert.equal(await sea.innerText(), committed);
  assert.deepEqual(await info(), before);
  assert.match(await loc("#truth-wing").innerText(), /Wing.*Wind age/);
  await loc('[data-run="trim"]').click();
  await loc("#study-trim").waitFor();
  assert.equal(await preview.getAttribute("data-study"), "Swell trim");
  assert.match(await loc("#study-trim").innerText(), /Wing.*Heel.*Wind age/);
  await loc("#study-stop").filter({ hasText: "Hull stopped" }).waitFor({ timeout: 120000 });
  assert.equal(await canvas.getAttribute("data-wave-ns"), null);
  assert.match(await loc("#study-trim").innerText(), /drive off.*last target/);
  await shot("trim");
  await loc("#leave-stress").click();
  await active.waitFor();
  assert.equal(await sea.innerText(), committed);
  assert.deepEqual(await info(), before);
  await loc("#stability").selectOption("Reference + control");
  await loc('[data-run="trim"]').click();
  await loc("#study-trim").filter({ hasText: /Ideal reference.*Predicted peak/ }).waitFor();
  assert.match(await loc("#sim-body").innerText(), /Reference \+ control/);
  await shot("predictive");
  await loc("#leave-stress").click();
  await active.waitFor();
  assert.deepEqual(await info(), before);
  await loc('[data-weather="Dry calm"]').click();
  await loc("#wind-head").selectOption("Disconnected");
  await restart();
  assert.match(await active.innerText(), /Dry calm.*W1G disconnected/i);
  await loc("#truth-wing").filter({ hasText: /drive off.*No fresh wind.*Roll moment/ }).waitFor();
  await reveal();
  await shot("disconnected");
  assert.equal((await info()).tasks, 0);
  return {
    committed,
    hullStopNs: finalNs,
    firstWaveNs: firstWave,
    tasks: before.tasks,
  };
}
