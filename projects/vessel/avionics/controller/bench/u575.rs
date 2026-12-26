#![no_std]
#![no_main]
//! STM32U575ZI link and bench transport fixture. No connected actuator drivers.
//! SysTick assumes 4 MHz reset MSI, no TrustZone partition. An external bench
//! producer owns RX and publishes V2 raw navigation packets head last. The
//! application owns tail and TX. Mission words and command ABI remain V1.
#[cfg(not(feature = "region-bench"))]
use blue_sailing::execute;
use blue_sailing::{guidance::*, Controller, Output, Packet, Platform, Record};
#[path = "../../../../../libraries/autonomy/src/board_time.rs"]
mod board_time;
#[cfg(feature = "region-bench")]
#[path = "../../../../../libraries/autonomy/src/region_bench.rs"]
mod region_bench;
#[cfg(feature = "estimation-view")]
use blue_sailing::{CurrentMode, Estimators, TrackingMode, WaveMode};
use core::{
    mem::MaybeUninit,
    ptr::{addr_of, addr_of_mut, read_volatile, write_volatile},
};
use cortex_m::peripheral::syst::SystClkSource;
use cortex_m_rt::{entry, exception};

#[cfg(any(
    all(
        feature = "estimation-trial",
        any(
            feature = "trial-wave",
            feature = "monitor-wave",
            feature = "trial-tracking",
            feature = "guarded-tracking",
            feature = "trial-current"
        )
    ),
    all(feature = "monitor-wave", feature = "trial-wave"),
    all(feature = "trial-tracking", feature = "guarded-tracking")
))]
compile_error!(
    "Use either the original joint estimation trial or one selector per estimator family"
);

static MILLIS: board_time::Millis = board_time::Millis::new();
#[cfg(all(feature = "damped", feature = "adaptive"))]
compile_error!("Select one low-power control trial per bench build");
#[exception]
fn SysTick() {
    MILLIS.tick();
}
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    loop {
        cortex_m::asm::udf()
    }
}

#[repr(C)]
struct Mailbox {
    head: u32,
    tail: u32,
    packets: [Packet; 32],
    // ABI v1 bench mission word block. epoch, goal m, corridor m, reserve Wh,
    // policy (0=line,1=ensemble), permitted lateral limit m after margin,
    // authorized fresh bench mission magic written last.
    config: [u32; 7],
    tx: [u32; 10],
    serial: u32,
}
#[no_mangle]
static mut BLUE_IO: Mailbox = unsafe { core::mem::zeroed() };

// Optional debugger record, single writer, inspect while halted. Reuse
// SysTick's existing 4 MHz clock. No new timers or debug access assumed.
#[cfg(feature = "bench-timing")]
#[no_mangle]
static mut BLUE_TIMING: [u32; 8] = [0; 8];

#[cfg(feature = "bench-timing")]
fn cycle_stamp() -> Option<u32> {
    // Never let a missing counter or repeated rollover block dispatch.
    for _ in 0..3 {
        let ms = MILLIS.low();
        let value = cortex_m::peripheral::SYST::get_current();
        if ms == MILLIS.low() && value != 0 {
            return Some(ms.wrapping_mul(4000).wrapping_add(4000 - value));
        }
    }
    None
}

#[cfg(feature = "bench-timing")]
fn record_time(start: Option<u32>, due: u64) {
    let stop = cycle_stamp();
    // Single writer. Do not expose these measurements to the controller.
    let mut r = unsafe { read_volatile(addr_of!(BLUE_TIMING)) };
    r[0] = 1;
    r[1] = r[1].wrapping_add(1);
    if let (Some(start), Some(stop)) = (start, stop) {
        let cycles = stop.wrapping_sub(start);
        let response = stop.wrapping_sub((due as u32).wrapping_mul(4000));
        r[2] = cycles;
        r[3] = r[3].max(cycles);
        r[4] = response;
        r[5] = r[5].max(response);
        r[6] = r[6].saturating_add(u32::from(response >= 400000));
    } else {
        r[2] = u32::MAX;
        r[4] = u32::MAX;
        r[7] = r[7].saturating_add(1);
    }
    unsafe {
        write_volatile(addr_of_mut!(BLUE_TIMING), r);
    }
}
// Optional read-only debugger view. Inspect only while halted. Separate from
// the unchanged command mailbox, no authority or transport side effects.
#[cfg(feature = "estimation-view")]
#[no_mangle]
static mut BLUE_ESTIMATE: [u32; 16] = [0; 16];

#[cfg(feature = "estimation-view")]
fn diagnostics(c: &Controller, now: u64) {
    let b = c.inputs.at(now);
    let mut data = [0; 16];
    data[0] = 1;
    data[1] = now as u32;
    data[2] = u32::from(b.nav_valid);
    data[3] = b.nav_at_ms as u32;
    if let (Some(z), Some(f)) = (b.heave_m(now), b.encounter) {
        data[2] |= 2;
        data[4] = f.at_ms as u32;
        data[5] = z.to_bits();
        data[6] = b.heave_sigma_m.to_bits();
        data[7] = f.through_ms as u32;
        data[8] = f.displacement_m.to_bits();
        data[9] = f.sigma_m.to_bits();
    }
    if let Some(flow) = b.current {
        data[2] |= 4;
        data[10] = flow.at_ms as u32;
        data[11] = flow.east_mps.to_bits();
        data[12] = flow.north_mps.to_bits();
        data[13] = flow.sigma_mps.to_bits();
    }
    let report = c.contacts(now);
    data[14] = report.tracks.iter().flatten().count() as u32;
    data[15] = u32::from(report.aligned);
    // This is the only writer. No interrupt or control path reads it.
    unsafe {
        write_volatile(addr_of_mut!(BLUE_ESTIMATE), data);
    }
}
struct Board {
    remaining: u32,
}
impl Board {
    fn snapshot(&mut self) -> bool {
        // Only read slots already published when the grant began. Publication
        // while draining is deferred to the next grant. Never drain a ring
        // whose producer has overwritten an unread entry.
        let count = unsafe {
            board_time::outstanding(
                read_volatile(addr_of!(BLUE_IO.head)),
                read_volatile(addr_of!(BLUE_IO.tail)),
            )
        };
        self.remaining = count.unwrap_or(0);
        count.is_some()
    }
}
impl Platform for Board {
    fn now_ms(&self) -> u64 {
        MILLIS.read()
    }
    fn receive(&mut self) -> Option<Packet> {
        unsafe {
            let tail = read_volatile(addr_of!(BLUE_IO.tail));
            if self.remaining == 0 {
                return None;
            }
            self.remaining -= 1;
            cortex_m::asm::dmb();
            let p = read_volatile(addr_of!(BLUE_IO.packets[(tail % 32) as usize]));
            cortex_m::asm::dmb();
            write_volatile(addr_of_mut!(BLUE_IO.tail), tail.wrapping_add(1));
            Some(p)
        }
    }
    fn dispatch(&mut self, c: Output, r: Record) {
        unsafe {
            let n = read_volatile(addr_of!(BLUE_IO.serial));
            write_volatile(
                addr_of_mut!(BLUE_IO.tx),
                [
                    1,
                    c.epoch,
                    c.issued as u32,
                    c.expires as u32,
                    c.mode as u32,
                    c.sail.to_bits(),
                    c.rudder.to_bits(),
                    r.abort as u32,
                    r.lost as u32,
                    r.finished as u32,
                ],
            );
            cortex_m::asm::dmb();
            write_volatile(addr_of_mut!(BLUE_IO.serial), n.wrapping_add(1));
        }
    }
}

#[entry]
fn main() -> ! {
    // cortex-m-rt gives this entry point a unique &'static mut reference.
    // The history and covariance live in SRAM1, outside the interrupt stack.
    static mut STATE: MaybeUninit<Controller> = MaybeUninit::uninit();
    let mut tick = cortex_m::Peripherals::take().unwrap().SYST;
    tick.set_clock_source(SystClkSource::Core);
    tick.set_reload(3999);
    tick.clear_current();
    tick.enable_interrupt();
    tick.enable_counter();
    // On reset remain inhibited. No presumed durable permission or automatic rearm.
    #[cfg(feature = "region-bench")]
    region_bench::reset();
    // SAFETY: the bench producer writes config only after boot. Discard
    // retained grant and queue indices before enabling either protocol.
    unsafe {
        write_volatile(addr_of_mut!(BLUE_IO.head), 0);
        write_volatile(addr_of_mut!(BLUE_IO.tail), 0);
        write_volatile(addr_of_mut!(BLUE_IO.config), [0; 7]);
    }
    cortex_m::asm::dmb();
    let (epoch, goal, policy) = loop {
        let [e, x, y, r, p, l, key] = unsafe { read_volatile(addr_of!(BLUE_IO.config)) };
        let limit = f32::from_bits(l);
        let (end, corridor, reserve) = (f32::from_bits(x), f32::from_bits(y), f32::from_bits(r));
        if key == 0x42444c31
            && e > 0
            && (5.0..=500.).contains(&end)
            && (3.0..=40.).contains(&corridor)
            && (1.0..=5000.).contains(&reserve)
            && p <= 1
            && limit.is_finite()
            && limit > corridor
        {
            unsafe {
                write_volatile(addr_of_mut!(BLUE_IO.config[6]), 0);
            }
            break (
                e,
                Intent {
                    end,
                    corridor,
                    limit,
                    reserve,
                },
                p,
            );
        }
        cortex_m::asm::wfi();
    };
    control_loop(initialize(STATE, epoch, goal, policy))
}

// Keep any temporary construction frame off the live estimator call chain.
#[inline(never)]
fn initialize(
    storage: &'static mut MaybeUninit<Controller>,
    epoch: u32,
    goal: Intent,
    policy: u32,
) -> &'static mut Controller {
    let mut c = Controller::new(
        epoch,
        Some(Record::default()),
        goal,
        if policy == 1 { ensemble } else { line },
    );
    // Bench-only build variant. The mailbox still carries encoder radians.
    if cfg!(feature = "economy") && policy == 0 {
        c = c.with_economy(1.45);
        // Optional packet replay fixture. The V2 producer must supply all
        // four measured reciprocal edges. A legacy vector cannot arm it.
        #[cfg(feature = "w1g-bench")]
        {
            c.inputs.sonic.mount = Some(blue_sailing::sonic::SPAN960);
        }
        #[cfg(feature = "drive-health")]
        {
            c = c.with_drive_health();
        }
        if cfg!(feature = "damped") {
            c = c.with_low_power_control(blue_sailing::LowPowerControl::Damped);
        }
        if cfg!(feature = "adaptive") {
            c = c.with_low_power_control(blue_sailing::LowPowerControl::Adaptive);
        }
    } else if cfg!(feature = "predictive") && policy == 0 {
        c = c.with_predictive(1.45);
    } else if cfg!(feature = "upwind") && policy == 0 {
        // Fixed test fixture rate. No new mission words or arming authority.
        c = c.with_upwind(0.85);
    } else if cfg!(feature = "crescent") {
        c = c.with_crescent();
    }
    #[cfg(feature = "estimation-view")]
    {
        let modes = if cfg!(feature = "estimation-trial") {
            Estimators::trial()
        } else {
            Estimators {
                wave: if cfg!(feature = "monitor-wave") {
                    WaveMode::Monitor
                } else if cfg!(feature = "trial-wave") {
                    WaveMode::Trial
                } else {
                    WaveMode::Baseline
                },
                tracking: if cfg!(feature = "guarded-tracking") {
                    TrackingMode::Guarded
                } else if cfg!(feature = "trial-tracking") {
                    TrackingMode::Trial
                } else {
                    TrackingMode::Baseline
                },
                current: if cfg!(feature = "trial-current") {
                    CurrentMode::Trial
                } else {
                    CurrentMode::Baseline
                },
            }
        };
        c = c.with_estimators(modes);
    }
    storage.write(c)
}

#[inline(never)]
fn control_loop(c: &'static mut Controller) -> ! {
    let mut board = Board { remaining: 0 };
    #[cfg(feature = "region-bench")]
    let (media, track, policy, mut nav) = {
        // The sole writer before the guard loop. Never allocated on the ISR stack.
        static mut SEARCH: blue_sailing::region::Search = blue_sailing::region::Search::EMPTY;
        static mut TRACK: MaybeUninit<core::cell::RefCell<blue_sailing::region::Passage>> =
            MaybeUninit::uninit();
        // SAFETY: unique entry from main, never shared or reentered by interrupts.
        let (search, track) = unsafe { (&mut *addr_of_mut!(SEARCH), &mut *addr_of_mut!(TRACK)) };
        region_bench::load(c.goal.end, search, track).unwrap_or_else(|_| region_bench::inhibit())
    };
    #[cfg(feature = "region-bench")]
    let chart = blue_sailing::geography::Chart::regional(&media, track, policy)
        .unwrap_or_else(|| region_bench::inhibit());
    let mut due = board.now_ms();
    loop {
        let actual = board.now_ms();
        if actual >= due {
            if actual - due >= 100 {
                c.inhibit(blue_sailing::Fault::Deadline);
                due = actual;
            }
            if !board.snapshot() {
                c.inhibit(blue_sailing::Fault::Safety);
            }
            #[cfg(feature = "bench-timing")]
            let start = cycle_stamp();
            #[cfg(not(feature = "region-bench"))]
            let _out = execute(c, &mut board);
            #[cfg(feature = "region-bench")]
            let _out = blue_sailing::execute_chart(c, &mut board, Some((&mut nav, &chart)));
            #[cfg(feature = "bench-timing")]
            record_time(start, due);
            #[cfg(feature = "estimation-view")]
            diagnostics(c, _out.issued);
            due += 100;
        }
        cortex_m::asm::wfi();
    }
}
