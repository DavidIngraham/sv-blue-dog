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
                || self.changes.iter().any(|e| {
                    !e.valid()
                        || e.at_ms % period != 0
                        || e.at_ms >= self.scenario.seconds.saturating_mul(1000)
                })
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

    pub(super) fn check_change(&self, helm: Helm) -> Result<Change, &'static str> {
        let period = self.c.control_ms;
        let change = Change {
            at_ms: (self.elapsed / period + 1) * period,
            helm,
        };
        if self.terminal.is_some()
            || self.job.leg.is_some()
            || self.job.bench_trace
            || !change.valid()
            || (!self.interactive && change.at_ms >= self.world.scenario.seconds * 1000)
        {
            return Err("Cannot steer this trial at the next grant");
        }
        Ok(change)
    }

    pub(super) fn schedule(&mut self, helm: Helm) -> Result<Change, &'static str> {
        let change = self.check_change(helm)?;
        self.job.changes.truncate(self.next_change);
        self.job.changes.push(change);
        self.arrived = false;
        Ok(change)
    }
    pub(super) fn apply_changes(&mut self) {
        if let Some(change) = self.job.changes.get(self.next_change) {
            if change.at_ms == self.elapsed {
                self.ctrl.helm = change.helm;
                self.next_change += 1;
            }
        }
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
