//! Native-only loopback from verified edge state to the same no-output
//! controller. No sockets, secrets, serving routes or station truth inputs.
//! The single synthetic identity matches the preserved SC-01 960 fixture.
use crate::{Bench, Inputs, Stop, Trace, fixture::ID, route::Mounted, state::Store};
use blue_edge::{Edge, Event, InstalledRegion, Link, Permit, Receipt, Task};
use serde_json::json;
use std::string::String;

pub const CONFIG: &str = "SC-01-PV2-960";
pub const VESSEL: &str = "sc01";

/// Only an authenticated stop reaches this test adapter. An Edge receipt
/// remains distinct from the subsequent VC1 status.
pub fn stop(
    edge: &mut Edge,
    task: &Task,
    link: Link,
    utc: u64,
    complete_ms: u64,
    p: Permit,
) -> Result<Stop, String> {
    accept_stop(edge, task, link, utc, complete_ms, p).map(|(s, _)| s)
}

fn accept_stop(
    edge: &mut Edge,
    task: &Task,
    link: Link,
    utc: u64,
    complete_ms: u64,
    p: Permit,
) -> Result<(Stop, Receipt), String> {
    let m = &task.metadata;
    if task.vessel_id != VESSEL
        || m["config_id"] != CONFIG
        || task.kind != "command"
        || !(m["command"] == "abort" || m["command"] == "mode" && m["args"]["mode"] == "hold")
    {
        return Err("only local SC-01 dry stops are supported".into());
    }
    let prior = edge.status_at(utc)?["last_command"]["task_id"].as_u64();
    let receipt = edge.offer(task, link, utc, p)?;
    let after = edge.status_at(utc)?;
    if prior == Some(task.id)
        || receipt.state != "applied"
        || after["mode"] != "hold"
        || after["last_command"]["task_id"] != task.id
        || after["boot_epoch"] != m["authority_epoch"]
        || after["motion_permitted"] != false
    {
        return Err("no current stop at this boot".into());
    }
    let boot = after["boot_epoch"]
        .as_u64()
        .and_then(|n| u32::try_from(n).ok())
        .ok_or("invalid boot")?;
    Ok((
        Stop {
            id: task.id,
            boot,
            completed_ms: complete_ms,
        },
        receipt,
    ))
}

pub struct StopReport {
    /// The signed task's local disposition. Controller evidence is separate.
    pub decision: Receipt,
    pub trace: Trace,
    pub queued: Event,
    pub received_ms: u64,
    pub decision_ms: u64,
    pub queued_ms: u64,
}

/// All handles belong to the same foreground task for one grant.
pub struct Cycle<'a, 'r, S> {
    pub bench: &'a mut Bench<S>,
    pub edge: &'a mut Edge,
    pub image: &'a InstalledRegion,
    pub route: &'a mut Mounted<'r>,
}
impl<S: Store> Cycle<'_, '_, S> {
    /// Process one completely received command. Start the local deadline
    /// before signature/owner checks, sample the controller and *commit* its
    /// status to the actual outbound journal before returning. No send,
    /// physical effect or shore receipt is inferred. A storage failure after
    /// a stop does not restore the receiver's previous permission.
    pub fn process_stop(
        &mut self,
        mut inputs: Inputs<'_>,
        task: &Task,
        link: Link,
        utc: u64,
        p: Permit,
        clock: impl Fn() -> u64,
    ) -> Result<StopReport, String> {
        cycle(self.edge, task, link, utc, p, &clock, |edge, stop| {
            inputs.stop = Some(stop);
            regional_step(
                self.bench, inputs, edge, self.image, self.route, utc, &clock,
            )
        })
    }
}

/// Stop-only boundary for a station without a commissioned chart or
/// observations. A missing chart blocks an ordinary passage. It must not
/// prevent a verified operator stop from reaching the local safety latch.
pub fn inhibited_stop<S: Store>(
    bench: &mut Bench<S>,
    edge: &mut Edge,
    task: &Task,
    link: Link,
    utc: u64,
    p: Permit,
    clock: impl Fn() -> u64,
) -> Result<StopReport, String> {
    cycle(edge, task, link, utc, p, &clock, |_, stop| {
        bench.without_chart(Some(stop), &clock)
    })
}

fn cycle(
    edge: &mut Edge,
    task: &Task,
    link: Link,
    utc: u64,
    p: Permit,
    clock: &impl Fn() -> u64,
    grant: impl FnOnce(&Edge, Stop) -> Trace,
) -> Result<StopReport, String> {
    let received_ms = clock();
    let (stop, decision) = accept_stop(edge, task, link, utc, received_ms, p)?;
    let decision_ms = clock();
    let trace = grant(edge, stop);
    let queued = status(&trace, utc)?;
    if !edge.record(&queued)? {
        return Err("duplicate controller receipt".into());
    }
    let queued_ms = clock();
    if trace.stop_receipt != Some(task.id)
        || decision_ms < received_ms
        || trace.start_ms < decision_ms
        || queued_ms < trace.end_ms
        || queued_ms.checked_sub(received_ms).is_none_or(|n| n > 1000)
    {
        return Err("no timely onboard stop confirmation".into());
    }
    Ok(StopReport {
        decision,
        trace,
        queued,
        received_ms,
        decision_ms,
        queued_ms,
    })
}

/// A revoked or missing reader must run a negative grant, never skip a
/// cycle with the last successful controller request still visible.
pub fn regional_step<S: Store>(
    bench: &mut Bench<S>,
    i: Inputs<'_>,
    edge: &Edge,
    image: &InstalledRegion,
    route: &mut Mounted<'_>,
    utc: u64,
    clock: impl Fn() -> u64,
) -> Trace {
    let active = bench.identity() == ID
        && image.assigned_to(VESSEL, CONFIG)
        && route.matches_image(image.pin(), image.boot())
        && edge.check_reader(utc, image).is_ok();
    let mut inputs = i;
    if !active {
        // Also deny accidental use with an unbound bench.
        inputs.review.reviewed_reach = false;
    }
    bench.step(inputs, active.then_some((route, utc)), clock)
}

/// Preserve gaps. The exercise contains local coordinates only, so no
/// WGS84 fix can be published. These are private status packets, never
/// grant or activation receipts. UTC is the supplied synthetic capture
/// clock, not the eventual time of transmission.
pub fn status(t: &Trace, utc: u64) -> Result<Event, String> {
    if t.state.identity != ID || t.sequence == 0 || utc == 0 {
        return Err("unknown benchmark identity".into());
    }
    let mut faults = std::vec::Vec::new();
    for (mask, label) in [
        (crate::WING, "Wing"),
        (crate::HELM, "Helm"),
        (crate::AIR, "Wind sensor"),
        (crate::RADIO, "AIS"),
        (crate::FLOOD, "Ingress monitor"),
        (crate::DEADLINE, "Control deadline"),
        (crate::POWER, "Power"),
        (crate::WATCH, "Watch"),
        (crate::SENSOR, "Observation"),
        (crate::ROUTE, "Chart"),
        (crate::STORAGE, "Journal"),
        (crate::AUTHORITY, "Authority"),
        (crate::RESET, "Reset"),
        (crate::CONTROL, "Controller"),
        (crate::EXTERNAL_STOP, "Stop"),
    ] {
        if mask & t.faults != 0 {
            faults.push(label)
        }
    }
    let shaft = [0, 1].map(|i| {
        if t.faults & [crate::WING, crate::HELM][i] != 0 {
            return None;
        }
        t.shaft[i]
            .filter(|a| a.flags == 0)
            .and_then(|a| a.shaft_rad.map(|x| f32::round(x * 1000.) as i32))
    });
    let mut observation = Event {
        vessel_id: VESSEL.into(),
        config_id: CONFIG.into(),
        source_id: "vc1-dry".into(),
        clock_id: "synthetic".into(),
        epoch: u64::from(t.state.boot),
        seq: u64::from(t.sequence),
        utc_s: utc,
        kind: "status".into(),
        schema: "blue.status.v1".into(),
        payload: json!({"position_valid":false,"mode":std::format!("{:?}",t.answer.mode),"boot_epoch":t.state.boot,
            "faults":faults,"recovery":t.answer.mode==blue_sailing::Mode::Retrieve,
            "pose":{"v":1,"ms":t.end_ms,"nav":t.nav_ms.unwrap_or(0),"hms":0,"h":null,"p":null,
                "w":shaft[0],"r":shaft[1].map(|r|-r),"l":null},
            "bench":{"output":false,"fault_mask":t.faults,"first_loss":[t.state.first_loss_boot,
                t.state.first_loss_ms],"s1_flags":t.shaft.map(|r|r.map(|a|a.flags)),
                "s1_ms":t.shaft.map(|r|r.map(|a|a.at_ms)),"wind_ms":t.wind.map(|s|s.ms),
                "wind_mps":t.wind.map(|s|s.speed)}}),
    };
    if let Some(id) = t.stop_receipt {
        // Use the existing task identity for priority on the shared radio.
        // Never label the event as an active guidance solution.
        observation.payload["task_id"] = json!(id);
    }
    observation.validate()?;
    Ok(observation)
}
