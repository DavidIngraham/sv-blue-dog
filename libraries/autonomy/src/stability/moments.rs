//! Installation-only force maps used by the pilot. No live actuator or sea state.
use super::{unit, Rig};
use libm::{atan2f, hypotf};
use serde::{Deserialize, Serialize};

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct MomentStudy {
    pub blade_slope: f32,
    /// Enable the revised model for selection. Otherwise run it in shadow.
    pub apply: bool,
    /// Compare both predictors on the same issued command, after selection.
    pub audit: bool,
    /// Keep the progress pilot's ordinary command search until the revised
    /// forecast detects that the rudder alone cannot make the turn.
    #[serde(default, skip_serializing_if = "core::ops::Not::not")]
    pub turn_only: bool,
}

/// Installed yaw load coefficients. Rows every two degrees around the wing
/// shaft are chord-frame forces and shaft torque divided by speed squared.
pub struct Appendages {
    pub wing: [[f32; 3]; 180],
    pub water: f32,
    pub lift_limit: f32,
    pub induced: f32,
    pub broadside: f32,
    pub slope: f32,
}

impl Appendages {
    /// Relative wind and shaft angle are body FLU, positive yaw to port.
    pub(super) fn sail(&self, rig: Rig, shaft: f32, u: f32, v: f32) -> f32 {
        let (c, s) = unit(shaft);
        let index = (atan2f(v * c - u * s, u * c + v * s).to_degrees() + 180.) * 0.5;
        let i = index as usize;
        let row = self.wing[i % 180];
        let next = self.wing[(i + 1) % 180];
        let [fx, fy, torque]: [f32; 3] =
            core::array::from_fn(|k| row[k] + (index - i as f32) * (next[k] - row[k]));
        (u * u + v * v) * ((s * fx + c * fy) * rig.height * rig.moment_ratio + torque)
    }

    /// Water velocity of the submerged blade center relative to mean current.
    /// Account for omega cross r at the stern. A turn into the blade's
    /// direction can cancel its incidence or even reverse the force.
    pub(super) fn rudder(
        &self,
        rig: Rig,
        helm: f32,
        wet: f32,
        surge: f32,
        sway: f32,
        rates: [f32; 3],
        dt: f32,
    ) -> f32 {
        let depth = rig.root + rig.blade * (1. - 0.5 * wet);
        let [roll, pitch, yaw] = rates;
        let x = surge - depth * pitch;
        let y = sway + depth * roll - rig.stern * yaw;
        let speed = hypotf(x, y);
        if speed < 1e-5 || wet <= 0. {
            return 0.;
        }
        let (c, s) = unit(helm);
        let sin = (y * c + x * s) / speed;
        let cos = (x * c - y * s) / speed;
        let cl = (self.slope * sin * cos).clamp(-self.lift_limit, self.lift_limit);
        let cd = 0.012 + self.induced * cl * cl + self.broadside * sin.powi(4);
        // During a tick the helm turns the stern into the relative flow.
        // Linearize the resisting torque in yaw rate at small incidence,
        // then solve the midpoint response implicitly. This reduces the
        // fixed-hull estimate most at high speed and small yaw inertia.
        let damping = self.water * self.slope * wet * rig.stern.powi(2) * x.abs();
        let response = 1. / (1. + 0.5 * dt * damping / rig.iz);
        response * self.water * rig.stern * wet * speed * (cd * y + cl * x)
    }
}

/// Two forecast checkpoints on a funded, fixed target. Each column pair
/// is wing then rudder. Time is relative to the command in milliseconds.
#[derive(Clone, Copy, Default, Serialize)]
pub struct Prediction {
    pub ms: u64,
    pub shaft: [f32; 2],
    pub nm: [f32; 2],
}
pub type Trace = [Prediction; 2];
