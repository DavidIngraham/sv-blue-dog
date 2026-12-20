//! U575ZI mailbox, foreground only. SysTick is the sole writer. A 32-bit
//! millisecond counter wraps in 49.71 days, inside the 90-day design trial.
//! The debugger command ABI continues to carry the low word for short TTLs.
//! Do not call read() from an interrupt that can preempt the writer.
use core::sync::atomic::{AtomicU32, Ordering};

pub(super) struct Millis {
    lo: AtomicU32,
    hi: AtomicU32,
}
impl Millis {
    pub(super) const fn new() -> Self {
        Self {
            lo: AtomicU32::new(0),
            hi: AtomicU32::new(0),
        }
    }

    pub(super) fn tick(&self) {
        self.advance(1)
    }

    fn advance(&self, ticks: u32) {
        let old = self.lo.fetch_add(ticks, Ordering::Relaxed);
        if ticks > u32::MAX - old {
            self.hi.fetch_add(1, Ordering::Release);
        }
    }

    pub(super) fn low(&self) -> u32 {
        self.lo.load(Ordering::Relaxed)
    }

    pub(super) fn read(&self) -> u64 {
        // One preempting wrap is possible in this short foreground read.
        // After that wrap we have another full 2^32 ticks for the low read.
        let before = self.hi.load(Ordering::SeqCst);
        let low = self.lo.load(Ordering::SeqCst);
        let after = self.hi.load(Ordering::SeqCst);
        let low = if before == after { low } else { self.low() };
        (u64::from(after) << 32) | u64::from(low)
    }
}

/// Reject an overwritten unread slot, including at sequence rollover.
pub(super) fn outstanding(head: u32, tail: u32) -> Option<u32> {
    let n = head.wrapping_sub(tail);
    (n <= 32).then_some(n)
}

#[cfg(test)]
mod test {
    use super::*;

    #[test]
    fn clock_90_day_accelerated_schedule() {
        const DAY: u64 = 86_400_000;
        let t = Millis::new();
        let mut grants = 0;
        // Advance in minutes away from rollover, with virtual 100ms due
        // times computed on the extended clock. Check every tick near wrap.
        for minute in 0..(90 * 1440) {
            let start = minute * 60_000;
            if t.low().checked_add(60_000).is_none() {
                for delta in 1..=60_000 {
                    t.tick();
                    assert_eq!(t.read(), start + delta);
                    grants += u64::from(t.read().is_multiple_of(100));
                }
            } else {
                t.advance(60_000);
                grants += (t.read() - start) / 100;
            }
            assert_eq!(t.read(), start + 60_000);
        }
        assert_eq!(t.read(), 90 * DAY);
        assert_eq!(grants, 77_760_000);
        assert_eq!(t.low(), 3_481_032_704);
        assert_eq!(Millis::new().read(), 0);
    }

    #[test]
    fn mailbox_limit_survives_wrapping_indices() {
        let tail = u32::MAX - 15;
        assert_eq!(outstanding(tail, tail), Some(0));
        assert_eq!(outstanding(16, tail), Some(32));
        assert_eq!(outstanding(17, tail), None);
        assert_eq!(outstanding(1, 2), None);
    }
}
