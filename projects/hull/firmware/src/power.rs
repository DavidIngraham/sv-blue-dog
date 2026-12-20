//! PS1 bench contract, one protected bank. No actuators, GPIO, selectors or
//! watchdog servicing. These checks cannot energize anything.
use crate::ps1::*;

/// Exact, unsigned microvolts after conversion. A missing or over-range
/// conversion has valid=false and carries no evidence.
#[derive(Clone, Copy, Debug, Default)]
pub struct Bank {
    pub at_ms: u64,
    pub minimum_cell_uv: u32,
    pub bus_uv: u32,
    pub valid: bool,
    pub protection_healthy: bool,
    pub loaded: bool,
    pub isolated_or_reset: bool,
    pub stage_failed: bool,
}

/// The counter store must make the increment durable before returning Ok.
/// Any ambiguity (including failed readback) blocks another attempt.
pub trait Attempts {
    fn failed_starts(&self) -> Option<u8>;
    fn increment(&mut self) -> Option<u8>;
}

#[derive(Default)]
pub struct Supply {
    last: Option<u64>,
    loaded_since: Option<u64>,
    qualified: bool,
    failed: bool,
    count: Option<u8>,
}

impl Supply {
    /// Apply SupplyQualified at the bench poll cadence. Never fill a missed
    /// interval with extrapolated voltage. A held failed stage counts once.
    pub fn sample(&mut self, now: u64, b: Bank, journal: &mut impl Attempts) -> bool {
        let prior = journal.failed_starts();
        let count = if b.stage_failed && !self.failed {
            journal.increment()
        } else {
            prior
        };
        let persisted = prior.is_some()
            && self.count.is_none_or(|n| Some(n) == prior)
            && count == prior.and_then(|n| n.checked_add(u8::from(b.stage_failed && !self.failed)));
        self.failed = b.stage_failed;
        self.count = count;
        let fresh = b.valid && now.checked_sub(b.at_ms).is_some_and(|d| d < MAX_AGE_MS);
        let continuous = self
            .last
            .and_then(|last| b.at_ms.checked_sub(last))
            .is_some_and(|d| (1..=POLL_MS).contains(&d));
        let valid = fresh
            && self.last.is_none_or(|last| b.at_ms > last)
            && b.protection_healthy
            && !b.isolated_or_reset
            && !b.stage_failed
            && persisted
            && count.is_some_and(|n| n < ATTEMPTS)
            && b.minimum_cell_uv > CELL_TRIP_UV
            && b.bus_uv > BUS_TRIP_UV;
        if !continuous
            || !valid
            || !b.loaded
            || b.minimum_cell_uv < CELL_RELEASE_UV
            || b.bus_uv < BUS_RELEASE_UV
        {
            self.loaded_since = None;
        }
        if valid && b.loaded && b.minimum_cell_uv >= CELL_RELEASE_UV && b.bus_uv >= BUS_RELEASE_UV {
            self.loaded_since.get_or_insert(b.at_ms);
        }
        self.qualified = valid
            && (continuous && self.qualified
                || self
                    .loaded_since
                    .is_some_and(|start| b.at_ms - start >= LOADED_MS));
        if fresh {
            self.last = Some(self.last.map_or(b.at_ms, |at| at.max(b.at_ms)));
        }
        self.qualified
    }

    pub fn qualified(&self, now: u64) -> bool {
        self.qualified
            && self
                .last
                .and_then(|at| now.checked_sub(at))
                .is_some_and(|d| d < MAX_AGE_MS)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Challenge {
    pub boot: u32,
    pub number: u32,
    pub at_ms: u64,
}

/// One outstanding local rail request, scoped to exactly one owner and
/// boot. Expiration is strict at maximumAgeMs. Time rollback burns the lease.
#[derive(Default)]
pub struct Lease {
    boot: u32,
    number: u32,
    pending: Option<Challenge>,
    serial: u32,
    last_ok: Option<u64>,
    last_time: u64,
    stopped: bool,
}

impl Lease {
    pub fn new(boot: u32) -> Self {
        Self {
            boot,
            stopped: boot == 0,
            ..Self::default()
        }
    }
    fn monotone(&mut self, now: u64) -> bool {
        self.stopped |= self.boot == 0 || now < self.last_time;
        self.last_time = now;
        !self.stopped
    }
    pub fn challenge(&mut self, now: u64) -> Option<Challenge> {
        if !self.monotone(now) {
            return None;
        }
        self.pending = None;
        let Some(n) = self.number.checked_add(1) else {
            self.stopped = true;
            return None;
        };
        self.number = n;
        self.pending = Some(Challenge {
            boot: self.boot,
            number: n,
            at_ms: now,
        });
        self.pending
    }
    pub fn accept(
        &mut self,
        echo: Challenge,
        serial: u32,
        valid_frame: bool,
        local_owner: bool,
        now: u64,
    ) -> bool {
        if self.monotone(now)
            && local_owner
            && valid_frame
            && serial > self.serial
            && Some(echo) == self.pending
            && now.checked_sub(echo.at_ms).is_some_and(|d| d < MAX_AGE_MS)
        {
            self.pending = None;
            self.last_ok = Some(now);
            self.serial = serial;
            true
        } else {
            false
        }
    }
    pub fn live(&mut self, now: u64) -> bool {
        self.monotone(now) && self.last_ok.is_some_and(|t| now - t < MAX_AGE_MS)
    }
}

/// PS1 DriveEligible inputs other than the independently tracked lease and
/// supply. Under the bench configuration this is *only* a dry-run screen.
#[derive(Clone, Copy, Default)]
pub struct Conditions {
    pub hardware_healthy: bool,
    pub local_run_loop: bool,
    pub trip_latch_clear: bool,
    pub commissioned: bool,
    pub exclusive_owner: bool,
    pub actuator_ready: bool,
    pub motion_permission: bool,
    pub service_or_update: bool,
}
impl Conditions {
    pub fn dry_eligible(self, supply: &Supply, lease: &mut Lease, now: u64) -> bool {
        let fresh = lease.live(now);
        self.hardware_healthy
            && self.local_run_loop
            && self.trip_latch_clear
            && self.commissioned
            && self.exclusive_owner
            && self.actuator_ready
            && self.motion_permission
            && !self.service_or_update
            && fresh
            && supply.qualified(now)
    }
}
