//! Authority lives outside the request. Re-check every recipient when the
//! short review expires or the user confirms; atomic persistence is a host role.
use super::*;
use crate::library::{Library, Reference};
pub mod counts;

/// A host-hydrated, already access-scoped cut of the vessel journal.
/// Events are oldest first, limited by both acquisition and receipt.
pub struct Vessel {
    pub label: String,
    pub history: Vec<Event>,
    pub ambiguous: bool,
    /// All reports tied across producers at the latest second, including
    /// rows beyond the selected history window, agree on the stop target.
    pub common_stop: bool,
    pub tasks: Vec<Value>,
    pub sequence: u64,
}
/// Trusted inputs. Never deserialize these fields from a fleet request.
pub struct Context {
    pub actor: String,
    pub session: String,
    pub admin: bool,
    pub now: u64,
    pub vessels: BTreeMap<String, Vessel>,
    pub next_id: u64,
}
impl Context {
    pub(super) fn owns(&self, list: &[String]) -> bool {
        list.iter().all(|id| self.vessels.contains_key(id))
    }
    fn binding(&self) -> String {
        blue_edge::sha256(
            json!([
                self.actor,
                self.session,
                self.admin,
                self.vessels.keys().collect::<Vec<_>>()
            ])
            .to_string()
            .as_bytes(),
        )
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Intent {
    op: String,
    id: String,
    targets: Vec<String>,
    command: String,
    args: Value,
    #[serde(default)]
    refs: Vec<Reference>,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    destinations: BTreeMap<String, Destination>,
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
struct Destination {
    lat_deg: f64,
    lon_deg: f64,
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize)]
struct Disk {
    #[serde(flatten)]
    point: Destination,
    radius_m: f64,
}
impl Disk {
    // A point objective occupies its exact endpoint. No undocumented clearance
    // is claimed. A touching boundary is shared water, hence a conflict.
    fn overlaps(self, other: Self) -> bool {
        let (p, q) = (self.point, other.point);
        let delta = (p.lon_deg - q.lon_deg)
            .rem_euclid(360.)
            .min((q.lon_deg - p.lon_deg).rem_euclid(360.));
        if p.lat_deg == q.lat_deg && (delta == 0. || p.lat_deg.abs() == 90.) {
            return true;
        }
        let a = ((p.lat_deg - q.lat_deg).to_radians() / 2.).sin().powi(2)
            + p.lat_deg.to_radians().cos()
                * q.lat_deg.to_radians().cos()
                * (delta.to_radians() / 2.).sin().powi(2);
        let distance = 2. * 6_371_008.8 * a.clamp(0., 1.).sqrt().asin();
        distance <= self.radius_m + other.radius_m
    }
}
impl Intent {
    fn endpoint(&self, id: &str) -> Result<Option<Disk>> {
        if !matches!(self.command.as_str(), "loiter" | "objective") {
            return Ok(None);
        }
        let point = if self.targets.len() > 1 || !self.destinations.is_empty() {
            *self
                .destinations
                .get(id)
                .ok_or("explicit vessel destination required")?
        } else {
            Destination {
                lat_deg: self.args["lat_deg"].as_f64().ok_or("missing latitude")?,
                lon_deg: self.args["lon_deg"].as_f64().ok_or("missing longitude")?,
            }
        };
        require(
            point.lat_deg.abs() <= 90. && point.lon_deg.abs() <= 180.,
            "invalid destination",
        )?;
        Ok(Some(Disk {
            point,
            radius_m: self.args["radius_m"].as_f64().unwrap_or(0.),
        }))
    }
}

#[derive(Clone, Serialize, Deserialize)]
struct Reservation {
    vessel: String,
    task: u64,
    disk: Disk,
    config: String,
    boot: u64,
}
impl Reservation {
    fn resolved(&self, ctx: &Context) -> bool {
        let Some(v) = ctx.vessels.get(&self.vessel) else {
            return false;
        };
        if v.tasks
            .iter()
            .any(|t| t["id"] == self.task && t["state"] == "rejected")
        {
            return true;
        }
        if v.ambiguous {
            return false;
        }
        let Some(e) = v.history.last() else {
            return false;
        };
        let p = &e.payload;
        let Some(id) = p["task_id"].as_u64() else {
            return false;
        };
        if id < self.task || e.config_id != self.config || p["boot_epoch"] != self.boot {
            return false;
        }
        let committed = v.tasks.iter().any(|t| {
            t["id"] == id
                && t["state"] == "applied"
                && t["issued_utc"].as_u64().is_some_and(|s| s <= e.utc_s)
        });
        if !committed {
            return false;
        }
        let state = p["goal_state"].as_str();
        if id == self.task {
            matches!(state, Some("complete" | "rejected" | "hold" | "cancelled"))
        } else {
            matches!(
                state,
                Some(
                    "active" | "transit" | "loiter" | "return" | "complete" | "hold" | "cancelled"
                )
            )
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct Decision {
    vessel_id: String,
    state: String,
    detail: String,
    task_id: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    destination: Option<Disk>,
    #[serde(skip_serializing_if = "Option::is_none")]
    binding: Option<Value>,
}
impl Decision {
    fn rejected(id: &str, message: &str) -> Self {
        Self {
            vessel_id: id.into(),
            state: "rejected".into(),
            detail: message.into(),
            task_id: None,
            binding: None,
            destination: None,
        }
    }
}
#[derive(Debug, Clone, Serialize, Deserialize)]
struct Review {
    actor: String,
    session: String,
    authority: String,
    at: u64,
    expires_utc: u64,
    intent: Intent,
    results: Vec<Decision>,
    completed: Option<u64>,
    invalidated: bool,
}

impl Review {
    fn view(&self) -> Value {
        let mut copy = json!(self.intent);
        copy.as_object_mut().unwrap().remove("op");
        copy["actor"] = json!(self.actor);
        copy["issued_utc"] = json!(self.at);
        copy["expires_utc"] = json!(self.expires_utc);
        copy["results"] = json!(self.results);
        copy["confirmed"] = json!(self.completed.is_some());
        copy
    }
}

#[derive(Default, Clone, Serialize, Deserialize)]
pub struct Station {
    library: Library,
    replay: BTreeSet<String>,
    reviews: BTreeMap<String, Review>,
    #[serde(default)]
    reservations: Vec<Reservation>,
}

pub(super) use blue_edge::admission::fresh;

fn bind(ctx: &Context, id: &str, action: &str) -> Result<Value> {
    let v = ctx.vessels.get(id).ok_or("not assigned")?;
    let stop = matches!(action, "hold" | "abort");
    require(
        !v.ambiguous || stop && v.common_stop,
        "ambiguous control status",
    )?;
    let e = v.history.last().ok_or("no status")?;
    blue_edge::admission::check_status(ctx.now, id, e, action)?;
    for task in &v.tasks {
        let m = &task["metadata"];
        if matches!(task["state"].as_str(), Some("queued" | "received"))
            && m["authority_epoch"] == e.payload["boot_epoch"]
            && m["config_id"] == e.config_id
        {
            if m["command"] == "abort" {
                require(action == "abort", "Abort awaiting receipt")?;
            } else if m["command"] == "mode" && m["args"]["mode"] == "hold" {
                require(stop, "Hold awaiting receipt")?;
            }
        }
    }
    if stop {
        return Ok(
            json!({"config_id":e.config_id, "authority_epoch":e.payload["boot_epoch"],
            "last_seq":v.sequence}),
        );
    }
    Ok(blue_edge::status_binding(e, v.sequence))
}

fn bind_intent(ctx: &Context, id: &str, intent: &Intent) -> Result<Value> {
    let binding = bind(ctx, id, &intent.command)?;
    let status = ctx.vessels[id].history.last().ok_or("no status")?;
    blue_edge::admission::check_mission_deadline(ctx.now, status, &intent.args)?;
    Ok(binding)
}

/// A null reason allows a review, never dispatch or execution. The host has
/// already applied the principal's vessel scope. Endpoint and object checks
/// belong to the subsequent review of a concrete intent.
fn blocked(ctx: &Context, id: &str, replay: bool) -> Value {
    let reason = |action| {
        if replay {
            Some("return to live and review again".to_string())
        } else {
            bind(ctx, id, action).err()
        }
    };
    json!({"motion":reason("survey"),"heading":reason("heading"),"loiter":reason("loiter"),
           "return":reason("return"),"stop":reason("hold"),"abort":reason("abort")})
}

/// Only an explicit stop can use the legacy short-deadline endpoint. As with
/// fleet review, its boot, vessel and sequence come from station records.
pub fn check_stop(ctx: &Context, t: &Task) -> Result<()> {
    require(t.is_stop(), "movement requires a fleet review")?;
    let action = if t.metadata["command"] == "abort" {
        "abort"
    } else {
        "hold"
    };
    let b = bind(ctx, &t.vessel_id, action)?;
    let seq = b["last_seq"]
        .as_u64()
        .and_then(|n| n.checked_add(1))
        .ok_or("command sequence exhausted")?;
    require(
        t.metadata["authority_epoch"] == b["authority_epoch"]
            && t.metadata["config_id"] == b["config_id"]
            && t.metadata["seq"] == seq,
        "wrong stop identity or sequence",
    )
}

fn command(intent: &Intent, binding: &Value, id: u64, vessel_id: &str, now: u64) -> Result<Task> {
    let (cmd, mut args) = match intent.command.as_str() {
        "return" | "hold" | "survey" => {
            require(
                intent.args == json!({}),
                "mode takes no additional arguments",
            )?;
            ("mode", json!({"mode":intent.command}))
        }
        "steer" | "loiter" | "objective" | "heading" | "abort" => {
            (intent.command.as_str(), intent.args.clone())
        }
        _ => return Err("unsupported command".into()),
    };
    if let Some(d) = intent.endpoint(vessel_id)? {
        require(args.is_object(), "command arguments required")?;
        args["lat_deg"] = json!(d.point.lat_deg);
        args["lon_deg"] = json!(d.point.lon_deg);
    }
    let seq = binding["last_seq"]
        .as_u64()
        .unwrap_or_default()
        .checked_add(1)
        .ok_or("command sequence exhausted")?;
    let mut t = Task {
        id,
        kind: "command".into(),
        vessel_id: vessel_id.into(),
        issued_utc: now,
        expires_utc: now + 25,
        sha256: String::new(),
        signature: String::new(),
        metadata: json!({"config_id":binding["config_id"],"authority_epoch":binding["authority_epoch"],"seq":seq,"command":cmd,"args":args}),
    };
    if !t.is_stop() {
        t.metadata["status_binding_sha256"] = json!(blue_edge::binding_digest(binding));
    }
    t.validate()?;
    Ok(t)
}

/// Snapshot cursor and maximum status samples. Hosts must apply the same cut
/// to receipt and acquisition UTC; a later delivery is invisible in replay.
pub fn window(request: &Value, now: u64) -> Result<(u64, usize)> {
    let mut at = now;
    let mut limit = 1;
    if request["op"] == "snapshot" {
        if let Some(value) = request.get("at") {
            at = value
                .as_u64()
                .filter(|t| *t <= now)
                .ok_or("invalid replay cursor")?;
        }
        limit = match request.get("limit") {
            Some(n) => n
                .as_u64()
                .filter(|n| (1..=600).contains(n))
                .ok_or("invalid history limit")? as usize,
            None => 90,
        };
    }
    Ok((at, limit))
}

impl Station {
    /// A stop interrupts only this recipient, including across operator
    /// sessions. Preserve completed reviews and unaffected fleet members.
    pub fn interrupt(&mut self, t: &Task) {
        if !t.is_stop() {
            return;
        }
        for review in self
            .reviews
            .values_mut()
            .filter(|r| r.completed.is_none() && r.intent.command != "abort")
        {
            for result in &mut review.results {
                if result.vessel_id == t.vessel_id && result.state == "ready" {
                    result.state = "superseded".into();
                    result.detail = format!("superseded by stop #{}", t.id);
                }
            }
        }
    }

    pub fn replaying(&self, session: &str) -> bool {
        self.replay.contains(session)
    }
    fn available(&self, id: &str, d: Disk) -> Result<()> {
        require(
            !self
                .reservations
                .iter()
                .any(|r| r.vessel != id && d.overlaps(r.disk)),
            "destination conflicts with an outstanding assignment",
        )
    }

    /// Process one indivisible operator action. The host stores the mutated
    /// station alongside all returned tasks, or rolls everything back.
    pub fn execute(&mut self, ctx: &Context, req: &Value) -> Result<(Value, Vec<Task>)> {
        require(
            !ctx.actor.is_empty()
                && !ctx.session.is_empty()
                && ctx.now > 0
                && ctx.now <= i64::MAX as u64 - 60,
            "invalid session",
        )?;
        let op = req["op"].as_str().ok_or("operation required")?;
        if op == "snapshot" {
            let (at, _) = window(req, ctx.now)?;
            let replay = req.get("at").is_some();
            if replay {
                self.replay.insert(ctx.session.clone());
                for r in self
                    .reviews
                    .values_mut()
                    .filter(|r| r.session == ctx.session && r.completed.is_none())
                {
                    r.invalidated = true;
                }
            } else {
                self.replay.remove(&ctx.session);
            }
            let (objects, revisions) = self.library.enumerate(ctx, at);
            let vessels:Vec<_>=ctx.vessels.iter().map(|(id,v)|json!({"id":id,"label":v.label,"history":v.history,"status":v.history.last().filter(|_|!v.ambiguous),"sequence":v.sequence,"tasks":v.tasks,"blocked":blocked(ctx,id,replay)})).collect();
            let reviews: Vec<_> = self
                .reviews
                .values()
                .filter(|r| {
                    r.at <= at
                        && !r.invalidated
                        && ctx.owns(&r.intent.targets)
                        && (r.completed.is_some_and(|t| t <= at)
                            || (!replay && r.session == ctx.session && r.expires_utc > at))
                })
                .map(Review::view)
                .collect();
            return Ok((
                json!({"now":ctx.now,"at":at,"replay":replay,"vessels":vessels,"objects":objects,"revisions":revisions,"reviews":reviews}),
                vec![],
            ));
        }
        require(
            !self.replaying(&ctx.session),
            "return to live and review again",
        )?;
        if op == "preflight" {
            return Ok((crate::preflight::assess(ctx, req), vec![]));
        }
        self.reservations.retain(|r| !r.resolved(ctx));
        match op {
            "save" => Ok((self.library.save(ctx, &req["object"])?, vec![])),
            "review" => {
                let q: Intent = read(req)?;
                require(
                    valid_id(&q.id)
                        && (1..=12).contains(&q.targets.len())
                        && q.targets.iter().all(|s| valid_id(s))
                        && q.targets.iter().collect::<BTreeSet<_>>().len() == q.targets.len(),
                    "invalid request identity or targets",
                )?;
                require(
                    q.destinations.keys().all(|id| q.targets.contains(id))
                        && (q.destinations.is_empty()
                            || matches!(q.command.as_str(), "loiter" | "objective")),
                    "unexpected destinations",
                )?;
                if let Some(prev) = self.studies.get(&q.id) {
                    require(
                        prev.session == ctx.session
                            && prev.authority == ctx.binding()
                            && prev.intent == q
                            && !prev.invalidated,
                        "review identity conflict",
                    )?;
                    return Ok((prev.view(), vec![]));
                }
                let mut results = vec![];
                for id in &q.targets {
                    let binding = bind_intent(ctx, id, &q).and_then(|b| {
                        self.library
                            .check(ctx, &q.refs, std::slice::from_ref(id), false)?;
                        let destination = q.endpoint(id)?;
                        if let Some(d) = destination {
                            self.available(id, d)?;
                        }
                        command(&q, &b, ctx.next_id, id, ctx.now)?;
                        Ok((b, destination))
                    });
                    match binding {
                        Ok((b, destination)) => results.push(Decision {
                            vessel_id: id.clone(),
                            state: "ready".into(),
                            detail: "subject to vessel checks".into(),
                            task_id: None,
                            binding: Some(b),
                            destination,
                        }),
                        Err(reason) => results.push(Decision::rejected(id, &reason)),
                    }
                }
                let requested: Vec<_> = results
                    .iter()
                    .filter_map(|r| r.destination.map(|d| (r.vessel_id.clone(), d)))
                    .collect();
                for r in &mut results {
                    if r.destination.is_some_and(|d| {
                        requested
                            .iter()
                            .any(|(id, d2)| *id != r.vessel_id && d.overlaps(*d2))
                    }) {
                        r.state = "rejected".into();
                        r.detail = "coincident endpoints or overlapping loiter areas".into();
                    }
                }
                let review = Review {
                    actor: ctx.actor.clone(),
                    session: ctx.session.clone(),
                    authority: ctx.binding(),
                    at: ctx.now,
                    expires_utc: ctx.now + 25,
                    intent: q,
                    results,
                    completed: None,
                    invalidated: false,
                };
                let value = review.view();
                self.studies.insert(review.intent.id.clone(), review);
                Ok((value, vec![]))
            }
            "confirm" => {
                require(
                    req.as_object().is_some_and(|o| o.len() == 2),
                    "confirm binds the exact reviewed request",
                )?;
                let id = req["id"].as_str().ok_or("missing review identity")?;
                let previous = self.studies.get(id).ok_or("review required")?;
                require(
                    previous.session == ctx.session
                        && previous.authority == ctx.binding()
                        && !previous.invalidated,
                    "invalidated review or session",
                )?;
                if previous.completed.is_some() {
                    return Ok((previous.view(), vec![]));
                }
                require(
                    ctx.now >= previous.at && ctx.now < previous.expires_utc,
                    "review expired",
                )?;
                let mut review = previous.clone();
                let mut tasks = vec![];
                for result in &mut review.results {
                    if result.state != "ready" {
                        continue;
                    }
                    let target = &result.vessel_id;
                    let ready = bind_intent(ctx, target, &review.intent).and_then(|b| {
                        require(
                            result.binding.as_ref() == Some(&b),
                            "recipient, chart, or command changed",
                        )?;
                        if let Some(d) = result.destination {
                            self.available(target, d)?;
                        }
                        self.library.check(
                            ctx,
                            &review.intent.refs,
                            std::slice::from_ref(target),
                            false,
                        )?;
                        command(
                            &review.intent,
                            &b,
                            ctx.next_id + tasks.len() as u64,
                            target,
                            ctx.now,
                        )
                    });
                    match ready {
                        Ok(t) => {
                            if let Some(disk) = result.destination {
                                self.reservations.push(Reservation {
                                    vessel: target.clone(),
                                    task: t.id,
                                    disk,
                                    config: t.metadata["config_id"].as_str().unwrap().into(),
                                    boot: t.metadata["authority_epoch"].as_u64().unwrap(),
                                });
                            }
                            result.state = "queued".into();
                            result.task_id = Some(t.id);
                            result.detail = "awaiting vessel receipt".into();
                            tasks.push(t);
                        }
                        Err(e) => *result = Decision::rejected(target, &e),
                    }
                }
                review.completed = Some(ctx.now);
                let view = review.view();
                self.studies.insert(id.into(), review);
                for task in &tasks {
                    self.interrupt(task);
                }
                Ok((view, tasks))
            }
            _ => Err("unknown fleet operation".into()),
        }
    }
}
