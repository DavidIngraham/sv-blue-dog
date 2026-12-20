//! Host-emulator ABI only. No startup, radio, flash installer or UART driver.
#![no_std]
#![no_main]
use blue_n1::{Decode, Receiver};
use core::ffi::c_void;
type Sink = extern "C" fn(*mut c_void, u32, u32, *const u8, usize);

const _: () = assert!(size_of::<Receiver>() <= 8192);
#[panic_handler]
fn fail(_: &core::panic::PanicInfo) -> ! {
    loop {
        core::hint::spin_loop()
    }
}

/// # Safety
/// The harness supplies exclusive, aligned storage for a Receiver at the
/// start of its RAM region. Never dereference it before this initialization.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn n1_reset(rx: *mut Receiver) {
    unsafe { rx.write(Receiver::new()) }
}

/// # Safety
/// Only the test harness may call this. rx must be initialized, data must
/// be readable for bytes and the synchronous sink must never retain a packet.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn n1_radio_buffer(
    rx: &mut Receiver,
    cut: u32,
    data: *const u8,
    bytes: usize,
    sink: Sink,
    user: *mut c_void,
) -> i32 {
    let block = unsafe { core::slice::from_raw_parts(data, bytes) };
    i32::from(
        rx.feed(
            u8::try_from(cut).unwrap_or(0),
            block,
            &mut |ch, index, p| sink(user, ch.into(), index, p.as_ptr(), p.len()),
        )
        .is_ok(),
    )
}
