// This readout is a projection of the single currently displayed status.
// No history lookup, uptime fallback, sensor counts or simulator access.
// All times are integral UTC seconds or elapsed seconds; cost is minor units.
import { esc, fmt, utc } from "../display.js";

const whole = x => Number.isSafeInteger(x) && x >= 0;
const timestamp = x => whole(x) && x > 0 && x < 8.64e12;
const duration = t => {
  if (!whole(t)) return "—";
  const d = Math.floor(t/86400), h = Math.floor(t/3600)%24;
  const m = Math.floor(t/60)%60;
  if (d) return `${d}d ${h}h ${m}m`;
  if (h) return m ? `${h}h ${m}m` : `${h}h`;
  return m ? `${m}m ${t%60}s` : t+"s";
};
const amount = q => {
  if (!whole(q.cost_minor) || !whole(q.accepted) || !q.accepted ||
      !/^[A-Z]{3}$/.test(q.currency) ||
      !Intl.supportedValuesOf?.("currency").includes(q.currency)) return "—";
  const f = new Intl.NumberFormat("en-US", {
    style:"currency",currency:q.currency,currencyDisplay:"code",
  });
  return f.format(q.cost_minor / (10**f.resolvedOptions().maximumFractionDigits) / q.accepted);
};
const cause = {
  energy:"Energy",recovery:"Recovery reserve",coverage:"Lost coverage",
  calibration:"Calibration",consumables:"Consumables",fouling:"Fouling",
  equipment:"Equipment",planned:"Planned visit",
};

// Projection is intentionally stricter than ingest. A syntactically valid
// partial observation can be retained without supporting a forecast.
export function serviceStatus(row, at, { connected, replay }) {
  const input = row.sample;
  const unavailable = label => ({ label, profile:"", current:false, replay });
  if (!connected) return unavailable("Disconnected");
  if (!input || input.vessel_id!==row.id || input.schema!=="blue.status.v1" || input.kind!=="status")
    return unavailable("Unknown");
  if (row.stale || !timestamp(input.utc_s) || input.utc_s > at || at-input.utc_s>120)
    return unavailable("Stale");
  const q = input.payload?.service;
  if (!q || q.v!==1 || q.qualified!==false || !["science","platform"].includes(q.profile) ||
      (input.config_id==="SC-01-PV2-960-BLANK" && q.profile!=="platform"))
    return unavailable("Unknown");
  const platform = q.profile==="platform";
  const profile = platform ? "Platform" : "Science";
  if (!timestamp(q.observed_utc))
    return { ...unavailable(platform ? "No lab" : "Unknown"), profile };
  if (q.observed_utc>input.utc_s || at-q.observed_utc>120) return unavailable("Stale");
  const commissioned = timestamp(q.commissioned_utc) && q.commissioned_utc <= q.observed_utc;
  const elapsed = commissioned && whole(q.elapsed_s) &&
    q.observed_utc-q.commissioned_utc===q.elapsed_s ? q.elapsed_s : null;
  const counted = !platform && whole(q.scheduled) && whole(q.accepted) &&
    q.scheduled>0 && q.accepted<=q.scheduled && whole(q.longest_miss) &&
    q.longest_miss<=q.scheduled-q.accepted && ((q.accepted===q.scheduled)===(q.longest_miss===0));
  const limiting = Object.hasOwn(cause, q.cause) ? cause[q.cause] : null;
  const operational = !input.payload.trial_ended && !input.payload.recovery &&
    !input.payload.emergency && !input.payload.heartbeat_utc;
  const predicted = !replay && operational && counted && elapsed!==null && q.censored===true &&
    limiting && timestamp(q.due_utc) && q.due_utc>=q.observed_utc;
  return {
    label: platform ? "No lab" : predicted
      ? `Est. ${duration(Math.max(0,q.due_utc-at))} · ${limiting.toLowerCase()}`
      : elapsed===null ? "Unknown" : "Observed "+duration(elapsed),
    current:true, profile, replay,
    age:at-q.observed_utc,
    asOf:utc(q.observed_utc),
    first:commissioned?utc(q.commissioned_utc):"—",
    elapsed:duration(elapsed),
    end:q.censored===true?"Through last report":q.censored===false?"Limit reached":"Unknown",
    due:predicted?utc(q.due_utc):null,
    cause:limiting??"Unknown",
    coverage:counted ? `${q.accepted}/${q.scheduled} · ${fmt(100*q.accepted/q.scheduled,1)}%` : null,
    consecutive:counted?q.longest_miss:null,
    unscheduled:whole(q.unscheduled)?q.unscheduled:null,
    visit:duration(q.visit_s),remote:duration(q.remote_s),onsite:duration(q.onsite_s),
    cost:counted ?amount(q):"—",
  };
}

export function serviceCard(row,at,options,expanded){
  const v=serviceStatus(row,at,options);
  const item=(key,value,tip="")=>`<div class="row"${tip?' tabindex="0" data-tip="'+esc(tip)+'"':""}><em>${esc(key)}</em><b class="num">${esc(value??"—")}</b></div>`;
  const status=v.profile && !v.due ? v.profile+" · " : "";
  const toggle=`<button data-act="service" id="service-toggle" aria-expanded="${expanded}" aria-controls="service-report" data-tip="Service interval from commissioning to first required visit, invalid science or loss of recovery reserve. Unqualified telemetry only.">
  <span>Service</span><b class="num">${esc(status+v.label)}</b><span aria-hidden="true">${expanded?"−":"+"}</span></button>`;
  const platform = v.profile==="Platform";
  const rows=[
    item("Source",v.replay?"Replay":v.profile?"Status v1":"—","Only the current vessel report is used. A missing value is never backfilled."),
    ...(v.current ? [
    item("Observed UTC",v.asOf,"Observation time and report receipt time may differ."),
    item("Start UTC",v.first,"Deployment after commissioning."),
    item("Follow-up",v.elapsed,"Wall time since commissioning. Through last report is a lower bound on the interval. It ends at the last observation, before any endpoint was observed."),
    item("Endpoint",v.end,"A visit may be requested before it actually occurs. The earlier loss of recovery or valid science also ends the interval."),
    item("Limiting cause",v.cause),
    ...(platform?[item("Science","No lab")]:[
      item("Estimate UTC",v.due,"First projected limit as reported by the station. No forecast from a stale or incomplete report."),
      item("Windows",v.coverage,"Accepted / scheduled. Counts are separate from raw measurement records."),
      item("Longest miss",v.consecutive,"Maximum consecutive missed windows."),
      item("Cost / accepted",v.cost,"Total reported cost divided by accepted observations, in the reported currency."),
    ]),
    item("Unscheduled",v.unscheduled,"Number of unscheduled interventions on this deployment."),
    item("Routine visit",v.visit,"Person-time for the reported routine visit."),
    item("Remote",v.remote,"Cumulative remote person-time."),
    item("On site",v.onsite,"Cumulative on-site person-time."),
    ] : [item("Service interval","Unknown","A current private measurement is required to report an interval.")]),
  ];
  return `<div class="service-card">${toggle}<div id="service-report" ${expanded?"":"hidden"}>
    <div class="row"><small>Unqualified</small><em>${v.current?v.age+" s":v.label}</em></div>
    ${expanded ?rows.join(""):""}</div></div>`;
}
