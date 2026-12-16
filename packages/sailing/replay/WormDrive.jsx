import React from "react";

// Both viewers read the same interval sample and the completed Rust summary.
// Never infer an average or a trip from the decimated graphics frame stream.
export function WormDrive({ frame, job, metrics }) {
  if (!frame.worm) return null;
  const p = job.worm, x = frame.worm, m = metrics?.worm;
  const h = frame.worm_health;
  const standby = p.standbyW + (p.v2 ? 1000 * p.v2.monitorJ / p.v2.monitorMs : 0);
  const mode = x.tripped ? "tripped" : x.waking ? "waking" :
    x.sleeping ? "asleep" : x.enabled ? "driving" : "disabled";
  return <>
    <h3>Brushless wing · {p.ratio}∶1 worm drive</h3>
    <p>Field-oriented control · {mode}
      {x.currentLimited && " · current limit"}
      {x.voltageLimited && " · voltage limit"}<br />
      Wing {x.speedRadS.toFixed(2)} rad/s · {x.achievedNm.toFixed(2)} N m
      <br />q / d current {x.iqA.toFixed(3)} / {x.idA.toFixed(3)} A
      <br />Bus {x.busW.toFixed(3)} W · winding {x.tempC.toFixed(1)} °C
      <br />Assumed standby {(1000 * standby).toFixed(2)} mW
    </p>
    {h && <p>Drive health · {h.healthy ? "healthy" : h.firstMs == null && h.reason === "none" ? "awaiting report" : h.reason}
      <br />Report age {h.ageMs == null ? "unavailable" : h.ageMs + " ms"} · {h.missed} missed
      <br />Output monitor every {p.v2.monitorMs} ms · {(p.v2.switchHz / 1000).toFixed(0)} kHz PWM
      {h.tripMs != null && <><br />Local trip {(h.tripMs / 1000).toFixed(3)} s</>}
      {h.reportMs != null && <><br />Report received {(h.reportMs / 1000).toFixed(3)} s</>}
      {h.retrievalMs != null && <><br />Retrieval requested {(h.retrievalMs / 1000).toFixed(3)} s</>}
    </p>}
    {m && <p>Full run mean {(1000 * m.meanW).toFixed(1)} mW · peak {m.peakW.toFixed(2)} W
      <br />{(1000 * m.busWh).toFixed(2)} mWh · {m.wakes} wakes · {m.sleepS.toFixed(1)} s asleep
      <br />Peak winding {m.peakC.toFixed(1)} °C · {m.tripped ? "trip" : "no trip"}
      <br />Static lock model {m.locked ? "holds" : "can slip"} · {m.holdSlipRad.toFixed(3)} rad slip
      {m.ripplePpA != null && <>
        <br />PWM ripple {m.ripplePpA.toFixed(3)} A peak to peak
        <br />Path / switching {(1000 * m.conductionWh).toFixed(3)} / {(1000 * m.switchingWh).toFixed(3)} mWh
        <br />Gates / capacitance {(1000 * m.gateWh).toFixed(3)} / {(1000 * m.capacitiveWh).toFixed(3)} mWh
        <br />Output monitor {m.polls} polls · {(1000 * m.monitorWh).toFixed(3)} mWh
      </>}
    </p>}
  </>;
}
