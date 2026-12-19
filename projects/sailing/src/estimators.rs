//! Construction-time alternatives for the V2 navigation comparison.
//! These selectors cannot grant authority or enable a steering policy.
macro_rules! modes {
    ($name:ident $(, $extra:ident)*) => {
        #[derive(Default,Clone,Copy,Debug,PartialEq,Eq)]
        #[cfg_attr(feature="host",derive(serde::Serialize,serde::Deserialize))]
        #[cfg_attr(feature="host",serde(rename_all="lowercase"))]
        pub enum $name {
            #[default]
            Baseline,
            Trial,
            $($extra,)*
        }
    };
}
modes!(WaveMode, Monitor);
modes!(TrackingMode, Guarded);
modes!(CurrentMode);

/// All three selectors are required in an explicit job. Baseline means the
/// original three-pole height, two-contact passing, and no drift inference.
/// Monitor publishes the trial wave solution but retains baseline trim input.
#[derive(Default, Clone, Copy, Debug, PartialEq, Eq)]
#[cfg_attr(feature = "host", derive(serde::Serialize, serde::Deserialize))]
#[cfg_attr(feature = "host", serde(deny_unknown_fields))]
pub struct Estimators {
    pub wave: WaveMode,
    pub tracking: TrackingMode,
    pub current: CurrentMode,
}
impl Estimators {
    /// Exact meaning of the older estimation_trial=true job flag.
    pub const fn trial() -> Self {
        Self {
            wave: WaveMode::Trial,
            tracking: TrackingMode::Trial,
            current: CurrentMode::Trial,
        }
    }
}

/// Cumulative control grants and setpoint motion in radians. Each grant
/// falls in one decision bin. Command changes exclude transitions to and
/// from inhibited outputs. Physical shaft travel is scored by the plant.
#[cfg(feature = "host")]
#[derive(Default, Debug, Clone, Copy, serde::Serialize, PartialEq)]
pub struct Effects {
    pub grants: u64,
    pub enabled: u64,
    pub unfiltered: u64,
    pub unavailable: u64,
    pub disturbance: u64,
    pub settling: u64,
    pub bypass: u64,
    pub turn: u64,
    pub steady: u64,
    pub wing_hold: u64,
    pub helm_hold: u64,
    pub avoid: u64,
    pub longest_avoid: u64,
    #[serde(skip)]
    active_avoid: u64,
    pub wing_command_rad: f64,
    pub helm_command_rad: f64,
    pub wing_changes: u64,
    pub helm_changes: u64,
    pub command_hash: [u32; 2],
}

#[cfg(feature = "host")]
impl Effects {
    pub(crate) fn observe(
        &mut self,
        previous: crate::Output,
        out: crate::Output,
        decision: crate::energy::Decision,
    ) {
        use crate::energy::Decision;
        self.grants += 1;
        match decision {
            Decision::Unfiltered => self.unfiltered += 1,
            Decision::Unavailable => self.unavailable += 1,
            Decision::Disturbance => self.disturbance += 1,
            Decision::Settling => self.settling += 1,
            Decision::Bypass => self.bypass += 1,
            Decision::Turn => self.turn += 1,
            Decision::Steady {
                wing_hold,
                helm_hold,
            } => {
                self.steady += 1;
                self.wing_hold += u64::from(wing_hold);
                self.helm_hold += u64::from(helm_hold);
            }
        }
        // A trajectory comparison checksum only. The study separately
        // fingerprints source files and ordered output artifacts with SHA-256.
        let mut hash = u64::from(self.command_hash[0]) | (u64::from(self.command_hash[1]) << 32);
        for word in [
            out.issued,
            out.expires,
            out.epoch as u64,
            out.mode as u64,
            out.fault as u64,
            out.sail.to_bits() as u64,
            out.rudder.to_bits() as u64,
            out.heading.to_bits() as u64,
        ] {
            hash = (hash ^ word).wrapping_mul(1099511628211);
        }
        self.command_hash = [hash as u32, (hash >> 32) as u32];
        if matches!(out.mode, crate::Mode::Avoid) {
            self.avoid += 1;
            self.active_avoid += 1;
            self.longest_avoid = self.longest_avoid.max(self.active_avoid);
        } else {
            self.active_avoid = 0;
        }
        if !out.enabled(out.issued, out.epoch) {
            return;
        }
        self.enabled += 1;
        if previous.enabled(previous.issued, out.epoch) {
            self.wing_command_rad += f64::from((out.sail - previous.sail).abs());
            self.helm_command_rad += f64::from((out.rudder - previous.rudder).abs());
            self.wing_changes += u64::from(out.sail != previous.sail);
            self.helm_changes += u64::from(out.rudder != previous.rudder);
        }
    }
}
