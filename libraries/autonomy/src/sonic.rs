//! W1G experimental packet decoder. Units are m/s, radians and capture ms.
//! No access to the simulator state. A configured V2 WIND packet carries
//! four signed edge velocities, reciprocal sum spread (us) and peak lag (us).
use crate::{angle, unit, Belief, Packet};
use core::f32::consts::{FRAC_1_SQRT_2 as K, PI};
use libm::{atan2f, cosf, hypotf, sinf};

/// Trilinear in yaw sector, elevation and speed (low Mach scaling).
pub fn paths(yaw: f32, elevation: f32) -> [f32; 8] {
    let u = angle(yaw) * 6. / PI + 12.;
    let i = (u as usize) % 12;
    let j = (i + 1) % 12;
    let a = u - u as usize as f32;
    let b = (elevation.abs() * 9. / PI).min(1.);
    let offset = if elevation < 0. { 12 } else { 24 };
    core::array::from_fn(|k| {
        let row = |n: usize| crate::head_table::HEAD[n][k];
        (1. - b) * ((1. - a) * row(i) + a * row(j))
            + b * ((1. - a) * row(i + offset) + a * row(j + offset))
    })
}
fn mean(v: [f32; 4]) -> [f32; 2] {
    let a = (v[0] + v[1]) * 0.5 * K;
    let b = (v[2] + v[3]) * 0.5 * K;
    [a + b, b - a]
}
fn rotate(x: f32, y: f32, a: f32) -> [f32; 2] {
    let (c, s) = unit(a);
    [x * c - y * s, x * s + y * c]
}
#[derive(Default, Copy, Clone)]
pub struct Mount {
    pub arm: [f32; 3],
    pub rig: [f32; 3],
    pub neutral: f32,
    pub shear: f32,
    pub motion: bool,
    pub calibrate: bool,
    pub gust_mps: f32,
    pub trim: f32,
    pub depower: bool,
}
/// SC-01-PV2-960 bench allocation, relative to loaded CG. Checked against
/// the model-bound native trial by the installation regression.
pub const SPAN960: Mount = Mount {
    arm: [0.15483429, 0., 1.2828933],
    rig: [0.15483429, 0., 0.7263933],
    neutral: PI / 2.,
    shear: 1.0656703,
    motion: true,
    calibrate: true,
    gust_mps: 9.,
    trim: 0.1,
    depower: true,
};
#[derive(Copy, Clone, Default)]
struct Pose {
    t: u64,
    angles: [f32; 3],
    rate: [f32; 3],
    vel: [f32; 3],
}
#[derive(Clone, Copy, Default, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Solution {
    pub ms: u64,
    pub wind_from: f32,
    pub speed: f32,
    pub apparent: f32,
    pub apparent_speed: f32,
    pub gust: f32,
    pub confidence: f32,
    pub incidence: f32,
    pub disagreement: f32,
    pub encoder: f32,
}
/// Virtual fleet profile. Direct packets keep the independent receiver clock.
#[derive(Clone, Copy, Debug)]
#[cfg_attr(
    feature = "host",
    derive(serde::Serialize, serde::Deserialize),
    serde(deny_unknown_fields, rename_all = "camelCase")
)]
pub struct Integrity {
    pub heel_persistence_ms: u64,
    pub wind_expiry_ms: u64,
}
impl Integrity {
    pub fn valid(self) -> bool {
        (300..=crate::MAX_AGE[crate::WIND]).contains(&self.heel_persistence_ms)
            && (crate::MAX_AGE[crate::WIND]..=2000).contains(&self.wind_expiry_ms)
    }
}

/// Air at the moving wing, in FLU. The only absolute wind source is the
/// original direct solve. A load indication is ordinal, never a new sample.
#[derive(Clone, Copy, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Load {
    pub capture_ms: u64,
    pub pose_ms: u64,
    pub rig_from_rad: f32,
    pub rig_speed_mps: f32,
    pub normal_mps: f32,
    pub head_elevation_rad: f32,
    pub roll_rate_rad_s: f32,
    pub tilt_clear: bool,
    pub high: bool,
    pub coasting: bool,
}

#[derive(Default)]
pub struct Estimator {
    #[cfg(feature = "host")]
    pub source: crate::stability::Source,
    #[cfg(feature = "host")]
    pub alternate_ms: Option<u64>,
    pub integrity: Option<Integrity>,
    pub load: Option<Load>,
    heel_since: Option<(u64, f32)>,
    coherent: bool,
    pub mount: Option<Mount>,
    pub solution: Option<Solution>,
    poses: [Option<Pose>; 6],
    enc: [Option<(u64, f32)>; 3],
    pub rejected: u32,
    pub accepted: u32,
    /// Host-only comparison on the same measured pose and shaft feedback.
    /// Empty outside the explicit experimental numerical sortie.
    #[cfg(feature = "host")]
    pub preventive: Option<(f32, f32)>,
}
fn cross(w: [f32; 3], r: [f32; 3]) -> [f32; 3] {
    [
        w[1] * r[2] - w[2] * r[1],
        w[2] * r[0] - w[0] * r[2],
        w[0] * r[1] - w[1] * r[0],
    ]
}

// Convert body rates to Euler rates for the ZYX attitude used by the
// estimator. The caller has already checked the current pitch domain.
fn tilt_projection(b: &Belief) -> (f32, bool) {
    let (cr, sr) = unit(b.roll);
    let (cp, sp) = unit(b.pitch);
    let [p, q, r] = b.body_rate;
    let roll_rate = p + (sr * q + cr * r) * sp / cp;
    let pitch_rate = cr * q - sr * r;
    let dt = crate::LEASE_MS as f32 * 0.001;
    let clear = (b.roll + dt * roll_rate).abs() <= crate::MAX_ROLL_RAD
        && (b.pitch + dt * pitch_rate).abs() <= crate::MAX_PITCH_RAD;
    (roll_rate, clear)
}

impl Estimator {
    pub fn pose(&mut self, b: &Belief) {
        if self.mount.is_none() || !b.nav_valid {
            return;
        }
        self.poses.rotate_right(1);
        self.poses[0] = Some(Pose {
            t: b.nav_at_ms,
            angles: [b.yaw, b.pitch, b.roll],
            vel: [b.vx, b.vy, b.vz],
            rate: b.body_rate,
        });
    }
    pub fn status(&mut self, t: u64, angle: f32) {
        if self.mount.is_some() {
            self.enc.rotate_right(1);
            self.enc[0] = Some((t, angle));
        }
    }
    pub fn observe(&mut self, p: &Packet) -> Option<Solution> {
        #[cfg(feature = "host")]
        let s = {
            use crate::stability::Source;
            // Alternate sensor packets exist only inside the numerical trial.
            let (primary, alternate) = match (self.source, p.count) {
                (Source::Diverse, 5) => {
                    let mut head = *p;
                    head.count = 4;
                    (self.solve(&head), true)
                }
                (Source::Reference, 3) | (Source::Diverse, 2) => (None, true),
                (Source::Reference, _) => (None, false),
                _ => (self.solve(p), false),
            };
            primary.or_else(|| {
                let x = alternate.then(|| self.alternate(p))??;
                self.alternate_ms = Some(x.ms);
                Some(x)
            })
        };
        #[cfg(not(feature = "host"))]
        let s = self.solve(p);
        if let Some(x) = s {
            self.coherent = self.solution.is_some_and(|last| {
                x.ms - last.ms <= crate::MAX_AGE[crate::WIND]
                    && angle(x.wind_from - last.wind_from).abs() <= PI / 9.
            });
            self.solution = Some(x);
            self.accepted += 1;
        } else {
            self.rejected += 1;
        }
        s
    }
    /// Fixed body axes at the rig. Recover Earth horizontal wind from
    /// delayed measurements using the capture pose, never the current pose.
    #[cfg(feature = "host")]
    fn alternate(&self, p: &Packet) -> Option<Solution> {
        if p.valid != 1
            || p.channel as usize != crate::WIND
            || p.version != 2
            || p.received.checked_sub(p.capture)? > crate::MAX_AGE[crate::WIND]
            || self.solution.is_some_and(|s| p.capture <= s.ms)
        {
            return None;
        }
        let m = self.mount?;
        let pose = self
            .poses
            .iter()
            .flatten()
            .find(|x| x.t <= p.capture && p.capture - x.t <= 55)?;
        let [yaw, pitch, roll] = pose.angles;
        let (cp, sp) = unit(pitch);
        let (cr, sr) = unit(roll);
        let [vx, vy, vz] = pose.vel;
        let [gx, gy] = rotate(vx, vy, -yaw);
        let [a, b, c] = cross(pose.rate, m.rig);
        let k = if p.count == 5 { 6 } else { 0 };
        let (u, v) = (p.data[k], p.data[k + 1]);
        let mag = hypotf(u, v);
        if !(0.15..=32.).contains(&mag) || cp * cr < 0.25 {
            return None;
        }
        let (x, y) = (u + a, v + b);
        let z = if p.count == 3 {
            p.data[2] + c
        } else {
            (-vz + sp * x - cp * sr * y) / (cp * cr)
        };
        let wx = cp * x + sp * (sr * y + cr * z) + gx;
        let wy = cr * y - sr * z + gy;
        let speed = hypotf(wx, wy);
        if !speed.is_finite() || speed > 30. {
            return None;
        }
        let &(t, encoder) = self.enc.iter().flatten().find(|(t, _)| *t <= p.capture)?;
        if p.capture - t > 200 {
            return None;
        }
        let gust = self.solution.map_or(speed, |s| {
            speed.max(s.gust * libm::expf(-0.0005 * (p.capture - s.ms) as f32))
        });
        Some(Solution {
            ms: p.capture,
            wind_from: angle(yaw + atan2f(-wy, -wx)),
            speed,
            apparent: atan2f(-v, -u),
            apparent_speed: mag,
            gust,
            confidence: if p.count == 3 { 1. } else { cp * cr },
            incidence: atan2f(z - c, mag),
            disagreement: 0.,
            encoder,
        })
    }
    fn solve(&self, p: &Packet) -> Option<Solution> {
        let m = self.mount?;
        let v = p.data;
        if p.valid != 1
            || p.version != 2
            || p.channel as usize != crate::WIND
            || p.received < p.capture
            || p.received - p.capture > crate::MAX_AGE[crate::WIND]
            || self.solution.is_some_and(|x| x.ms >= p.capture)
            || p.count != 4
            || !(0.0..=0.28).contains(&v[4])
            || !(0.0..=11.).contains(&v[5])
            || v[..4].iter().any(|x| !x.is_finite() || x.abs() > 32.)
        {
            return None;
        }
        let pose = self
            .poses
            .iter()
            .flatten()
            .find(|x| x.t <= p.capture && p.capture - x.t <= 55)?;
        let mut history = self.enc.iter().flatten().filter(|(t, _)| *t <= p.capture);
        let &(t, shaft) = history.next()?;
        if p.capture - t > 100 {
            return None;
        }
        let rate = history
            .next()
            .filter(|(k, _)| *k < t && t - k <= 200)
            .map_or(0., |(k, s)| {
                ((shaft - s) * 1000. / (t - k) as f32).clamp(-2., 2.)
            });
        let encoder = shaft + rate * ((p.capture - t) as f32 * 0.001 + 0.0045);
        let mount = m.neutral + encoder;
        let [yaw, pitch, roll] = pose.angles;
        let (cp, sp) = unit(pitch);
        let (cr, sr) = unit(roll);
        if cp * cr < 0.65 {
            return None;
        }
        let [vx, vy, vz] = pose.vel;
        let [gx, gy] = rotate(vx, vy, -yaw);
        let spin = cross(pose.rate, m.arm);
        let rig = cross(pose.rate, m.rig);
        let mut pairs = [v[0], v[1], v[2], v[3]];
        // Transport the four pair midpoints to the centre of the 3 ms shot train.
        let [a0, b0] = mean(pairs);
        for (k, dt) in [-0.003, 0.003, 0., 0.].into_iter().enumerate() {
            let phase = rate * dt;
            let [a1, b1] = rotate(a0, b0, -phase);
            pairs[k] -= K * ((a1 - a0) + if k < 2 { b0 - b1 } else { b1 - b0 });
        }
        let [x, y] = mean(pairs);
        if hypotf(x, y) > 22. || hypotf(x, y) < 0.15 {
            return None;
        }
        let mut a = atan2f(y, x);
        let mut speed = hypotf(x, y);
        let mut el = 0.;
        let mut mismatch = (pairs[0] - pairs[1]).abs().max((pairs[2] - pairs[3]).abs());
        let mut body = rotate(x, y, mount);
        let mut gust = 0.;
        if m.motion {
            for _ in 0..if m.calibrate { 5 } else { 1 } {
                let bx = body[0] + spin[0];
                let by = body[1] + spin[1];
                let bz = (-vz + sp * bx - cp * sr * by) / (cp * cr);
                el = atan2f(bz - spin[2], hypotf(body[0], body[1]));
                if m.calibrate {
                    let f = paths(a, el);
                    let [u, w] = mean([f[0], f[1], f[2], f[3]]);
                    a = angle(a + 0.8 * angle(atan2f(y, x) - atan2f(w, u)));
                    speed = hypotf(x, y) / hypotf(u, w).max(0.4);
                    body = rotate(speed * cosf(el), 0., a + mount);
                }
            }
            if m.calibrate {
                if el.abs() > PI / 9. {
                    return None;
                }
                let f = paths(a, el);
                mismatch = (pairs[0] - pairs[1] - speed * (f[0] - f[1]))
                    .abs()
                    .max((pairs[2] - pairs[3] - speed * (f[2] - f[3])).abs());
            }
        }
        if mismatch > 0.4 {
            return None;
        }
        let mut hx = body[0];
        let mut hy = body[1];
        if m.motion {
            let bx = hx + spin[0];
            let by = hy + spin[1];
            let bz = (-vz + sp * bx - cp * sr * by) / (cp * cr);
            hx = cp * bx + sp * (sr * by + cr * bz);
            hy = cr * by - sr * bz;
        }
        let factor = if m.motion { m.shear } else { 1. };
        let wx = (hx + gx) / factor;
        let wy = (hy + gy) / factor;
        let speed = hypotf(wx, wy);
        if speed > 30. || !speed.is_finite() {
            return None;
        }
        if m.motion {
            body = [
                cp * (wx - gx) + sp * vz,
                sp * sr * (wx - gx) + cr * (wy - gy) - cp * sr * vz,
            ];
            body[0] -= rig[0];
            body[1] -= rig[1];
        }
        if let Some(old) = self.solution {
            gust = old.gust * libm::expf(-(p.capture.saturating_sub(old.ms) as f32) * 0.0005);
        }
        Some(Solution {
            ms: p.capture,
            wind_from: angle(yaw + atan2f(-wy, -wx)),
            speed,
            apparent: atan2f(-body[1], -body[0]),
            apparent_speed: hypotf(body[0], body[1]),
            gust: gust.max(speed),
            confidence: (1.
                - 0.5 * mismatch / 0.4
                - 0.25 * el.abs() / (PI / 9.)
                - 0.1 * rate.abs())
            .clamp(0., 1.),
            incidence: el,
            disagreement: mismatch,
            encoder,
        })
    }
    pub fn fast(&self, now: u64) -> bool {
        self.solution.zip(self.mount).is_none_or(|(s, m)| {
            now.saturating_sub(s.ms) > 800
                || s.confidence < 0.6
                || s.gust > m.gust_mps
                || self.poses[0].is_some_and(|p| p.rate.iter().any(|w| w.abs() > 0.25))
        })
    }
    /// Body velocity of the air relative to a point on the moving rig.
    /// Rotate horizontal ENU wind minus ground velocity into FLU, then
    /// subtract the rotational velocity of the point about the CG.
    pub(crate) fn air(s: Solution, b: &Belief, lever: [f32; 3], shear: f32) -> [f32; 3] {
        let (c, d) = unit(s.wind_from);
        let [x, y] = rotate(
            -s.speed * shear * c - b.vx,
            -s.speed * shear * d - b.vy,
            -b.yaw,
        );
        let (cp, sp) = unit(b.pitch);
        let (cr, sr) = unit(b.roll);
        let spin = cross(b.body_rate, lever);
        let z = sp * x - cp * b.vz;
        [
            cp * x + sp * b.vz - spin[0],
            cr * y + sr * z - spin[1],
            cr * z - sr * y - spin[2],
        ]
    }

    fn rig_from(s: Solution, m: Mount, b: &Belief) -> Option<f32> {
        let [u, v, _] = Self::air(s, b, m.rig, 1.);
        (hypotf(u, v) >= 0.15 && u.is_finite() && v.is_finite()).then(|| atan2f(-v, -u))
    }

    /// Update only from a current attitude, achieved shaft and accepted wind.
    /// No inverse heel-to-speed calibration exists. Require a persistent
    /// same-side excursion and substantial flow across the wing before
    /// interpreting heel as support for the recent gust. Never integrate a
    /// repeated pose or acquire the condition after direct cadence is lost.
    pub(crate) fn assess(&mut self, now: u64, b: &Belief, eligible: bool) {
        let old = self.load.take();
        let (Some(cfg), Some(m), Some(s)) = (self.integrity, self.mount, self.solution) else {
            self.heel_since = None;
            return;
        };
        let consecutive = old.is_some_and(|p| {
            b.nav_at_ms
                .checked_sub(p.pose_ms)
                .is_some_and(|dt| (1..=150).contains(&dt))
        });
        if !consecutive {
            self.heel_since = None;
        }
        if !eligible
            || !cfg.valid()
            || !m.motion
            || !m.calibrate
            || !m.depower
            || !b.nav_valid
            || b.outside_tilt()
            || !now.checked_sub(b.nav_at_ms).is_some_and(|age| age <= 150)
            || !now
                .checked_sub(s.ms)
                .is_some_and(|age| age <= cfg.wind_expiry_ms)
            || !self.enc[0].is_some_and(|(t, _)| now.checked_sub(t).is_some_and(|age| age <= 150))
            || !b.sail.is_finite()
            || b.sail.abs() > PI / 2. + 0.05
        {
            self.heel_since = None;
            return;
        }
        let [x, y, _] = Self::air(s, b, m.rig, 1.);
        let [a, d, z] = Self::air(s, b, m.arm, m.shear);
        let speed = hypotf(x, y);
        if !speed.is_finite() || speed < 0.15 || !s.speed.is_finite() {
            self.heel_since = None;
            return;
        }
        let from = atan2f(-y, -x);
        let normal = speed * sinf(from - m.neutral - b.sail).abs();
        let elevation = atan2f(z, hypotf(a, d));
        if !normal.is_finite() || !elevation.is_finite() {
            return;
        }
        let (roll_rate, tilt_clear) = tilt_projection(b);
        let side = b.roll.signum();
        let direct = now - s.ms <= crate::MAX_AGE[crate::WIND];
        // Require exposure when the excursion begins. A successful feather
        // removes pressure before the hull rolls upright. Do not mistake
        // that reduction in normal flow for an end to the gust.
        if b.roll.abs() < PI / 9.
            || side * (b.roll + crate::LEASE_MS as f32 * 0.001 * roll_rate) < PI / 9.
            || s.speed < m.gust_mps
            || !self.coherent
            || self.heel_since.is_some_and(|(_, sign)| sign != side)
        {
            self.heel_since = None;
        } else if direct && normal >= speed * 0.5 {
            self.heel_since.get_or_insert((b.nav_at_ms, side));
        }
        let high = self
            .heel_since
            .is_some_and(|(start, _)| b.nav_at_ms - start >= cfg.heel_persistence_ms)
            && (direct || old.is_some_and(|p| p.high && p.capture_ms == s.ms));
        self.load = Some(Load {
            capture_ms: s.ms,
            pose_ms: b.nav_at_ms,
            rig_from_rad: from,
            rig_speed_mps: speed,
            normal_mps: normal,
            head_elevation_rad: elevation,
            roll_rate_rad_s: roll_rate,
            tilt_clear,
            high,
            coasting: false,
        });
    }

    /// Keep the gust response inside the measured shaft's half-turn.
    pub fn ease(&self, now: u64, b: &Belief, cmd: f32) -> Option<f32> {
        let m = self.mount?;
        let s = self.solution?;
        #[cfg(feature = "host")]
        let early = self.preventive.is_some_and(|(heel, lead)| {
            b.roll.abs().max((b.roll + lead * b.body_rate[0]).abs()) >= heel
        });
        #[cfg(not(feature = "host"))]
        let early = false;
        if !m.depower
            || now.checked_sub(s.ms)? > crate::MAX_AGE[crate::WIND]
            || !early && s.gust < m.gust_mps && b.roll.abs() < 0.28
        {
            return None;
        }
        // Only transport with a pose from within one command lease.
        let transported = if m.motion
            && b.nav_valid
            && s.gust >= m.gust_mps
            && now.checked_sub(b.nav_at_ms)? <= 150
        {
            self.load
                .filter(|p| p.pose_ms == b.nav_at_ms && p.capture_ms == s.ms)
                .map(|p| p.rig_from_rad)
                .or_else(|| Self::rig_from(s, m, b))
        } else {
            None
        };
        let moving = transported.is_some();
        let from = transported.unwrap_or(b.apparent);
        // An aft gust does not require a stop-to-stop sweep. A transverse
        // wing can keep the pressure force on the hull centreline. Add a
        // small port component for positive (starboard-down) roll.
        if moving
            && !early
            && from.abs() > 2.5
            && b.sail.abs() < PI / 4.
            && (m.neutral - PI / 2.).abs() < 0.01
        {
            return Some((0.2 * b.roll + 0.06 * b.body_rate[0]).clamp(-m.trim, m.trim));
        }
        let target = angle(from - m.neutral);
        let target = if target > PI / 2. {
            target - PI
        } else if target < -PI / 2. {
            target + PI
        } else {
            target
        };
        // Crossing the stern can move an equivalent feather line by pi.
        // Stay at the closer stop if its error fits the trim allowance.
        if moving
            && target * b.sail < 0.
            && b.sail.abs() > PI / 4.
            && PI / 2. - target.abs() <= m.trim
        {
            return Some(1.57 * b.sail.signum());
        }
        let rising = moving && (b.roll + 0.15 * b.body_rate[0]).abs() > 0.35;
        let limit = if early || rising || b.roll.abs() > 0.35 || s.confidence < 0.5 {
            0.
        } else {
            m.trim
        };
        Some((target + (cmd - target).clamp(-limit, limit)).clamp(-1.57, 1.57))
    }
}

#[cfg(test)]
mod integrity_tests {
    use super::*;

    fn fixture() -> Estimator {
        Estimator {
            mount: Some(SPAN960),
            integrity: Some(Integrity {
                heel_persistence_ms: 300,
                wind_expiry_ms: 2000,
            }),
            solution: Some(Solution {
                speed: 10.,
                wind_from: PI,
                gust: 10.,
                ..Default::default()
            }),
            coherent: true,
            ..Default::default()
        }
    }
    fn sample(e: &mut Estimator, ms: u64, heel: f32, shaft: f32) -> Load {
        let b = Belief {
            nav_at_ms: ms,
            nav_valid: true,
            roll: heel,
            sail: shaft,
            ..Default::default()
        };
        e.status(ms, shaft);
        e.assess(ms, &b, true);
        e.load.unwrap()
    }
    #[test]
    #[cfg(feature = "host")]
    fn virtual_rig_packet_requires_trial_capture_pose_and_new_time() {
        let mut e = fixture();
        let mut packet = Packet {
            channel: crate::WIND as u8,
            version: 2,
            valid: 1,
            count: 3,
            capture: 400,
            received: 500,
            ..Default::default()
        };
        packet.data[0] = 9.;
        let b = Belief {
            vx: 1.,
            nav_valid: true,
            nav_at_ms: 400,
            ..Default::default()
        };
        e.pose(&b);
        e.status(400, 0.);
        assert!(e.observe(&packet).is_none());
        e.source = crate::stability::Source::Reference;
        let x = e.observe(&packet).unwrap();
        assert_eq!(x.ms, 400);
        assert_eq!(x.apparent_speed, 9.);
        assert_eq!(x.speed, 10.);
        assert!(e.observe(&packet).is_none());
        packet.capture = 600;
        packet.received = 700;
        assert!(e.observe(&packet).is_none());
        e.pose(&Belief {
            nav_at_ms: 600,
            ..b
        });
        e.status(600, 0.);
        e.source = crate::stability::Source::Diverse;
        packet.count = 2;
        packet.valid = 0;
        assert!(e.observe(&packet).is_none());
        packet.valid = 1;
        assert_eq!(e.observe(&packet).unwrap().ms, 600);
        packet.count = 5;
        packet.capture = 800;
        packet.received = 900;
        packet.data[6] = 8.;
        packet.data[4] = 1.;
        e.pose(&Belief {
            nav_at_ms: 800,
            ..b
        });
        e.status(800, 0.);
        assert_eq!(e.observe(&packet).unwrap().speed, 9.);
        assert_eq!(e.alternate_ms, Some(800));
    }

    #[test]
    fn load_needs_exposure_strong_wind_and_distinct_same_side_poses() {
        let mut e = fixture();
        for t in [0, 100, 200, 300, 400] {
            assert!(!sample(&mut e, t, 0.45, PI / 2.).high);
        }
        for t in [500, 600, 700] {
            assert!(!sample(&mut e, t, 0.45, 0.).high);
        }
        assert!(!sample(&mut e, 800, -0.45, 0.).high);
        assert!(!sample(&mut e, 800, -0.45, 0.).high);
        assert!(!sample(&mut e, 900, -0.45, 0.).high);
        assert!(!sample(&mut e, 1000, -0.45, 0.).high);
        assert!(!sample(&mut e, 1100, -0.45, 0.).high);
        for (speed, coherent) in [(3., true), (11., false)] {
            let mut e = fixture();
            e.coherent = coherent;
            e.solution.as_mut().unwrap().speed = speed;
            for t in (0..=1000).step_by(100) {
                assert!(!sample(&mut e, t, 0.6, 0.).high);
            }
        }
    }
    #[test]
    fn confirmed_excursion_survives_feathering_but_never_refreshes_wind() {
        for sign in [-1., 1.] {
            let mut e = fixture();
            for t in (0..=2000).step_by(100) {
                let p = sample(&mut e, t, sign * 0.46, if t < 300 { 0. } else { PI / 2. });
                assert_eq!(p.high, t >= 300);
                assert_eq!(p.capture_ms, 0);
                assert_eq!(e.solution.unwrap().ms, 0);
                assert!(!p.coasting);
                assert!((p.rig_speed_mps - 10.).abs() < 1e-4);
                if t > 1000 {
                    assert_eq!(e.ease(t, &Belief::default(), 0.), None);
                }
            }
            let b = Belief {
                nav_at_ms: 2001,
                nav_valid: true,
                ..Default::default()
            };
            e.assess(2001, &b, true);
            assert!(e.load.is_none());
        }
    }
    #[test]
    fn invalid_inputs_and_restarts_remove_support() {
        let mut e = fixture();
        for t in (0..=400).step_by(100) {
            sample(&mut e, t, 0.5, 0.);
        }
        assert!(e.load.unwrap().high);
        let mut b = Belief {
            nav_valid: true,
            nav_at_ms: 500,
            roll: 0.5,
            ..Default::default()
        };
        e.assess(500, &b, false);
        assert!(e.load.is_none());
        assert!(!sample(&mut e, 600, 0.5, 0.).high);
        b.nav_at_ms = 800;
        e.assess(800, &b, true);
        assert!(e.load.is_none()); // shaft stale
        e.status(800, 0.);
        b.roll = 1.2;
        e.assess(800, &b, true);
        assert!(e.load.is_none());
        let mut cold = Estimator {
            integrity: e.integrity,
            mount: e.mount,
            ..Default::default()
        };
        b.roll = 0.55;
        cold.status(800, 0.);
        cold.assess(800, &b, true);
        assert!(cold.load.is_none());
    }
    #[test]
    fn approaching_tilt_limits_exclude_a_passive_wait() {
        for sign in [-1., 1.] {
            let mut b = Belief {
                roll: sign * 0.98,
                body_rate: [sign * 1.25, 0., 0.],
                ..Default::default()
            };
            assert!(!b.outside_tilt() && !tilt_projection(&b).1);
            b.body_rate[0] *= -1.;
            assert!(tilt_projection(&b).1);
            b.roll = 0.;
            b.pitch = sign * 0.90;
            b.body_rate = [0., sign * 0.5, 0.];
            assert!(!b.outside_tilt() && !tilt_projection(&b).1);
            b.body_rate[1] *= -1.;
            assert!(tilt_projection(&b).1);
        }
    }
    #[test]
    fn beam_wind_at_heel_has_vertical_flow_but_no_new_heading() {
        let mut e = fixture();
        e.solution.as_mut().unwrap().wind_from = PI / 2.;
        let p = sample(&mut e, 0, PI / 6., 0.);
        assert!((p.head_elevation_rad - PI / 6.).abs() < 1e-5);
        assert!((p.rig_from_rad - PI / 2.).abs() < 1e-5);
        assert!((p.rig_speed_mps - 8.660254).abs() < 1e-4);
        assert!(p.normal_mps < 1e-4 && !p.high);
    }
}
