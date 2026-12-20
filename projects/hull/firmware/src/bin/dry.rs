#![no_std]
#![no_main]
//! STM32U575ZI linker and instruction-replay *fixture*. No device drivers,
//! GPIO, timer, flash writer, command ingress or actuation. Read the output
//! only after the terminal symbol. Elapsed times here are synthetic.
use blue_vc1_bench::{Bench, fixture::*, state::Journal};
use core::{
    mem::MaybeUninit,
    ptr::{addr_of_mut, write_volatile},
};
use cortex_m_rt::entry;

#[unsafe(no_mangle)]
static mut VC1_EVIDENCE: [u32; 16] = [0; 16];

#[unsafe(no_mangle)]
#[inline(never)]
pub extern "C" fn vc1_done() -> ! {
    loop {
        core::hint::spin_loop()
    }
}
#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    vc1_done()
}

#[inline(never)]
fn setup(storage: &mut MaybeUninit<Bench<Memory>>) -> &mut Bench<Memory> {
    let ledger = Journal::provision(Memory::default(), ID).unwrap();
    storage.write(Bench::new(ledger, GOAL, blue_sailing::sonic::SPAN960, None))
}

#[entry]
fn main() -> ! {
    static mut STATE: MaybeUninit<Bench<Memory>> = MaybeUninit::uninit();
    let bench = setup(STATE);
    let mut receivers = axes();
    let ping = prime(bench);
    let first = capture(bench, &mut receivers, ping, 1);
    let live = bench.step(first.inputs(), None, || first.now);
    let q = live.requests.unwrap();
    let mut second = capture(bench, &mut receivers, q, 2);
    second.head[32] ^= 1;
    second.responses[1] = None;
    let mut input = second.inputs();
    input.water = Some(true);
    let fault = bench.step(input, None, || second.now);
    let words = [
        u32::from_le_bytes(*b"DRY1"),
        live.state.identity.vessel,
        live.state.boot,
        live.sequence,
        live.packets.into(),
        live.faults,
        live.answer.mode as u32,
        live.answer.sail.to_bits(),
        live.answer.rudder.to_bits(),
        live.wind.unwrap().speed.to_bits(),
        u32::from(q[0][5]),
        u32::from(q[1][5]),
        fault.sequence,
        fault.faults,
        u32::from(fault.requests.is_some()),
        fault.state.first_loss_ms as u32,
    ];
    // SAFETY: single writer to the emulator-only result. The observer reads
    // only at vc1_done, with interrupts and all peripheral outputs unused.
    unsafe { write_volatile(addr_of_mut!(VC1_EVIDENCE), words) }
    vc1_done()
}
