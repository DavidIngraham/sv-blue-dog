//! Optional transverse-wing trim and short-horizon survey guidance.
//! No access to simulated forces, sample credit, or future weather.
use crate::{angle, guidance::Intent, Belief, Mode, Output};
use libm::{cosf, hypotf, sinf};

#[derive(Clone, Copy, Debug)]
#[cfg_attr(feature = "host", derive(serde::Deserialize, serde::Serialize))]
#[cfg_attr(feature = "host", serde(rename_all = "camelCase", deny_unknown_fields))]
pub struct SurveySettings {
    #[cfg_attr(
        feature = "host",
        serde(default, skip_serializing_if = "Option::is_none")
    )]
    pub beat: Option<Beat>,
    pub mission: bool,
    #[cfg_attr(feature = "host", serde(default))]
    pub keep_run_trim: bool,
    #[cfg_attr(feature = "host", serde(default))]
    pub beat_ease_rad: f32,
    #[cfg_attr(feature = "host", serde(default))]
    pub approach: bool,
    #[cfg_attr(feature = "host", serde(default))]
    pub home: bool,
    /// Matched trials can isolate the neutral command without changing guidance.
    #[cfg_attr(feature = "host", serde(default))]
    pub suppress_assist: bool,
    #[cfg_attr(feature = "host", serde(default))]
    pub endpoint_ease_rad: f32,
    pub heel_target_rad: f32,
    pub min_progress_mps: f32,
    pub heading_offset_rad: f32,
    pub unload_rad: f32,
    pub cell_m: f32,
    pub tilt_rad: f32,
    pub settle_ms: u64,
    pub period_ms: u64,
}

impl SurveySettings {
    pub fn valid(&self) -> bool {
        self.beat.is_none_or(|p| p.valid())
            && (!self.home || self.approach)
            && (!self.approach
                || (self.beat_ease_rad > 0. && (0.1..=0.35).contains(&self.endpoint_ease_rad)))
            && (0.02..self.tilt_rad).contains(&self.heel_target_rad)
            && (0.04..=0.3).contains(&self.tilt_rad)
            && (0.1..=1.).contains(&self.min_progress_mps)
            && (0.01..=0.25).contains(&self.heading_offset_rad)
            && (0.05..=0.4).contains(&self.unload_rad)
            && (0.0..=0.4).contains(&self.beat_ease_rad)
            && (1.0..=100.).contains(&self.cell_m)
            && (100..=10000).contains(&self.settle_ms)
            && (100..=60000).contains(&self.period_ms)
    }
}

/// Optional upwind trim trial. Angles are shaft radians and times are ms except lead_s.
#[derive(Clone, Copy, Debug)]
#[cfg_attr(
    feature = "host",
    derive(serde::Deserialize, serde::Serialize),
    serde(rename_all = "camelCase", deny_unknown_fields)
)]
pub struct Beat {
    #[cfg_attr(feature = "host", serde(default))]
    pub motion_a: f32,
    pub relief_rad: f32,
    pub lead_s: f32,
    pub stroke_rad: f32,
    pub hold_ms: u64,
    pub cycle_ms: u64,
    pub release_m: f32,
    pub tack: bool,
    pub sample: bool,
}
impl Beat {
    fn valid(self) -> bool {
        (self.motion_a == 0. || (0.1..=0.45).contains(&self.motion_a))
            && (0.05..=0.4).contains(&self.relief_rad)
            && (0.0..=0.6).contains(&self.lead_s)
            && (0.04..=0.2).contains(&self.stroke_rad)
            && (1000..=20000).contains(&self.hold_ms)
            && self.cycle_ms > self.hold_ms
            && self.cycle_ms <= 60000
            && (10.0..=1000.).contains(&self.release_m)
    }
    fn clear(self, s: &crate::Packet, t: u64) -> bool {
        s.valid == 1
            && s.count <= 2
            && crate::timely_scan(s, t)
            && s.data
                .chunks_exact(4)
                .take(s.count as usize)
                .all(|v| v[0] >= self.release_m && cosf(v[1]) * v[2] + sinf(v[1]) * v[3] > 0.)
    }
}

#[derive(Default)]
pub(crate) struct Maneuver {
    since: Option<u64>,
    last: Option<u64>,
    tack: Option<u64>,
    entry: f32,
}
impl Maneuver {
    /// Shape the requested position, never the measured position or progress timer.
    /// Avoidance, boundaries, manual steering and recovery always preempt this state.
    pub fn apply(
        &mut self,
        p: SurveySettings,
        b: &Belief,
        o: &mut Output,
        scan: Option<&crate::Packet>,
        turn: Option<u64>,
        goal: &Intent,
    ) {
        let Some(q) = p.beat else { return };
        let t = o.issued;
        if !b.nav_valid
            || b.heave_m(t).is_none()
            || b.wind_from.abs() > 1.15
            || b.apparent_speed_mps < 0.5
            || !matches!(o.mode, Mode::Sail | Mode::Tack)
            || !scan.is_some_and(|s| s.valid == 1 && crate::timely_scan(s, t))
        {
            *self = Self::default();
            return;
        }
        if self.last.and_then(|x| x.checked_add(100)) != Some(t) {
            *self = Self::default();
        }
        self.last = Some(t);
        if o.mode == Mode::Tack {
            self.since = None;
            if self.tack != turn {
                self.entry = b.sail;
            }
            self.tack = turn;
        }
        if q.tack
            && self
                .tack
                .is_some_and(|start| t >= start && t - start < 8000)
        {
            let elapsed = t - self.tack.unwrap();
            // Lead the reversal through neutral while the bow crosses the wind.
            // Bound tracking error against the encoder. A jam still sees sustained demand.
            let target = if elapsed < 500 {
                self.entry.signum() * (self.entry.abs() - q.relief_rad).max(0.)
            } else if b.apparent.abs() < 0.50 && b.rate.abs() > 0.15 {
                0.
            } else {
                o.sail
            };
            o.sail = b.sail + (target - b.sail).clamp(-q.stroke_rad, q.stroke_rad);
            o.sail = o.sail.clamp(-1.57, 1.57);
            return;
        }
        if !q.sample
            || p.home
            || o.mode != Mode::Sail
            || !scan.is_some_and(|s| q.clear(s, t))
            || b.apparent.abs() < 0.45
            || b.rate.abs() > 0.24
            || angle(b.yaw - o.heading).abs() > 0.28
        {
            self.since = None;
            return;
        }
        let along = b.vx * cosf(b.yaw) + b.vy * sinf(b.yaw);
        // Reserve the approach to the next tack for rebuilding steerage.
        let left = goal.end - b.x;
        let outbound = b.vy * b.y >= 0.;
        if left < p.cell_m
            || outbound
                && b.y.abs() + (q.hold_ms as f32 * 0.001 + 4.) * b.vy.abs() >= goal.corridor - 1.
        {
            self.since = None;
            return;
        }
        if self.since.is_some_and(|s| t - s >= q.cycle_ms) {
            self.since = None
        }
        if self.since.is_none()
            && along >= p.min_progress_mps
            && t % p.period_ms == 100 % p.period_ms
        {
            self.since = Some(t);
        }
        if self.since.is_some_and(|s| t - s < q.hold_ms) && along > 0.55 * p.min_progress_mps {
            let a = angle(b.apparent - q.lead_s * b.rate);
            o.sail =
                (a - a.signum() * (core::f32::consts::FRAC_PI_2 - q.relief_rad)).clamp(-1.57, 1.57);
        }
    }
}

#[derive(Default)]
pub(crate) struct Survey {
    last: Option<u64>,
    last_height: Option<u64>,
    ease: f32,
    side: f32,
    quiet_since: Option<u64>,
    cell: Option<u32>,
    observed: bool,
    bias: f32,
    burst: Option<u64>,
}

impl Survey {
    /// Estimate whether the current section still needs a steady pass.
    /// A local estimate is neither lab confirmation nor scientific credit.
    pub fn guide(
        &mut self,
        p: SurveySettings,
        b: &Belief,
        g: &Intent,
        o: &mut Output,
        clear: bool,
    ) {
        let now = o.issued;
        if !clear || p.home
            // Use the estimated true wind relative to the transect.
            // Keep adaptive trim on runs even while sailing off the line.
            || (p.keep_run_trim && b.wind_from.abs() > 2.35)
            || o.mode != Mode::Sail
            || !b.nav_valid
            || b.heave_m(now).is_none()
            || self.last_height.is_some_and(|t| b.heave_at_ms <= t)
            || b.apparent_speed_mps < 0.5
            || b.apparent.abs() < 0.45
            || b.rate.abs() > 0.25
            || angle(o.heading - b.yaw).abs() > 0.32
            || b.y.abs() >= g.corridor
        {
            *self = Self::default();
            return;
        }
        if self.last.is_none_or(|t| t.checked_add(100) != Some(now)) {
            *self = Self::default();
        }
        self.last = Some(now);
        self.last_height = Some(b.heave_at_ms);
        let cell = (b.x.max(0.) / p.cell_m) as u32;
        if self.cell != Some(cell) {
            self.burst = None;
            self.observed = false;
            self.cell = Some(cell);
        }
        let tilt = hypotf(b.roll, b.pitch);
        if tilt <= p.tilt_rad && b.x >= 0. && b.x <= g.end {
            let start = *self.quiet_since.get_or_insert(now);
            if now % p.period_ms == 0 && now - start >= p.settle_ms {
                self.observed = true;
            }
        } else {
            self.quiet_since = None;
        }
        // Start settling before entry if the next scheduled check is in
        // the next section. Release once the estimated opportunity passes.
        let wait = (p.period_ms - now % p.period_ms) as f32 * 0.001;
        let next = ((cell + 1) as f32 * p.cell_m).min(g.end);
        let approach = b.x + b.vx.max(0.) * (wait + p.settle_ms as f32 * 0.001) >= next;
        let survey = p.mission && (!self.observed || approach);
        // On a beat, speed along the tack can support a short coast even
        // when progress along the survey line is small. Restore drive on
        // success, loss of steerage, or expiry, then allow time to accelerate.
        if p.beat_ease_rad > 0. && b.wind_from.abs() <= 1.15 && (p.approach || g.end - b.x > 5.) {
            let along = b.vx * cosf(b.yaw) + b.vy * sinf(b.yaw);
            // Hold one steady trim through the short approach windows.
            // Start before the last boundary to absorb the settling delay.
            let last = (libm::ceilf(g.end / p.cell_m) - 1.) * p.cell_m;
            if p.approach && (b.x < p.cell_m || b.x >= last - 0.6) && b.y.abs() < g.corridor - 1. {
                let need = !self.observed || (b.x >= last - 0.6 && b.x < last);
                if need
                    && along >= 0.8 * p.min_progress_mps
                    && self.burst.is_none_or(|t| now - t >= 3 * p.period_ms)
                {
                    self.burst = Some(now);
                }
                if need
                    && along > 0.55 * p.min_progress_mps
                    && self.burst.is_some_and(|t| now - t < 2 * p.period_ms)
                {
                    o.sail = b.apparent.signum() * p.endpoint_ease_rad;
                }
                return;
            }
            // Build speed before the next tack, including the shorter
            // approach tacks near the end of the line.
            if b.y * b.vy > 0. && b.y.abs() > (g.corridor - 5.).min((g.end - b.x).max(3.)) {
                self.burst = None;
                // Retain the ordinary heel limiter under load before a tack.
                o.sail = b.apparent.signum()
                    * ((hypotf(b.roll, b.pitch) - p.heel_target_rad) * 0.6).clamp(0., 0.14);
                return;
            }
            if !self.observed
                && along >= p.min_progress_mps
                && self.burst.is_none_or(|t| now - t >= 4 * p.period_ms)
            {
                self.burst = Some(now);
            }
            if !self.observed
                && self.burst.is_some_and(|t| now - t < 2 * p.period_ms)
                && along > 0.72 * p.min_progress_mps
            {
                o.sail = b.apparent.signum() * p.beat_ease_rad;
            }
            return;
        }
        // Retain steerage. Rebuild trim after a tack or low forward progress.
        let authority =
            ((b.vx - 0.45 * p.min_progress_mps) / (0.55 * p.min_progress_mps)).clamp(0., 1.);
        let target = p.heel_target_rad * if survey { 0.8 } else { 1. };
        let change = (tilt - target).clamp(-0.06, 0.08);
        self.ease = (self.ease + 0.077 * change).clamp(0., p.unload_rad);
        self.ease = self.ease.min(authority * p.unload_rad);
        if b.apparent.abs() < 2.6 || self.side == 0. {
            self.side = b.apparent.signum();
        }
        // On a run preserve one edge across the stern wrap. Rotate away
        // from broadside instead of alternating between physical stops.
        let multiplier = if b.apparent.abs() > 2.6 { 3.5 } else { 1. };
        let ease = (self.ease + 0.42 * change).clamp(0., p.unload_rad) * authority;
        o.sail = (o.sail + self.side * ease * multiplier).clamp(-1.57, 1.57);
        if !p.mission {
            return;
        }
        // Compare pack energy per projected opportunity in equivalent
        // seconds at common hotel + mean drive power. Charge one extra
        // second per radian of course change as a trial steering penalty.
        let mut best = f32::INFINITY;
        let mut choice = 0.;
        let horizon = wait + p.settle_ms as f32 * 0.001 + 2.;
        let speed = hypotf(b.vx, b.vy);
        let quiet = self.quiet_since.map_or(0, |t| now - t);
        let ready = p.settle_ms.saturating_sub(quiet) as f32 * 0.001;
        let period = p.period_ms as f32 * 0.001;
        if survey && next > b.x && authority > 0. {
            for turn in [0., -p.heading_offset_rad, p.heading_offset_rad] {
                let h = angle(o.heading + turn);
                let wind = angle(h - b.wind_from);
                if wind.abs() < crate::guidance::UPWIND_CLOSE
                    || wind * angle(o.heading - b.wind_from) < 0.
                {
                    continue;
                }
                let vx = b.vx + speed * (cosf(h) - cosf(b.yaw));
                let y = b.y + horizon * (b.vy + speed * (sinf(h) - sinf(b.yaw)));
                if y.abs() >= g.corridor || vx < p.min_progress_mps * 0.5 {
                    continue;
                }
                let exit = (next - b.x) / vx;
                let steering = (turn - self.bias).abs() + angle(h - b.yaw).abs();
                let first = if ready + steering <= wait {
                    wait
                } else {
                    wait + period
                };
                // Value a distinct cell once. When no course can catch
                // this check, keep progressing towards the following cell.
                let opportunity = if !self.observed && first < exit {
                    1.
                } else {
                    0.
                };
                let score = (exit + p.cell_m / vx + steering + 0.15 * y.abs()) / (1. + opportunity);
                if score < best {
                    best = score;
                    choice = turn;
                }
            }
        }
        self.bias += (choice - self.bias).clamp(-0.015, 0.015);
        let relative = angle(o.heading + self.bias - b.wind_from);
        if best.is_finite()
            && relative.abs() >= crate::guidance::UPWIND_CLOSE
            && relative * angle(o.heading - b.wind_from) > 0.
        {
            o.heading = angle(o.heading + self.bias);
        } else {
            self.bias = 0.;
        }
    }
}

#[test]
fn survey_requires_fresh_opening_tracks() {
    let q = Beat {
        motion_a: 0.32,
        relief_rad: 0.135,
        lead_s: 0.28,
        stroke_rad: 0.2,
        hold_ms: 4000,
        cycle_ms: 12000,
        release_m: 25.,
        tack: true,
        sample: true,
    };
    let mut s = crate::Packet {
        valid: 1,
        count: 1,
        data: [25., 0., 1., 0., 32., 0., -1., 0.],
        ..Default::default()
    };
    assert!(q.valid() && q.clear(&s, 999));
    assert!(!q.clear(&s, 1000));
    s.count = 2;
    assert!(!q.clear(&s, 0));
    s.count = 0;
    s.valid = 0;
    assert!(!q.clear(&s, 0));
    assert!(!Beat {
        cycle_ms: 4000,
        ..q
    }
    .valid());
}

#[test]
fn settling_and_trim_reset() {
    let p = SurveySettings {
        beat: None,
        suppress_assist: false,
        approach: false,
        home: false,
        endpoint_ease_rad: 0.,
        mission: true,
        keep_run_trim: false,
        beat_ease_rad: 0.,
        heel_target_rad: 0.1,
        min_progress_mps: 0.35,
        heading_offset_rad: 0.14,
        unload_rad: 0.28,
        cell_m: 10.,
        tilt_rad: 0.15,
        settle_ms: 1000,
        period_ms: 2000,
    };
    assert!(p.valid());
    assert!(!SurveySettings {
        heel_target_rad: p.tilt_rad,
        ..p
    }
    .valid());
    let mut b = Belief {
        nav_valid: true,
        heave_valid: true,
        apparent_speed_mps: 4.,
        apparent: 1.,
        wind_from: 1.8,
        vx: 1.,
        roll: 0.15,
        ..Default::default()
    };
    let g = Intent {
        end: 55.,
        corridor: 12.,
        limit: 0.,
        reserve: 0.,
    };
    let mut state = Survey::default();
    let step = |s: &mut Survey, b: &mut Belief, t, clear| {
        b.heave_at_ms = t;
        let mut o = Output {
            issued: t,
            heading: b.yaw,
            mode: Mode::Sail,
            ..Default::default()
        };
        s.guide(p, b, &g, &mut o, clear);
        o
    };
    for t in (1000..2000).step_by(100) {
        assert!(step(&mut state, &mut b, t, true).sail > 0.);
        assert!(!state.observed);
    }
    step(&mut state, &mut b, 2000, true);
    assert!(state.observed);
    b.x = 10.;
    b.yaw = 0.2;
    b.vy = 0.2;
    b.apparent = -1.;
    let o = step(&mut state, &mut b, 2100, true);
    assert!(o.sail < 0. && !state.observed);
    assert!((o.heading - 0.185).abs() < 1e-5);
    let mut stale = Output {
        issued: 2200,
        mode: Mode::Sail,
        ..Default::default()
    };
    state.guide(p, &b, &g, &mut stale, true);
    assert!(state.last.is_none() && state.quiet_since.is_none());
    b.vx = 0.;
    assert_eq!(step(&mut state, &mut b, 2300, true).sail, 0.);
    b.vx = 1.;
    assert_eq!(step(&mut state, &mut b, 2400, false).sail, 0.);
    assert!(state.last.is_none());
    b.rate = 0.26;
    assert_eq!(step(&mut state, &mut b, 2500, true).sail, 0.);
    b.rate = 0.;
    b.wind_from = -2.8;
    b.heave_at_ms = 2600;
    let mut run = Output {
        issued: 2600,
        mode: Mode::Sail,
        ..Default::default()
    };
    state.guide(
        SurveySettings {
            keep_run_trim: true,
            ..p
        },
        &b,
        &g,
        &mut run,
        true,
    );
    assert!(state.last.is_none() && run.sail == 0.);
    let pilot = SurveySettings {
        approach: true,
        endpoint_ease_rad: 0.255,
        beat_ease_rad: 0.245,
        ..p
    };
    b.wind_from = 0.;
    b.yaw = 0.77;
    b.roll = 0.25;
    for x in [1., 50.] {
        state = Survey::default();
        b.x = x;
        for t in (3000..=4000).step_by(100) {
            b.heave_at_ms = t;
            b.roll = 0.1;
            let mut o = Output {
                mode: Mode::Sail,
                issued: t,
                heading: b.yaw,
                ..Default::default()
            };
            state.guide(pilot, &b, &g, &mut o, true);
            assert_eq!(o.sail, if t == 4000 { 0. } else { -0.255 });
        }
    }
    let mut home = Output {
        mode: Mode::Sail,
        issued: 4100,
        heading: b.yaw,
        ..Default::default()
    };
    b.heave_at_ms = 4100;
    state.guide(
        SurveySettings {
            home: true,
            ..pilot
        },
        &b,
        &g,
        &mut home,
        true,
    );
    assert!(state.last.is_none() && home.sail == 0.);
}
