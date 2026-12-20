//! Vented H1 sensitivity study. Volumes m³, body coordinates relative to the
//! dry waterline. Frozen free surface over one step, no intake momentum.
use super::*;
#[derive(Clone, Copy, Debug)]
pub(super) struct Ballast {
    pub kg: f64,
    pub arm: V,
    pub inertia: V,
}

#[derive(Clone, Copy, Serialize, Deserialize, PartialEq)]
pub enum Detector {
    Normal,
    Disconnected,
    StuckDry,
    StuckWet,
}
#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Trial {
    pub main: Bay,
    pub steering: Bay,
    pub opening_mm2: f64,
    pub transfer_mm2: f64,
    pub discharge: f64,
    pub opening_m: V,
    pub detector_m: V,
    pub threshold_m: f64,
    pub release_m: f64,
    pub confirmation_ms: u64,
    pub watch_w: f64,
    pub onset_ms: u64,
    pub detector: Detector,
    pub link_lost: bool,
    pub unpowered: bool,
    pub cycle_ms: Option<u64>,
    pub restart_ms: Option<u64>,
    pub initial_m3: f64,
}
#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Bay {
    pub center_x: f64,
    pub length: f64,
    pub width: f64,
    pub floor: f64,
    pub roof: f64,
}
impl Bay {
    pub(super) fn volume(self) -> f64 {
        self.length * self.width * (self.roof - self.floor)
    }
    fn valid(self, c: &Config) -> bool {
        self.length > 0.
            && self.width > 0.
            && self.width <= c.beam
            && self.center_x.abs() + self.length / 2. <= c.length / 2.
            && self.floor < self.roof
            && self.floor >= -c.length
            && self.roof <= c.deck + 1e-6
    }
    // Rough-water probes can reach side-on and inverted attitudes. Slice
    // along the axis with the greatest world-vertical projection, from the
    // low side. Return the same mass-weighted first moment as fill().
    fn storm_fill(self, vol: f64, up: V, c: &Config) -> (f64, Ballast) {
        let size = V::new(self.length, self.width, self.roof - self.floor);
        let center = V::new(self.center_x, 0., 0.5 * (self.floor + self.roof));
        let projected = size * up.abs();
        let axis = projected.max_position();
        let step = projected[axis];
        let mut lo = up.dot(center) - 0.5 * projected.element_sum();
        let mut hi = lo + projected.element_sum();
        let mut water = Ballast {
            kg: vol * c.rho,
            arm: V::ZERO,
            inertia: V::ZERO,
        };
        if vol == 0. {
            return (lo, water);
        }
        if vol >= self.volume() {
            let a = center - c.cg;
            let sq = a * a + size * size / 12.;
            water.arm = a * water.kg;
            water.inertia = (V::splat(sq.element_sum()) - sq) * water.kg;
            return (hi, water);
        }
        let mut direction = V::ZERO;
        direction[axis] = up[axis].signum() * size[axis];
        let u = (axis + 1) % 3;
        let v = (axis + 2) % 3;
        let points = std::array::from_fn::<_, 32, _>(|i| {
            let mut a = center - direction * 0.5;
            a[u] += size[u] * ((i / 4) as f64 - 3.5) / 8.;
            a[v] += size[v] * ((i % 4) as f64 - 1.5) / 4.;
            (a, a.dot(up))
        });
        let target = vol / self.volume() * 32.;
        for _ in 0..36 {
            let mid = 0.5 * (lo + hi);
            let sum = points
                .iter()
                .map(|(_, z)| ((mid - z) / step).clamp(0., 1.))
                .sum::<f64>();
            if sum < target {
                lo = mid
            } else {
                hi = mid
            }
        }
        for (a, z) in points {
            let fraction = ((hi - z) / step).clamp(0., 1.);
            let dm = self.volume() * fraction * c.rho / 32.;
            let arm = a + direction * 0.5 * fraction - c.cg;
            let mut dimensions = direction * fraction;
            dimensions[u] = size[u] / 8.;
            dimensions[v] = size[v] / 4.;
            let sq = arm * arm + dimensions * dimensions / 12.;
            water.arm += dm * arm;
            water.inertia += dm * (V::splat(sq.element_sum()) - sq);
        }
        (hi, water)
    }
    // Equal area vertical columns. Solve a horizontal free surface by volume.
    fn fill(self, vol: f64, up: V, c: &Config) -> (f64, Ballast) {
        let area = self.width * self.length / 32.;
        let mut cells = [V::ZERO; 32];
        let mut levels = [0.; 32];
        let mut lo = f64::INFINITY;
        let mut hi = f64::NEG_INFINITY;
        let h = self.roof - self.floor;
        for i in 0..32 {
            cells[i] = V::new(
                self.center_x + self.length * ((i / 4) as f64 - 3.5) / 8.,
                self.width * ((i % 4) as f64 - 1.5) / 4.,
                self.floor,
            );
            levels[i] = cells[i].dot(up);
            lo = lo.min(levels[i]);
            hi = hi.max(levels[i] + up.z * h);
        }
        for _ in 0..26 {
            let mid = (lo + hi) * 0.5;
            let amount = levels
                .iter()
                .map(|z| (mid - z).clamp(0., up.z * h))
                .sum::<f64>()
                * area
                / up.z;
            if amount < vol {
                lo = mid
            } else {
                hi = mid
            }
        }
        let mut first = V::ZERO;
        let mut inertia = V::ZERO;
        for i in 0..32 {
            let depth = ((lo - levels[i]) / up.z).clamp(0., h);
            let r = cells[i] + V::Z * (0.5 * depth) - c.cg;
            let mass = area * depth * c.rho;
            first += mass * r;
            inertia += mass
                * (V::splat(r.length_squared()) - r * r
                    + V::new(1., 1., 0.) * (depth * depth / 12.));
        }
        (
            lo,
            Ballast {
                kg: c.rho * vol,
                arm: first,
                inertia,
            },
        )
    }
}
impl Trial {
    pub fn valid(&self, c: &Config, duration: u64) -> bool {
        self.main.valid(c)
            && self.steering.valid(c)
            && self.onset_ms < duration
            && (0.0..=5000.).contains(&self.opening_mm2)
            && (0.0..=5000.).contains(&self.transfer_mm2)
            && self.discharge > 0.
            && self.discharge <= 1.
            && self.threshold_m > self.release_m
            && self.release_m >= 0.
            && self.threshold_m < self.main.roof - self.main.floor
            && self.watch_w >= 0.
            && self.watch_w <= c.load
            && self.confirmation_ms <= duration
            && self.initial_m3 >= 0.
            && self.initial_m3 <= self.main.volume()
            && [self.detector_m, self.opening_m].iter().all(|p| {
                (p.x - self.main.center_x).abs() <= self.main.length / 2.
                    && p.y.abs() <= self.main.width / 2.
                    && (self.main.floor..=self.main.roof).contains(&p.z)
            })
            && match (self.cycle_ms, self.restart_ms) {
                (None, None) => true,
                (Some(a), Some(b)) => {
                    !self.unpowered
                        && a > 0
                        && a < b
                        && b < duration
                        && a % 100 == 0
                        && b % 100 == 0
                }
                _ => false,
            }
    }
    pub fn powered(&self, now: u64) -> bool {
        !self.unpowered
            && !self
                .cycle_ms
                .zip(self.restart_ms)
                .is_some_and(|(a, b)| a <= now && now < b)
    }
}
#[derive(Serialize, Default)]
pub struct StateLog {
    pub main_m3: f64,
    pub steering_m3: f64,
    pub inflow_m3_s: f64,
    pub transfer_m3_s: f64,
    pub water_kg: f64,
    pub water_center_m: V,
    pub freeboard_m: f64,
    pub depth_m: f64,
    pub powered: bool,
    pub contact: bool,
    pub since_ms: Option<u64>,
    pub confirmed_ms: Option<u64>,
    pub gap_ms: Option<u64>,
    pub requested_ms: Option<u64>,
    pub delivered_ms: Option<u64>,
    pub restarted: bool,
    pub post_gap_samples: usize,
    pub watch_wh: f64,
    pub missed_slots: u64,
    pub detector_loss_ms: Option<u64>,
    #[serde(skip)]
    pub(super) surfaces: [f64; 2],
}
fn flow(head: f64, area: f64, c: &Config, p: &Trial) -> f64 {
    head.signum() * p.discharge * area * 1e-6 * (2. * c.gravity * head.abs()).sqrt()
}
impl StateLog {
    pub fn update(&mut self, p: &Trial, b: &State, c: &mut Config, w: &World, ms: u64, dt: f64) {
        let up = b.q.conjugate() * V::Z;
        let storm = w.sea.as_ref().is_some_and(|s| s.trial.storm.is_some());
        if !storm && up.z <= 0. {
            return;
        }
        if dt == 0. {
            let fill = if storm { Bay::storm_fill } else { Bay::fill };
            let (level, mut a) = fill(p.main, self.main_m3, up, c);
            let (other, d) = fill(p.steering, self.steering_m3, up, c);
            self.surfaces = [level, other];
            a.kg += d.kg;
            a.inertia += d.inertia;
            a.arm = (a.arm + d.arm) / a.kg.max(1e-12);
            self.water_kg = a.kg;
            self.water_center_m = a.arm + c.cg;
            c.water = (a.kg > 0.).then_some(a);
            let t = ms as f64 / 1000.;
            let deck = b.point(V::Z * c.deck - c.cg);
            self.freeboard_m = deck.z - w.elevation(deck, t);
            self.depth_m = if self.main_m3 > 0. {
                ((level - p.detector_m.dot(up)) / if storm { 1. } else { up.z }).max(0.)
            } else {
                0.
            };
            return;
        }
        let [level, other] = self.surfaces;
        let t = ms as f64 / 1000.;
        let port = b.point(p.opening_m - c.cg);
        let head = (w.elevation(port, t) - port.z).max(0.) - (level - p.opening_m.dot(up)).max(0.);
        let inlet = if ms >= p.onset_ms {
            flow(head, p.opening_mm2, c, p) * dt
        } else {
            0.
        };
        let change = inlet.clamp(-self.main_m3, (p.main.volume() - self.main_m3).max(0.));
        self.main_m3 += change;
        let sill = V::new(
            p.main.center_x - p.main.length / 2.,
            0.,
            p.main.floor.max(p.steering.floor),
        )
        .dot(up);
        let cross = flow(level.max(sill) - other.max(sill), p.transfer_mm2, c, p) * dt;
        let transfer = cross.clamp(
            -self
                .steering_m3
                .min((p.main.volume() - self.main_m3).max(0.)),
            self.main_m3
                .min((p.steering.volume() - self.steering_m3).max(0.)),
        );
        self.main_m3 -= transfer;
        self.steering_m3 += transfer;
        self.inflow_m3_s = change / dt;
        self.transfer_m3_s = transfer / dt;
        if self.powered {
            self.watch_wh += p.watch_w * dt / 3600.;
        }
    }
    pub fn sense(&mut self, p: &Trial, io: &mut Sim) {
        let now = io.now;
        let fault = if now >= p.onset_ms {
            p.detector
        } else {
            Detector::Normal
        };
        if fault == Detector::Disconnected {
            self.detector_loss_ms.get_or_insert(now);
            return;
        }
        self.contact = match fault {
            Detector::StuckWet => true,
            Detector::StuckDry => false,
            _ => self.depth_m >= p.threshold_m || self.contact && self.depth_m > p.release_m,
        };
        if !self.contact {
            self.since_ms = None;
        }
        let wet = self.contact && now - *self.since_ms.get_or_insert(now) >= p.confirmation_ms;
        if wet {
            self.confirmed_ms.get_or_insert(now);
        }
        let mut packet = Packet {
            capture: now,
            received: now,
            sequence: (now / 100) as u32,
            epoch: 1,
            version: 2,
            valid: 1,
            count: 1,
            channel: WATER as u8,
            ..Packet::default()
        };
        packet.data[0] = u8::from(wet) as f32;
        io.enqueue(packet);
    }
    pub fn record(&mut self, p: &Trial, now: u64, out: Output, period: u64, watch: WaterWatch) {
        // An earlier unrelated latched reason must not mask an alarm.
        if out.mode == Mode::Retrieve && (watch.confirmed || watch.last != Some(now)) {
            self.gap_ms.get_or_insert(now);
            self.requested_ms.get_or_insert(now);
            if !p.link_lost {
                self.delivered_ms.get_or_insert(now);
            }
        }
        if self.gap_ms.is_some() && now % period == 0 {
            self.missed_slots += 1
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn watch_rejects_stale_reordered_and_wrong_epoch() {
        let mut r = Receiver::default();
        r.water_watch = Some(WaterWatch::default());
        let mut p = Packet {
            channel: WATER as u8,
            valid: 1,
            count: 1,
            epoch: 1,
            version: 2,
            ..Packet::default()
        };
        p.data[0] = 1.;
        assert!(!r.receive(p, 100, 1));
        assert!(!r.receive(p, 0, 2));
        assert!(!r.water_watch.unwrap().confirmed);
        assert!(r.receive(p, 0, 1));
        p.data[0] = 0.;
        assert!(!r.receive(p, 0, 1));
        p.capture = 100;
        p.received = 100;
        assert!(r.receive(p, 100, 1));
        assert!(r.water_watch.unwrap().confirmed);
    }
}
