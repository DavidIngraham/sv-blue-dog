import { StudyTip } from "./StudyTip.jsx";
import React, { useState } from "react";

const labels = {
  I: "Implemented",
  A: "Approximate",
  M: "Missing",
  S: "Separate study",
  "-": "Not applicable",
  "?": "Unassessed",
};
const colors = {
  I: "#6aecd3",
  A: "#fcc877",
  M: "#ff9890",
  S: "#8fcaff",
  "-": "#9eb1bc",
  "?": "#b1b4cc",
};
const stamp = (t) => (t == null ? "—" : (t / 1000).toFixed(1) + " s");
export function Coverage({
  chart,
  coverage: c,
  initial,
  subject = "",
  activeIngress,
  save,
  provenance,
  batch,
  start,
  close,
  plot,
}) {
  const [tab, view] = useState(
      ["pilot", "recordWindow", "arrangeRecovery"].includes(subject)
        ? "Functions"
        : "Architecture",
    ),
    [q, query] = useState(subject),
    [selected, select] = useState(initial || "Leak");
  const {
    parts,
    functions,
    interfaces,
    requirements,
    bindings,
    results,
    cases,
  } = c;
  const m = results[selected],
    x = m.ingress;
  const req = requirements.find((r) => r.probes.includes(selected));
  const controls = (k) => ({
    ...batch.jobs[0],
    ingress: cases[k],
    scenario: c.profiles[k],
    trace: true,
  });
  const filter = (rows) =>
    rows.filter((o) =>
      JSON.stringify(o).toLowerCase().includes(q.toLowerCase()),
    );
  function go(k) {
    select(k);
    view("Probes");
  }
  function binding(key) {
    const b = bindings[key];
    if (!b) return null;
    return (
      <div>
        <p>
          <code>
            packages/sailing/src/{b.source} · {b.symbol}
          </code>
        </p>
        <div className="tabs">
          {Object.entries(b.signals).map(([n, u]) => (
            <button
              key={n}
              onClick={() =>
                n.startsWith("ingress.") && !activeIngress
                  ? go("Leak")
                  : plot(n)
              }
            >
              {n} · {u}
              {n.startsWith("ingress.") && !activeIngress
                ? " · Open probe"
                : ""}
            </button>
          ))}
        </div>
        {b.faults.map((k) =>
          cases[k] ? (
            <button key={k} onClick={() => go(k)}>
              {k}
            </button>
          ) : (
            <span key={k}> · {k} in Trial setup </span>
          ),
        )}
      </div>
    );
  }
  function check(r) {
    return (
      <details key={r.id}>
        <summary>
          {r.code} · {r.id.split("::").pop()} ·{" "}
          {r.probes.length
            ? r.probes.length + " virtual probes"
            : "Plan only in this report"}
        </summary>
        <StudyTip label="Requirement">{r.text}</StudyTip>
        <code>{r.id}</code>
        {chart && /^SC-02[1-7]$/.test(r.code) && (
          <button onClick={chart}>Explore geographic trials</button>
        )}
        <p>Allocated to {r.owners.join(", ")}</p>
        {r.checks.map((o) => (
          <p key={o.id}>
            {o.code} · {o.text}
          </p>
        ))}
        {r.probes.map((k) => (
          <button key={k} onClick={() => go(k)}>
            {k}
          </button>
        ))}
      </details>
    );
  }
  const direct = parts.filter((v) => v.key).length;
  const known = parts.filter(
    (v) => !Object.values(v.dimensions).includes("?"),
  ).length;
  return (
    <aside className="panel sheet signals audit">
      <header>
        <strong>H1 · Coverage</strong>
        <button
          onClick={() => save("coverage.json", { coverage: c, provenance })}
        >
          JSON
        </button>
        <button onClick={close}>Close</button>
      </header>
      <div className="scroll">
        <div className="tabs">
          {[
            "Architecture",
            "Functions",
            "Interfaces",
            "Requirements",
            "Probes",
          ].map((n) => (
            <button
              key={n}
              aria-pressed={tab === n}
              onClick={() => {
                view(n);
                query("");
              }}
            >
              {n}
            </button>
          ))}
        </div>
        <div className="totals">
          {[
            [known + "/" + parts.length, "Parts assessed"],
            [direct + "/" + parts.length, "Direct Rust links"],
            [
              requirements.filter((r) => r.probes.length).length +
                "/" +
                requirements.length,
              "Objectives probed",
            ],
            [Object.keys(results).length, "Virtual runs"],
          ].map(([v, k]) => (
            <div key={k}>
              <b>{v}</b>
              <small>{k}</small>
            </div>
          ))}
        </div>
        <StudyTip label="Virtual only">
          SC-01 · C1 · H1 · Virtual screening only. No accepted physical
          evidence. The pump space is reserved with no pump fitted.
        </StudyTip>
        {tab !== "Probes" && (
          <input
            aria-label="Search coverage"
            type="search"
            placeholder="Search names, allocations or IDs"
            value={q}
            onChange={(e) => query(e.target.value)}
          />
        )}
        {tab === "Architecture" && (
          <>
            <StudyTip label="Coverage">
              Expand a part for its SysML identity and linked plots. Parent
              coverage does not transfer to children.
            </StudyTip>
            <div className="legend">
              {Object.entries(labels).map(([k, v]) => (
                <span key={k} style={{ color: colors[k] }}>
                  {k} {v}
                </span>
              ))}
            </div>
            <div className="matrixScroll">
              <div className="matrix">
                <div className="columns">
                  <b>Vessel occurrence</b>
                  {Object.keys(parts[0].dimensions).map((k) => (
                    <small key={k}>{k}</small>
                  ))}
                </div>
                {filter(parts).map((p) => (
                  <details key={p.path}>
                    <summary className="columns">
                      <b>{"› " + p.path}</b>
                      {Object.entries(p.dimensions).map(([k, v]) => (
                        <span
                          title={k + " · " + labels[v]}
                          style={{ color: colors[v] }}
                          key={k}
                        >
                          {v}
                        </span>
                      ))}
                    </summary>
                    <code>{p.id}</code>
                    {p.note && <StudyTip label="Scope">{p.note}</StudyTip>}
                    {binding(p.key)}
                    {requirements
                      .filter((r) => r.owners.includes(p.id))
                      .map(check)}
                  </details>
                ))}
              </div>
            </div>
          </>
        )}
        {tab === "Functions" && (
          <>
            {filter(functions).map((f) => (
              <details key={f.path}>
                <summary>
                  {f.path} → {f.owners.join(", ")}
                </summary>
                <code>{f.id}</code>
                {binding(f.key) ?? (
                  <StudyTip label="Allocation">
                    No direct function binding. Recovery team actions remain
                    external.
                  </StudyTip>
                )}
              </details>
            ))}
            <p>
              {c.allocations.length} native allocation relationships including
              operational roles.
            </p>
          </>
        )}
        {tab === "Interfaces" &&
          filter(interfaces).map((e) => (
            <details key={e.id}>
              <summary>
                {e.name} · {e.status}
              </summary>
              <code>
                {e.id} · {e.kind}
              </code>
              <p>{e.ends.join(" → ")}</p>
              {["monitoredSpace", "waterAlarm"].includes(e.name) &&
                binding("monitor")}
            </details>
          ))}
        {tab === "Requirements" && filter(requirements).map(check)}
        {tab === "Probes" && (
          <>
            <h3>Ingress · controlled native runs</h3>
            <div className="tabs">
              {Object.keys(results).map((k) => (
                <button
                  key={k}
                  aria-pressed={k === selected}
                  onClick={() => select(k)}
                >
                  {k}
                </button>
              ))}
            </div>
            <div className="probe">
              <div>
                <h3>
                  {req.code} · {selected}
                </h3>
                <StudyTip label="Requirement">{req.text}</StudyTip>
                <p>
                  End water {x.water_kg.toFixed(2)} kg · steering bay{" "}
                  {(x.steering_m3 * 1000).toFixed(2)} L · centre freeboard{" "}
                  {(1000 * x.freeboard_m).toFixed(0)} mm
                </p>
                <p>
                  Confirmation {stamp(x.confirmed_ms)} · request{" "}
                  {stamp(x.requested_ms)} · delivered {stamp(x.delivered_ms)} ·
                  missed slots {x.missed_slots}
                </p>
                <p>
                  {m.terminal} · {m.eligible} eligible · {m.used_wh.toFixed(4)}{" "}
                  Wh
                </p>
                <button
                  className="primary"
                  onClick={() => start(controls(selected), selected)}
                >
                  Run {selected}
                </button>{" "}
                <button
                  onClick={() =>
                    save(selected + ".json", {
                      ...batch,
                      jobs: [controls(selected)],
                    })
                  }
                >
                  Native job
                </button>
              </div>
              <div>
                <h3>Observed checks</h3>
                {Object.entries(m.observations).map(([k, v]) => (
                  <p key={k} style={{ color: v ? colors.I : colors.M }}>
                    {v ? "✓" : "×"} {k}
                  </p>
                ))}
              </div>
            </div>
            <StudyTip label="Probe basis">
              Each button runs the original probe with its own seed and
              conditions. Open Signals for the new trajectory. The observations
              above stay tied to the packaged native run.
            </StudyTip>
            <p>
              Independent fully flooded displacement margin · main{" "}
              {c.margins.main.toFixed(2)} kg · main and steering{" "}
              {c.margins.barrier.toFixed(2)} kg. A short run with positive
              freeboard cannot establish long-term flotation.
            </p>
            {check(req)}
          </>
        )}
      </div>
    </aside>
  );
}
