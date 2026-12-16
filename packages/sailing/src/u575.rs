#![no_std]
#![no_main]
//! STM32U575ZI link and bench transport fixture. No connected actuator drivers.
//! SysTick assumes 4 MHz reset MSI, no TrustZone partition. An external bench
//! producer owns RX and publishes V2 raw navigation packets head last. The
//! application owns tail and TX. Mission words and command ABI remain V1.
use blue_sailing::{execute, guidance::*, Controller, Output, Packet, Platform, Record};
#[cfg(feature = "estimation-view")]
use blue_sailing::{CurrentMode, Estimators, TrackingMode, WaveMode};
use core::{
    mem::MaybeUninit,
    ptr::{addr_of, addr_of_mut, read_volatile, write_volatile},
    sync::atomic::{AtomicU32, Ordering},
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

static MILLIS: AtomicU32 = AtomicU32::new(0);
#[cfg(all(feature = "damped", feature = "adaptive"))]
compile_error!("Select one low-power control trial per bench build");
#[exception]
fn SysTick() {
    MILLIS.fetch_add(1, Ordering::Relaxed);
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
        let ms = MILLIS.load(Ordering::Relaxed);
        let value = cortex_m::peripheral::SYST::get_current();
        if ms == MILLIS.load(Ordering::Relaxed) && value != 0 {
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
struct Board;
impl Platform for Board {
    fn now_ms(&self) -> u64 {
        MILLIS.load(Ordering::Relaxed) as u64
    }
    fn receive(&mut self) -> Option<Packet> {
        unsafe {
            let tail = read_volatile(addr_of!(BLUE_IO.tail));
            if tail == read_volatile(addr_of!(BLUE_IO.head)) {
                return None;
            }
            cortex_m::asm::dmb();
            let p = read_volatile(addr_of!(BLUE_IO.packets[(tail % 32) as usize]));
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
    let mut board = Board;
    let mut due = board.now_ms();
    loop {
        if board.now_ms() >= due {
            #[cfg(feature = "bench-timing")]
            let start = cycle_stamp();
            let _out = execute(c, &mut board);
            #[cfg(feature = "bench-timing")]
            record_time(start, due);
            #[cfg(feature = "estimation-view")]
            diagnostics(c, _out.issued);
            due += 100;
        }
        cortex_m::asm::wfi();
    }
}
