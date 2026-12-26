//! Shared virtual clock and replayable operator events. No renderer, packet
//! serialization or wall clock is needed to advance a score-only job.
use super::*;

#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Change {
    at_ms: u64,
    helm: Helm,
}

impl Change {
    fn valid(self) -> bool {
        match self.helm {
            Helm::Route => true,
            Helm::Hold => false,
            Helm::Manual { rudder, sail } => rudder.abs() <= 0.52 && sail.abs() <= 1.57,
            Helm::Heading { yaw } => yaw.abs() <= core::f32::consts::PI,
        }
    }
}

impl Job {
    pub(super) fn validate_changes(&self, period: u64) -> Result<(), &'static str> {
        if !self.changes.is_empty()
            && (self.leg.is_some()
                || self.bench_trace
                || self
                    .changes
                    .iter()
                    .any(|e| !e.valid() || e.at_ms % period != 0)
                || self.changes.windows(2).any(|w| w[0].at_ms >= w[1].at_ms))
        {
            return Err("Invalid or unauthorized helm schedule");
        }
        Ok(())
    }
}

impl Simulation {
    pub(super) fn advance_to(&mut self, ms: u64) {
        while self.elapsed < ms && self.terminal.is_none() {
            self.advance();
        }
    }

    /// Run the executive on device grant boundaries. Ending a recording
    /// cannot deliver an extra observation or execute another decision.
    pub(super) fn advance_goal(&mut self, goal: &mut loiter::Loiter, target: u64) {
        let period = self.c.control_ms;
        while self.elapsed < target && self.terminal.is_none() {
            let grant = (self.elapsed / period + 1) * period;
            self.advance_to(grant.min(target));
            if self.elapsed >= grant {
                goal.tick(self);
            }
        }
    }

    pub(super) fn check_change(&self, helm: Helm) -> Result<Change, &'static str> {
        let period = self.c.control_ms;
        let change = Change {
            at_ms: (self.elapsed / period + 1) * period,
            helm,
        };
        if self.ctrl.record.finished
            || self.ctrl.record.lost
            || self.ctrl.record.abort != Fault::None
            || !change.valid()
        {
            return Err("Cannot steer this vessel at the next grant");
        }
        Ok(change)
    }

    pub(super) fn schedule(&mut self, order: LocalOrder) -> Result<Change, &'static str> {
        let change = self.check_change(order.helm)?;
        self.job.changes.truncate(self.next_change);
        self.job.changes.push(change);
        self.scheduled_order = Some(order);
        self.arrived = false;
        Ok(change)
    }
    pub(super) fn apply_changes(&mut self) {
        if let Some(change) = self.job.changes.get(self.next_change) {
            if change.at_ms == self.elapsed {
                self.io.local_order = Some(self.scheduled_order.take().unwrap_or(LocalOrder {
                    helm: change.helm,
                    route_distance_m: None,
                    finish_mission: true,
                }));
                self.next_change += 1;
            }
        }
    }

    pub(super) fn stop_device(&mut self) {
        self.job.changes.truncate(self.next_change);
        self.scheduled_order = None;
        self.arrived = false;
        if let Some(trip) = &mut self.trip {
            trip.cancel();
        }
        self.navigator.log.route = Default::default();
        self.navigator.log.return_route = Default::default();
        self.navigator.log.projection = None;
        self.navigator.log.return_wh = 0.;
        self.navigator.log.outward_wh = 0.;
        self.navigator.set_mission_deadline(None);
        self.stats.steady_since = None;
        self.io.now = self.elapsed;
        self.io.local_order = Some(LocalOrder {
            helm: Helm::Hold,
            route_distance_m: None,
            finish_mission: false,
        });
        apply_local_order(&mut self.ctrl, &mut self.io);
    }
}

#[test]
fn limits() {
    for (rudder, sail, valid) in [(0.52, -1.57, true), (-0.53, 0., false), (0., 1.58, false)] {
        assert_eq!(
            Change {
                at_ms: 100,
                helm: Helm::Manual { rudder, sail }
            }
            .valid(),
            valid
        );
    }
}
