//! Thumb instruction probe for the real N1 receive producer and wire queue.
//! Runs only in isolated virtual SRAM with a memory writer. No board startup,
//! executor hooks, radio access, interrupt loading or UART transport.
#![no_main]
#![no_std]

use blue_n1::link::WIRE;
use blue_n1::service::{Acquisition, Queue, transmit_one};
use core::{
    future::Future,
    pin::pin,
    task::{Context, Poll, Waker},
};
use cortex_m as _; // Supply the same single-core critical sections as WL33.
use embedded_io_async::{ErrorKind, ErrorType, Write};

type Frames = Queue<4>;
type Receiver = Acquisition<'static, 4>;
const _: () = assert!(size_of::<Receiver>() <= 4096 && size_of::<Frames>() <= 4096);

#[panic_handler]
fn fault(_: &core::panic::PanicInfo) -> ! {
    loop {
        core::hint::spin_loop()
    }
}

/// # Safety
/// Supply two disjoint, aligned 4096-byte regions. Initialize them once.
/// Retain the queue at the same address until emulation ends. Its contents
/// are only accessed through the Embassy interface after initialization.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn n1_queue_reset(rx: *mut Receiver, q: *mut Frames) -> u32 {
    unsafe {
        q.write(Queue::new());
        let Ok(state) = Acquisition::begin(&*q, 1) else {
            return 0;
        };
        rx.write(state);
    }
    1
}

/// The caller owns both the producer and a whole software-owned DMA half.
#[unsafe(no_mangle)]
pub extern "C" fn n1_half(rx: &mut Receiver, cut: u32, block: &[u8; 2048]) -> u32 {
    u32::from(rx.completed(u8::try_from(cut).unwrap_or(0), block).is_ok())
}

/// A health announcement is an independent task, outside the IQ callback.
#[unsafe(no_mangle)]
pub extern "C" fn n1_heartbeat(rx: &mut Receiver) -> u32 {
    u32::from(rx.heartbeat().is_ok())
}

struct Capture<'a> {
    result: &'a mut [u8; WIRE],
    size: usize,
}
impl ErrorType for Capture<'_> {
    type Error = ErrorKind;
}
impl Write for Capture<'_> {
    async fn write(&mut self, buf: &[u8]) -> Result<usize, Self::Error> {
        self.result[self.size..self.size + buf.len()].copy_from_slice(buf);
        self.size += buf.len();
        Ok(buf.len())
    }
    async fn flush(&mut self) -> Result<(), Self::Error> {
        Ok(())
    }
}

/// Return one serialized report length, zero when empty, MAX on a fault.
/// Always-ready sink. Do not extrapolate the measured cost to a UART driver.
#[unsafe(no_mangle)]
pub extern "C" fn n1_pop(q: &Frames, dst: &mut [u8; WIRE]) -> u32 {
    if q.is_empty() {
        return 0;
    }
    let mut out = Capture {
        result: dst,
        size: 0,
    };
    let result = {
        let mut pending = pin!(transmit_one(q, &mut out));
        pending
            .as_mut()
            .poll(&mut Context::from_waker(Waker::noop()))
    };
    match result {
        Poll::Ready(Ok(())) => out.size as u32,
        _ => u32::MAX,
    }
}
