//! V2 short-voyage sensitivity on the installed V1 power boundary.
//! No actuator or sensor authority here. Electrical limits flag unsupported
//! trajectories. H1 shares the motor model and retains its own non-drive loads.
use super::plant::Config;
use super::power::{Budget, Motion, Watts};
use blue_sailing::Activity;
use serde::{Deserialize, Serialize};

#[derive(Clone, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Profile {
    version: u8,
    drive: Drive,
    electronics: Electronics,
}
#[derive(Clone, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Drive {
    rail_v: f64,
    drive_efficiency: f64,
    disabled_w: f64,
    wing_locked: bool,
    wing_gear: f64,
    rudder_gear: f64,
    wing_nm_per_a: f64,
    rudder_nm_per_a: f64,
    wing_ohm: f64,
    rudder_ohm: f64,
    wing_limit_a: f64,
    rudder_limit_a: f64,
    wing_free_a: f64,
    rudder_free_a: f64,
    mcu_allocation_w: f64,
    wind_allocation_w: f64,
    gnss_allocation_w: f64,
    attitude_allocation_w: f64,
}
#[derive(Clone, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Electronics {
    #[serde(rename = "clockMHz")]
    clock_mhz: f64,
    #[serde(rename = "runMA")]
    run_ma: f64,
    #[serde(rename = "sleepMA")]
    sleep_ma: f64,
    vdd_v: f64,
    cycles_base: u64,
    cycles_imu: u64,
    cycles_replay: u64,
    cycles_mag: u64,
    cycles_gnss: u64,
    cycles_plan: u64,
    cycles_control: u64,
    cycles_quiet: u64,
    cycles_packet: u64,
    gnss_acq_s: f64,
    #[serde(rename = "gnssAcqMA")]
    gnss_acq_ma: f64,
    #[serde(rename = "gnssTrackMA")]
    gnss_track_ma: f64,
    gnss_v: f64,
    #[serde(rename = "accelMA")]
    accel_ma: f64,
    #[serde(rename = "gyroMA")]
    gyro_ma: f64,
    #[serde(rename = "magMA")]
    mag_ma: f64,
    wind_w: f64,
    bus_w: f64,
    rail_efficiency: f64,
    regulator_idle_w: f64,
    gnss_board_w: f64,
    residual_support_w: f64,
    residual_attitude_w: f64,
}
impl Profile {
    pub fn valid(&self, p: &Budget) -> bool {
        let d = &self.drive;
        let e = &self.electronics;
        self.version == 2
            && [
                d.wing_gear,
                d.rudder_gear,
                d.drive_efficiency,
                e.rail_efficiency,
            ]
            .iter()
            .all(|x| (0.01..=1.).contains(x))
            && [
                d.wing_nm_per_a,
                d.rudder_nm_per_a,
                d.wing_ohm,
                d.rudder_ohm,
                d.wing_limit_a,
                d.rudder_limit_a,
                d.rail_v,
                e.clock_mhz,
                e.vdd_v,
                e.gnss_v,
                e.gnss_acq_ma,
                e.gnss_track_ma,
                e.gyro_ma,
                e.accel_ma,
                e.mag_ma,
                e.run_ma,
                e.wind_w,
            ]
            .iter()
            .all(|x| (1e-6..=1000.).contains(x))
            && [
                e.cycles_base,
                e.cycles_imu,
                e.cycles_replay,
                e.cycles_mag,
                e.cycles_gnss,
                e.cycles_plan,
                e.cycles_control,
                e.cycles_quiet,
                e.cycles_packet,
            ]
            .iter()
            .all(|x| (1..=100_000_000).contains(x))
            && [
                d.disabled_w,
                d.wing_free_a,
                d.rudder_free_a,
                d.mcu_allocation_w,
                d.wind_allocation_w,
                d.gnss_allocation_w,
                d.attitude_allocation_w,
                e.sleep_ma,
                e.gnss_acq_s,
                e.bus_w,
                e.regulator_idle_w,
                e.gnss_board_w,
                e.residual_support_w,
                e.residual_attitude_w,
            ]
            .iter()
            .all(|x| (0.0..=3600.).contains(x))
            && d.wing_free_a < d.wing_limit_a
            && d.rudder_free_a < d.rudder_limit_a
            && e.sleep_ma <= e.run_ma
            && d.mcu_allocation_w + d.gnss_allocation_w + d.wind_allocation_w <= p.services_w
            && d.attitude_allocation_w <= p.perception_w
    }
}

#[derive(Clone, Copy)]
struct Motor {
    gear: f64,
    k: f64,
    ohm: f64,
    limit: f64,
    free: f64,
    lock: bool,
}
#[derive(Default, Serialize)]
struct Point {
    enabled: bool,
    stalled: bool,
    limited: bool,
    load_nm: f64,
    speed_rad_s: f64,
    output_w: f64,
    free_w: f64,
    friction_w: f64,
    opposed_w: f64,
    effort_nm: f64,
    assist_w: f64,
    copper_w: f64,
    driver_w: f64,
    conversion_w: f64,
    gear_loss_w: f64,
    emf_v: f64,
    request_a: f64,
    current_a: f64,
    bus_w: f64,
}
#[derive(Default, Serialize)]
struct Axis {
    point: Point,
    peak_a: f64,
    peak_request_a: f64,
    peak_load_nm: f64,
    peak_effort_nm: f64,
    above_rating_s: f64,
    peak_rail_w: f64,
    stall_s: f64,
    limited_s: f64,
    enabled_s: f64,
    disabled_s: f64,
    hold_s: f64,
    hold_wh: f64,
    moving_wh: f64,
    stall_wh: f64,
    disabled_wh: f64,
    moving_s: f64,
    copper_wh: f64,
    driver_wh: f64,
    mechanical_wh: f64,
    free_wh: f64,
    friction_wh: f64,
    opposed_wh: f64,
    gear_loss_wh: f64,
    assist_wh: f64,
    conversion_wh: f64,
}
impl Motor {
    // Output-referred k already includes transmission. k / gear is
    // therefore the motor back-EMF constant referred to output speed.
    // The load has the same positive coordinate as the encoder rate.
    fn evaluate(
        self,
        load: f64,
        rate: f64,
        friction: f64,
        enabled: bool,
        jam: bool,
        driver_w: f64,
        threshold: f64,
        d: &Drive,
    ) -> Point {
        let mut x = Point {
            enabled,
            load_nm: load,
            speed_rad_s: rate,
            ..Point::default()
        };
        if !enabled {
            x.driver_w = d.disabled_w;
            x.bus_w = d.disabled_w;
            return x;
        }
        x.driver_w = driver_w;
        x.stalled = jam;
        let speed = rate.abs();
        let blend = (speed / threshold).min(1.);
        let opposing = (friction - load * rate.signum()).max(0.);
        let hold = if self.lock { 0. } else { load.abs() / self.k };
        // A non-backdriving wing unloads when assisting. The active
        // rudder servo also supplies braking torque, dissipating absorbed
        // flow work locally. No negative power is credited to the battery.
        let brake = if self.lock {
            0.
        } else {
            (load * rate.signum() - friction).max(0.) / self.k
        };
        let motive = blend * (self.free + opposing / self.k);
        x.request_a = if jam {
            self.limit
        } else {
            motive + blend * brake + (1. - blend) * hold
        };
        x.emf_v = self.k * speed / self.gear;
        let available = ((d.rail_v - x.emf_v) / self.ohm).clamp(0., self.limit);
        x.current_a = x.request_a.min(available);
        x.limited = x.request_a > available + 1e-10 || x.emf_v > d.rail_v;
        x.copper_w = x.current_a * x.current_a * self.ohm;
        x.output_w = self.k * speed * motive.min(x.current_a);
        x.assist_w = (load * rate).max(0.);
        // Partition the paid motoring work, reducing all terms by the
        // same fraction under limiting. External assistance offsets
        // friction before any surplus is dissipated.
        let paid = if motive > 0. {
            blend * motive.min(x.current_a) / motive
        } else {
            0.
        };
        x.free_w = self.k * self.free * speed * paid;
        x.friction_w = (friction * speed - x.assist_w).max(0.) * paid;
        x.opposed_w = (-load * rate).max(0.) * paid;
        x.effort_nm = self.k * (x.current_a - blend * self.free).max(0.);
        x.gear_loss_w = x.output_w * (1. / self.gear - 1.);
        let rail = x.output_w / self.gear + x.copper_w;
        x.conversion_w = rail * (1. / d.drive_efficiency - 1.);
        x.bus_w = rail / d.drive_efficiency + x.driver_w;
        x
    }
}
impl Axis {
    fn record(&mut self, x: Point, dt: f64, threshold: f64, rating: Option<f64>) {
        let dh = dt / 3600.;
        self.peak_a = self.peak_a.max(x.current_a);
        self.peak_request_a = self.peak_request_a.max(x.request_a);
        self.peak_load_nm = self.peak_load_nm.max(x.load_nm.abs());
        self.peak_effort_nm = self.peak_effort_nm.max(x.effort_nm);
        if rating.is_some_and(|r| x.effort_nm > r + 1e-9) {
            self.above_rating_s += dt;
        }
        self.peak_rail_w = self
            .peak_rail_w
            .max(x.output_w + x.gear_loss_w + x.copper_w);
        if x.limited {
            self.limited_s += dt;
        }
        if !x.enabled {
            self.disabled_s += dt;
            self.disabled_wh += x.bus_w * dh;
        } else {
            self.enabled_s += dt;
            if x.stalled {
                self.stall_s += dt;
                self.stall_wh += x.bus_w * dh;
            } else if x.speed_rad_s.abs() < threshold {
                self.hold_s += dt;
                self.hold_wh += x.bus_w * dh;
            } else {
                self.moving_s += dt;
                self.moving_wh += x.bus_w * dh;
            }
        }
        self.mechanical_wh += x.output_w * dh;
        self.free_wh += x.free_w * dh;
        self.friction_wh += x.friction_w * dh;
        self.opposed_wh += x.opposed_w * dh;
        self.assist_wh += x.assist_w * dh;
        self.copper_wh += x.copper_w * dh;
        self.driver_wh += x.driver_w * dh;
        self.gear_loss_wh += x.gear_loss_w * dh;
        self.conversion_wh += x.conversion_w * dh;
        self.point = x;
    }
}

fn is_zero(n: &u64) -> bool {
    *n == 0
}
#[derive(Default, Serialize)]
struct Work {
    grants: u64,
    imu: u64,
    replay_imu: u64,
    gnss: u64,
    mag: u64,
    wind: u64,
    status: u64,
    #[serde(skip_serializing_if = "is_zero")]
    health: u64,
    scans: u64,
    planning: u64,
    control: u64,
    wing_change: u64,
    helm_change: u64,
    damped: u64,
    cycles: u64,
    busy_s: f64,
    sleep_s: f64,
    pending_s: f64,
    peak_grant_s: f64,
    overruns: u64,
}
impl Work {
    fn dispatch(&mut self, a: Activity, e: &Electronics, period_ms: u64) {
        self.grants += 1;
        macro_rules! count {($($k:ident),*)=>{$(self.$k+=u64::from(a.$k);)*}}
        count!(
            imu,
            replay_imu,
            gnss,
            mag,
            wind,
            status,
            health,
            scans,
            planning,
            control,
            wing_change,
            helm_change,
            damped
        );
        let cycles = e.cycles_base
            + e.cycles_imu * u64::from(a.imu)
            + e.cycles_replay * u64::from(a.replay_imu)
            + e.cycles_gnss * u64::from(a.gnss)
            + e.cycles_mag * u64::from(a.mag)
            + e.cycles_packet
                * (u64::from(a.status)
                    + u64::from(a.wind)
                    + u64::from(a.scans)
                    + u64::from(a.health))
            + e.cycles_plan * u64::from(a.planning)
            + if a.control {
                e.cycles_control
            } else {
                e.cycles_quiet
            };
        self.cycles += cycles;
        self.pending_s += cycles as f64 / (e.clock_mhz * 1e6);
        self.peak_grant_s = self.peak_grant_s.max(self.pending_s);
        self.overruns += u64::from(self.pending_s > period_ms as f64 * 0.001 + 1e-12);
    }
    fn power(&mut self, dt: f64, e: &Electronics) -> f64 {
        let busy = dt.min(self.pending_s);
        self.pending_s -= busy;
        self.busy_s += busy;
        self.sleep_s += dt - busy;
        (e.sleep_ma + (e.run_ma - e.sleep_ma) * busy / dt) * 0.001 * e.vdd_v / e.rail_efficiency
    }
}

// Each channel has the same key in W, its own observed maximum in W,
// and the elapsed-time integral in Wh. Peak scoped is simultaneous.
macro_rules! channels {
    ($($k:ident),*)=>{
        #[derive(Clone,Copy,Default,Serialize)]
        struct Channels {$( $k:f64, )*}
        impl Channels {
            fn update(self,wh:&mut Self,peak:&mut Self,dh:f64){
                $(wh.$k+=self.$k*dh;peak.$k=peak.$k.max(self.$k);)*
            }
        }
    }
}
channels!(
    wing,
    rudder,
    drives,
    mcu,
    imu,
    mag,
    gnss,
    wind,
    idle,
    state,
    scoped,
    support_residual,
    attitude_residual,
    allocation_margin,
    retained,
    payload,
    solar_support,
    safety_floor,
    bus,
    battery,
    solar
);

#[derive(Default, Serialize)]
pub struct Meter {
    watts: Channels,
    wh: Channels,
    peak: Channels,
    activity: Work,
    wing: Axis,
    rudder: Axis,
    elapsed_s: f64,
    gnss_acq_s: f64,
    bridge_error_w: f64,
}

pub struct Replacement {
    pub wing: f64,
    pub rudder: f64,
    pub services: f64,
    pub perception: f64,
}
impl Meter {
    /// Consume work for the interval following a grant. The last
    /// termination grant has no future interval to charge. Ingested
    /// packets change processor activity, never sensor supply state.
    pub fn step(
        &mut self,
        profile: &Profile,
        p: &Budget,
        c: &Config,
        m: Motion,
        active: bool,
        at_ms: u64,
        dt: f64,
        a: Activity,
        worm: Option<super::worm::Interval>,
    ) -> Replacement {
        let e = &profile.electronics;
        let d = &profile.drive;
        if at_ms % c.control_ms == 0 {
            self.activity.dispatch(a, e, c.control_ms);
        }
        self.axes(
            d,
            c,
            m,
            active,
            dt,
            worm,
            None,
            p.friction,
            p.hinge,
            p.moving_rad_s,
            p.driver_w,
        );
        let w = &mut self.watts;
        w.mcu = self.activity.power(dt, e);
        let rail = 1. / e.rail_efficiency;
        let ma = 0.001 * e.vdd_v * rail;
        w.imu = ma * (e.accel_ma + e.gyro_ma);
        w.mag = ma * e.mag_ma;
        w.wind = (e.wind_w + e.bus_w) * rail;
        let acq = (e.gnss_acq_s - at_ms as f64 * 0.001).clamp(0., dt);
        self.gnss_acq_s += acq;
        let gnss_ma = e.gnss_track_ma + (e.gnss_acq_ma - e.gnss_track_ma) * acq / dt;
        w.gnss = (e.gnss_board_w + 0.001 * gnss_ma * e.gnss_v) * rail;
        w.idle = e.regulator_idle_w;
        w.state = w.mcu + w.imu + w.mag + w.gnss + w.wind + w.idle;
        w.scoped = w.drives + w.state;
        w.support_residual = e.residual_support_w;
        w.attitude_residual = e.residual_attitude_w * rail;
        let mcu = w.mcu + w.idle + w.support_residual;
        let attitude = w.imu + w.mag + w.attitude_residual;
        let services = mcu.max(d.mcu_allocation_w)
            + w.gnss.max(d.gnss_allocation_w)
            + w.wind.max(d.wind_allocation_w);
        let perception = attitude.max(d.attitude_allocation_w);
        w.allocation_margin = (d.mcu_allocation_w - mcu).max(0.)
            + (d.gnss_allocation_w - w.gnss).max(0.)
            + (d.wind_allocation_w - w.wind).max(0.)
            + (d.attitude_allocation_w - attitude).max(0.);
        Replacement {
            wing: w.wing,
            rudder: w.rudder,
            services: services - (d.mcu_allocation_w + d.gnss_allocation_w + d.wind_allocation_w),
            perception: perception - d.attitude_allocation_w,
        }
    }
    /// Read power after the ordinary battery model applies generation,
    /// conversion, reserve hold, curtailment and charge limits exactly once.
    pub fn finish(&mut self, profile: &Profile, p: &Budget, bus: &Watts, dt: f64) {
        let d = &profile.drive;
        let w = &mut self.watts;
        w.retained = bus.compute + p.services_w + p.perception_w
            - d.mcu_allocation_w
            - d.gnss_allocation_w
            - d.wind_allocation_w
            - d.attitude_allocation_w;
        w.payload = bus.payload;
        w.solar_support = bus.support;
        w.safety_floor = bus.safety_floor;
        w.bus = bus.bus;
        w.battery = bus.battery;
        w.solar = bus.solar;
        let sum = w.scoped
            + w.support_residual
            + w.attitude_residual
            + w.allocation_margin
            + w.retained
            + w.payload
            + w.solar_support
            + w.safety_floor;
        self.bridge_error_w = self.bridge_error_w.max((sum - w.bus).abs());
        w.update(&mut self.wh, &mut self.peak, dt / 3600.);
    }
}

#[derive(Clone, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Steering {
    drive: Drive,
    allocation_w: f64,
    driver_w: f64,
    moving_rad_s: f64,
    pub hinge: f64,
    friction: f64,
    pub pivot: f64,
    pub pressure_scale: f64,
}

impl Steering {
    pub fn valid(&self, c: &Config) -> bool {
        let d = &self.drive;
        c.loft.is_some()
            && c.load == c.hold
            && self.allocation_w > 0.
            && self.allocation_w < c.load
            && self.pivot == 0.5
            && (0.0..=1.5).contains(&self.pressure_scale)
            && self.pressure_scale > 0.
            && !d.wing_locked
            && (0.0..=1.).contains(&self.hinge)
            && [
                self.driver_w,
                self.moving_rad_s,
                self.friction,
                d.rail_v,
                d.wing_nm_per_a,
                d.rudder_nm_per_a,
                d.wing_ohm,
                d.rudder_ohm,
                d.wing_limit_a,
                d.rudder_limit_a,
            ]
            .iter()
            .all(|x| (1e-6..=1000.).contains(x))
            && [d.drive_efficiency, d.wing_gear, d.rudder_gear]
                .iter()
                .all(|x| (0.01..=1.).contains(x))
            && d.disabled_w >= 0.
            && (0.0..d.wing_limit_a).contains(&d.wing_free_a)
            && (0.0..d.rudder_limit_a).contains(&d.rudder_free_a)
    }
}

impl Meter {
    fn axes(
        &mut self,
        d: &Drive,
        c: &Config,
        m: Motion,
        active: bool,
        dt: f64,
        worm: Option<super::worm::Interval>,
        helm_draw: Option<super::worm::Interval>,
        friction_nm: f64,
        hinge_fraction: f64,
        threshold: f64,
        driver_w: f64,
    ) {
        let wing = Motor {
            gear: d.wing_gear,
            k: d.wing_nm_per_a,
            ohm: d.wing_ohm,
            limit: d.wing_limit_a,
            free: d.wing_free_a,
            lock: d.wing_locked,
        };
        let helm = Motor {
            gear: d.rudder_gear,
            k: d.rudder_nm_per_a,
            ohm: d.rudder_ohm,
            limit: d.rudder_limit_a,
            free: d.rudder_free_a,
            lock: false,
        };
        let friction = c
            .section
            .as_ref()
            .and_then(|s| s.installation)
            .map_or(friction_nm, |i| i.friction);
        let wing_point = match worm {
            None => wing.evaluate(
                m.shaft, m.ds, friction, active, m.stalled, driver_w, threshold, d,
            ),
            Some(w) => servo_point(w, active, m.shaft, m.ds),
        };
        self.wing.record(
            wing_point,
            dt,
            threshold,
            c.section
                .as_ref()
                .and_then(|s| s.installation)
                .map(|i| i.rating),
        );
        // Positive encoder rate rotates the rudder by *negative* FLU yaw.
        // The signed force acts ahead of the stock by a fraction of chord.
        let hinge = m.hinge(c, hinge_fraction);
        self.rudder.record(
            helm_draw.map_or_else(
                || {
                    helm.evaluate(
                        hinge,
                        m.dr,
                        friction_nm,
                        active,
                        false,
                        driver_w,
                        threshold,
                        d,
                    )
                },
                |w| servo_point(w, active, hinge, m.dr),
            ),
            dt,
            threshold,
            None,
        );
        self.elapsed_s += dt;
        let w = &mut self.watts;
        w.wing = self.wing.point.bus_w;
        w.rudder = self.rudder.point.bus_w;
        w.drives = w.wing + w.rudder;
    }

    /// SC-01 pack output. Only the two drives replace an existing allocation.
    pub fn steering(
        &mut self,
        p: &Steering,
        c: &Config,
        m: Motion,
        active: bool,
        dt: f64,
        a: Activity,
        grant: bool,
        drives: (Option<super::worm::Interval>, Option<super::worm::Interval>),
    ) -> f64 {
        self.axes(
            &p.drive,
            c,
            m,
            active,
            dt,
            drives.0,
            drives.1,
            p.friction,
            p.hinge,
            p.moving_rad_s,
            p.driver_w,
        );
        if grant {
            self.activity.grants += 1;
            self.activity.planning += u64::from(a.planning);
            self.activity.damped += u64::from(a.damped);
            self.activity.control += u64::from(a.control);
        }
        let w = &mut self.watts;
        w.retained = c.load - p.allocation_w;
        w.bus = w.retained + w.drives;
        w.battery = w.bus;
        w.update(&mut self.wh, &mut self.peak, dt / 3600.);
        w.battery
    }
}

impl Motion {
    pub fn hinge(self, c: &Config, fraction: f64) -> f64 {
        -self.rudder_normal * c.rudder / c.rudder_span * fraction
    }
}

fn servo_point(w: super::worm::Interval, active: bool, load: f64, speed: f64) -> Point {
    Point {
        enabled: active,
        stalled: w.stall,
        limited: w.limited,
        load_nm: load,
        speed_rad_s: speed,
        current_a: w.peak_a,
        request_a: w.request_a,
        effort_nm: w.effort,
        emf_v: w.emf,
        output_w: w.mechanical,
        gear_loss_w: w.gear,
        copper_w: w.copper,
        driver_w: w.electronics,
        conversion_w: w.conversion,
        bus_w: w.bus,
        assist_w: (speed * load).max(0.),
        ..Point::default()
    }
}
