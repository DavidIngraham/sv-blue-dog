//! One bounded dry grant. No packet from an external producer may forge
//! WIND, drive health or STATUS. Only checked node evidence makes them.
use super::*;
use blue_sailing::{
    Controller, Fault, GNSS, HealthReason, IMU, MAG, MAX_AGE, Output, Packet, Platform, Record,
    SCAN, STATUS, WIND, drive_report, execute_chart,
    guidance::{Intent, line},
};
use bus::{AXES, Reading, Ticket, Wire};
use state::{Journal, Store};

/// Explicit simulation of BlueDogScience::AdmitSortie at each segment.
/// Finite energy bounds are in Wh, independent of hypothetical generation.
#[derive(Clone, Copy, Default)]
pub struct Review {
    pub boot: u32,
    pub sequence: u32,
    pub reviewed_reach: bool,
    pub non_ais_watch: bool,
    pub recovery_ready: bool,
    pub healthy: bool,
    pub operator_ready: bool,
    pub finite_bound: bool,
    pub usable_wh: f32,
    pub next_wh: f32,
    pub return_wh: f32,
    pub captured_ms: u64,
}
impl Review {
    pub fn valid(self, now: u64, reserve: f32) -> bool {
        let q = self;
        q.reviewed_reach
            && q.non_ais_watch
            && q.recovery_ready
            && q.healthy
            && q.operator_ready
            && q.finite_bound
            && now
                .checked_sub(q.captured_ms)
                .is_some_and(|n| n <= MAX_AGE[STATUS])
            && [q.usable_wh, q.next_wh, q.return_wh, reserve]
                .into_iter()
                .all(f32::is_finite)
            && q.next_wh >= 0.
            && q.return_wh >= 0.
            && reserve > 0.
            && f64::from(q.usable_wh)
                > f64::from(q.next_wh) + f64::from(q.return_wh) + f64::from(reserve)
    }
}

/// Only explicitly authorized **stop** indications cross this boundary.
/// There is intentionally no steering command, motor release or OTA action.
#[derive(Clone, Copy, Debug)]
pub struct Stop {
    pub id: u64,
    pub boot: u32,
    pub completed_ms: u64,
}

/// Local condition samples at one VC1 grant. The bench tests supply a
/// separate traffic watch. A solitary N1 heartbeat is never an empty watch.
pub struct Inputs<'a> {
    pub navigation: &'a [Packet],
    pub air: Option<sensors::Wind<'a>>,
    pub ais: Option<sensors::Report<'a>>,
    pub feedback: [Option<Wire>; 2],
    pub review: Review,
    pub conditions: power::Conditions,
    pub water: Option<bool>,
    pub challenge: Option<power::Challenge>,
    pub stop: Option<Stop>,
}

/// Acquisition and controller output are kept separate. None is an explicit
/// gap, never a synthetic zero. Requests are inhibited diagnostic frames.
#[derive(Clone, Copy, Debug)]
pub struct Trace {
    pub state: state::State,
    pub sequence: u32,
    pub start_ms: u64,
    pub end_ms: u64,
    pub packets: u8,
    pub faults: u32,
    pub shaft: [Option<Reading>; 2],
    pub wind: Option<blue_sailing::sonic::Solution>,
    pub heave_m: Option<f32>,
    pub nav_ms: Option<u64>,
    pub answer: Output,
    pub requests: Option<[Wire; 2]>,
    pub stop_receipt: Option<u64>,
}

struct Due<'a, F> {
    start: u64,
    stop: &'a F,
    called: core::cell::Cell<bool>,
    after_control: core::cell::Cell<u64>,
    delivered: usize,
    inbox: [Packet; 32],
    size: usize,
}
impl<F: Fn() -> u64> Platform for Due<'_, F> {
    fn now_ms(&self) -> u64 {
        if self.called.replace(true) {
            let t = (self.stop)();
            self.after_control.set(t);
            t
        } else {
            self.start
        }
    }
    fn receive(&mut self) -> Option<Packet> {
        let p = self.inbox[..self.size].get(self.delivered)?;
        self.delivered += 1;
        Some(*p)
    }
    // The actual dispatch step is a pure diagnostic. No authority escapes.
    fn dispatch(&mut self, _: Output, _: Record) {}
}
impl<F> Due<'_, F> {
    fn push(&mut self, p: Packet) {
        self.inbox[self.size] = p;
        self.size += 1;
    }
}

pub struct Bench<S> {
    engine: Controller,
    record: Journal<S>,
    expected: Option<Ticket>,
    supply: power::Supply,
    lease: power::Lease,
    air: sensors::WindRx,
    ais: sensors::AisRx,
    prior: [Option<(u32, u64)>; 6],
    last_ms: Option<u64>,
    required: Option<route::Binding>,
    sequence: u32,
    reports: u32,
    faults: u32,
}

impl<S: Store> Bench<S> {
    /// Synthetic harness independent of chart work. A regional session must
    /// pass its original binding here. It cannot subsequently drop the map.
    pub fn new(
        journal: Journal<S>,
        intent: Intent,
        mount: blue_sailing::sonic::Mount,
        required: Option<route::Binding>,
    ) -> Self {
        let state = journal.state();
        let mut engine = Controller::new(
            state.boot,
            (state.faults == 0).then(Record::default),
            intent,
            line,
        )
        .with_crescent()
        .with_drive_health();
        engine.inputs.sonic.mount = Some(mount);
        let mut faults = state.faults;
        if !intent.end.is_finite()
            || required.is_some_and(|b| !b.matches(state.boot, intent.end))
            || !intent.corridor.is_finite()
            || intent.corridor <= 0.
            || !intent.limit.is_finite()
            || intent.limit <= intent.corridor
            || !journal.healthy()
        {
            faults |= AUTHORITY
        }
        Self {
            engine,
            record: journal,
            expected: None,
            supply: power::Supply::default(),
            lease: power::Lease::new(state.boot),
            air: Default::default(),
            ais: Default::default(),
            prior: [None; 6],
            last_ms: None,
            required,
            sequence: 0,
            reports: 0,
            faults,
        }
    }
    pub fn into_store(self) -> S {
        self.record.into_store()
    }
    pub fn identity(&self) -> state::Identity {
        self.record.state().identity
    }
    /// Always-inhibited grant after cold boot without an installed reader.
    /// Do not synthesize good fixes, loaded PS1 checks or watched traffic.
    /// Diagnostic reports keep their own sequence while actuator requests
    /// remain disabled. The first loss stays durable across restarts.
    pub fn without_chart(&mut self, stop: Option<Stop>, clock: impl Fn() -> u64) -> Trace {
        self.fault(ROUTE, clock());
        self.step(
            Inputs {
                navigation: &[],
                air: None,
                ais: None,
                feedback: [None; 2],
                review: Review::default(),
                conditions: power::Conditions::default(),
                water: None,
                challenge: None,
                stop,
            },
            None,
            clock,
        )
    }
    pub fn request_power(&mut self, now: u64, b: power::Bank) -> Option<power::Challenge> {
        let qualified = self.supply.sample(now, b, &mut self.record);
        if !qualified && self.sequence != 0 {
            // A rail drop between grants must not disappear if the rail
            // has recovered by the next call to step().
            self.fault(POWER, now);
        }
        qualified.then(|| self.lease.challenge(now)).flatten()
    }
    pub fn probe(&mut self, now: u64) -> Option<[Wire; 2]> {
        if self.sequence != 0 || self.faults != 0 || !self.supply.qualified(now) {
            return None;
        }
        self.issue(now, now.checked_add(150)?, None)
    }
    fn issue(&mut self, at: u64, expires: u64, proposed: Option<[f32; 2]>) -> Option<[Wire; 2]> {
        let state = self.record.state();
        let ticket = Ticket {
            identity: state.identity,
            boot: state.boot,
            sequence: self.sequence.checked_add(1)?,
            issued_ms: at,
            expires_ms: expires,
        };
        let [wing, helm] = [0, 1].map(|i| ticket.request(AXES[i], proposed.map(|a| a[i])));
        let pair = [wing?, helm?];
        self.sequence = ticket.sequence;
        self.expected = Some(ticket);
        Some(pair)
    }
    fn fault(&mut self, mask: u32, at: u64) {
        self.faults |= mask;
        if self.record.latch(self.faults, at).is_err() {
            self.faults |= STORAGE
        }
        self.engine.inhibit(if mask & DEADLINE != 0 {
            Fault::Deadline
        } else if mask & (HELM | WING) != 0 {
            Fault::Servo
        } else {
            Fault::Safety
        });
    }

    /// Execute a single 100 ms grant. The clock is read at entry, after
    /// computation and immediately before dispatch. Receiver delays, packet
    /// parsing and the controller are inside this budget. No drain loops.
    pub fn step(
        &mut self,
        i: Inputs<'_>,
        chart: Option<(&mut route::Mounted<'_>, u64)>,
        clock: impl Fn() -> u64,
    ) -> Trace {
        let now = clock();
        let state = self.record.state();
        let mut bad = self.faults;
        let mut due = Due {
            start: now,
            stop: &clock,
            called: core::cell::Cell::new(false),
            after_control: core::cell::Cell::new(now),
            delivered: 0,
            inbox: [Packet::default(); 32],
            size: 0,
        };
        if self.last_ms.is_some_and(|t| now <= t || now - t > 150) || now.checked_add(150).is_none()
        {
            bad |= DEADLINE
        }
        let pending = self.expected.take();
        let serial = self.sequence;
        if serial == 0
            || i.review.boot != state.boot
            || i.review.sequence != serial
            || !i.review.valid(now, self.engine.goal.reserve)
            || !i.challenge.is_some_and(|ticket| {
                self.lease
                    .accept(ticket, serial, true, i.conditions.exclusive_owner, now)
            })
        {
            bad |= AUTHORITY;
        }
        if !i
            .conditions
            .dry_eligible(&self.supply, &mut self.lease, now)
        {
            bad |= POWER
        }
        if i.water != Some(false) {
            bad |= FLOOD
        }
        let stop = i
            .stop
            .filter(|s| s.boot == state.boot && s.id != 0 && s.completed_ms <= now);
        if stop.is_some() {
            bad |= EXTERNAL_STOP
        }
        if let Some(r) = i.ais {
            match self.ais.receive(r, state.boot, now) {
                Ok(None) => (),
                // Unassociated vessel returns need fusion. They cannot be
                // converted to a traffic clearance by this bench.
                Ok(Some(_)) => bad |= WATCH,
                Err(_) => bad |= RADIO,
            }
        }
        if !self.ais.live(now) {
            bad |= RADIO
        }
        if i.navigation.len() > 29 {
            bad |= SENSOR
        }
        for &p in i.navigation.iter().take(29) {
            let k = p.channel as usize;
            if !matches!(k, GNSS | IMU | MAG | SCAN)
                || p.version != 2
                || p.epoch != state.boot
                || p.valid != 1
                || p.sequence == 0
                || p.received > now
                || p.capture > p.received
                || now - p.capture > MAX_AGE[k]
                || self.prior[k].is_some_and(|(n, t)| p.sequence <= n || p.capture <= t)
                || !p.data.iter().all(|x| x.is_finite())
                || (k != SCAN && p.count != 0)
            {
                bad |= SENSOR;
                continue;
            }
            self.prior[k] = Some((p.sequence, p.capture));
            due.push(p);
        }
        let shaft = [0, 1].map(|j| pending?.feedback(AXES[j], i.feedback[j].as_ref()?, now));
        for (m, entry) in [WING, HELM].into_iter().zip(shaft) {
            if entry.is_none_or(|x| x.flags != 0 || x.shaft_rad.is_none()) {
                bad |= m
            }
        }
        if let [Some(a), Some(b)] = shaft {
            let synchronous = a.at_ms == b.at_ms && a.at_ms == i.review.captured_ms;
            if !synchronous {
                bad |= WING | HELM
            }
            let flags = a.flags | b.flags;
            let reason = if flags & bus::THERMAL != 0 {
                HealthReason::Thermal
            } else if flags & bus::STALL != 0 {
                HealthReason::Stall
            } else {
                HealthReason::None
            };
            if a.at_ms.checked_add(blue_sailing::HEALTH_DELAY_MS).is_none() {
                bad |= DEADLINE;
            } else if (synchronous && flags == 0) || reason != HealthReason::None {
                let mut health = drive_report(a.at_ms, state.boot, serial, reason);
                health.received = now;
                due.push(health);
            }
            if let (Some(wing), Some(helm)) = (a.shaft_rad, b.shaft_rad) {
                let mut p = Packet {
                    channel: STATUS as u8,
                    capture: a.at_ms,
                    received: now,
                    epoch: state.boot,
                    sequence: serial,
                    valid: u8::from(synchronous && flags == 0),
                    version: 2,
                    ..Default::default()
                };
                p.data[..4].copy_from_slice(&[
                    i.review.usable_wh,
                    wing,
                    helm,
                    if bad == 0 { 1. } else { 0. },
                ]);
                due.push(p)
            }
        }
        if let Some(w) = i.air {
            match self.air.decode(w, state.boot, now) {
                Some(p) => due.push(p),
                None => bad |= AIR,
            }
        }
        let mut geo = match (self.required, chart) {
            (Some(binding), Some((m, utc))) => m.grant(binding, state.boot, now, utc),
            (None, None) => None,
            _ => {
                bad |= ROUTE;
                None
            }
        };
        if self.required.is_some() && geo.is_none() {
            bad |= ROUTE
        }
        if bad != 0 {
            self.fault(bad, now)
        }
        let rejected = self.engine.inputs.sonic.rejected;
        let mut answer = execute_chart(
            &mut self.engine,
            &mut due,
            geo.as_mut().map(|(n, m)| (&mut **n, &*m)),
        );
        let end = clock();
        if due.after_control.get() < now
            || end < due.after_control.get()
            || end.checked_sub(now).is_none_or(|d| d >= 100)
            || self.engine.record.abort == Fault::Deadline
        {
            bad |= DEADLINE
        }
        if !self.record.healthy() {
            bad |= STORAGE
        }
        if !self.engine.inputs.fresh(WIND, end) || self.engine.inputs.sonic.rejected != rejected {
            bad |= AIR
        }
        if !self.ais.live(end) {
            bad |= RADIO
        }
        if !self.engine.inputs.fresh(SCAN, end) {
            bad |= WATCH
        }
        if !self.engine.inputs.all(end) {
            bad |= SENSOR
        }
        if self.engine.record.lost || self.engine.record.abort != Fault::None {
            bad |= CONTROL
        }
        if !i
            .conditions
            .dry_eligible(&self.supply, &mut self.lease, end)
        {
            bad |= POWER
        }
        if !i.review.valid(end, self.engine.goal.reserve) {
            bad |= AUTHORITY
        }
        if self.reports == u32::MAX {
            bad |= STORAGE
        } else {
            self.reports += 1
        }
        if bad != 0 {
            self.fault(bad, now)
        }
        let requests = if self.faults == 0 && !self.engine.record.finished && end < answer.expires {
            let proposal = answer
                .enabled(end, state.boot)
                .then_some([answer.sail, answer.rudder]);
            let next = self.issue(answer.issued, answer.expires, proposal);
            if next.is_none() {
                self.fault(HELM | WING, end)
            }
            next
        } else {
            None
        };
        let state = self.record.state();
        self.last_ms = Some(end);
        let estimate = self.engine.inputs.at(end);
        let wind = self.engine.inputs.sonic.solution.filter(|_| bad & AIR == 0);
        if self.faults != 0 {
            answer = Output {
                issued: now,
                expires: now,
                epoch: state.boot,
                fault: self.engine.record.abort,
                mode: blue_sailing::Mode::Retrieve,
                ..Output::default()
            };
        }
        let stop_receipt = stop
            .filter(|s| {
                self.record.healthy()
                    && self.faults & DEADLINE == 0
                    && end.checked_sub(s.completed_ms).is_some_and(|d| d <= 1000)
            })
            .map(|s| s.id);
        Trace {
            state,
            sequence: self.reports,
            start_ms: now,
            end_ms: end,
            packets: due.delivered as u8,
            faults: self.faults,
            shaft,
            wind,
            nav_ms: estimate.nav_valid.then_some(estimate.nav_at_ms),
            heave_m: estimate.heave_m(end),
            answer,
            requests,
            stop_receipt,
        }
    }
}
