//! Embassy SPSC use of a bounded channel. Keep the UART independent of the
//! 4.096 ms radio deadline. Only the capture task produces observations.
//! A wire error must cancel the producer and start a new clock epoch.
use crate::{
    Decode, Gap, Receiver,
    link::{HEALTH, Record, WIRE},
};
use core::cell::Cell;
use embassy_sync::{
    blocking_mutex::{Mutex, raw::CriticalSectionRawMutex},
    channel::Channel,
};
use embedded_io_async::Write;
struct Packet {
    epoch: u32,
    wire: [u8; WIRE],
    length: usize,
}
/// The queue owns a sticky lease. UART loss and cancellation invalidate the
/// producer, including a stale producer still running an RX-half callback.
/// A critical section guards only queue operations, never DSP or a write.
pub struct Queue<const N: usize> {
    items: Channel<CriticalSectionRawMutex, Packet, N>,
    state: Mutex<CriticalSectionRawMutex, Cell<(u32, bool)>>,
}
impl<const N: usize> Default for Queue<N> {
    fn default() -> Self {
        Self::new()
    }
}
impl<const N: usize> Queue<N> {
    pub const fn new() -> Self {
        assert!(N > 0);
        Self {
            items: Channel::new(),
            state: Mutex::new(Cell::new((0, false))),
        }
    }
    pub fn is_empty(&self) -> bool {
        self.items.is_empty()
    }
    fn active(&self, epoch: u32) -> bool {
        self.state.lock(|s| s.get() == (epoch, true))
    }
    fn begin(&self, epoch: u32) -> Result<(), Gap> {
        self.state.lock(|s| {
            if epoch <= s.get().0 {
                return Err(Gap::Incomplete);
            }
            self.items.clear();
            s.set((epoch, true));
            Ok(())
        })
    }
    fn revoke(&self, epoch: u32) {
        self.state.lock(|s| {
            if s.get().0 == epoch {
                s.set((epoch, false));
                self.items.clear();
            }
        })
    }
    fn send(&self, p: Packet) -> Result<(), Gap> {
        self.state.lock(|s| {
            if s.get() != (p.epoch, true) {
                return Err(Gap::Incomplete);
            }
            self.items.try_send(p).map_err(|_| Gap::Overflow)
        })
    }
}
pub struct Acquisition<'q, const N: usize> {
    queue: &'q Queue<N>,
    decoder: Receiver,
    epoch: u32,
    next: u32,
    valid: bool,
}
impl<'q, const N: usize> Acquisition<'q, N> {
    /// Allocate a unique epoch after startup, timeout or loss of buffer ownership.
    /// Assert the host's time mapping separately before trusting this heartbeat.
    pub fn begin(queue: &'q Queue<N>, epoch: u32) -> Result<Self, Gap> {
        queue.begin(epoch)?;
        let mut s = Self {
            queue,
            epoch,
            decoder: Receiver::new(),
            next: 0,
            valid: true,
        };
        s.heartbeat()?;
        Ok(s)
    }
    pub fn invalidate(&mut self) {
        self.valid = false;
        self.queue.revoke(self.epoch);
        self.decoder = Receiver::new()
    }
    fn enqueue(queue: &Queue<N>, next: &mut u32, record: Record<'_>) -> Result<(), Gap> {
        let mut p = Packet {
            epoch: record.epoch,
            wire: [0; WIRE],
            length: 0,
        };
        p.length = record.write(&mut p.wire).map_err(|_| Gap::Incomplete)?;
        queue.send(p)?;
        *next = next.wrapping_add(1);
        Ok(())
    }
    pub fn heartbeat(&mut self) -> Result<(), Gap> {
        if !self.active() {
            return Err(Gap::Incomplete);
        }
        let r = Record {
            epoch: self.epoch,
            sequence: self.next,
            sample: self.decoder.samples(),
            channel: HEALTH,
            faults: 0,
            payload: &[],
        };
        let result = Self::enqueue(self.queue, &mut self.next, r);
        if result.is_err() {
            self.invalidate()
        }
        result
    }
    /// Pass only a DMA half owned by software. A returned error requires
    /// restarting the acquisition with a new epoch and a fresh heartbeat.
    pub fn completed(&mut self, cut: u8, block: &[u8; 2048]) -> Result<(), Gap> {
        if !self.active() {
            return Err(Gap::Incomplete);
        }
        let mut status = Ok(());
        let r = self
            .decoder
            .feed(cut, block, &mut |channel, sample, payload| {
                if status.is_ok() {
                    let record = Record {
                        epoch: self.epoch,
                        sequence: self.next,
                        sample,
                        channel,
                        faults: 0,
                        payload,
                    };
                    status = Self::enqueue(self.queue, &mut self.next, record)
                }
            });
        let result = r
            .and(status)
            .and_then(|()| self.active().then_some(()).ok_or(Gap::Incomplete));
        if result.is_err() {
            self.invalidate()
        }
        result
    }
    pub fn overload_windows(&self) -> u32 {
        self.decoder.overload_windows()
    }
    pub fn conflicts(&self) -> [u32; 2] {
        self.decoder.conflicts()
    }
    pub fn active(&self) -> bool {
        self.valid && self.queue.active(self.epoch)
    }
}
impl<const N: usize> Drop for Acquisition<'_, N> {
    fn drop(&mut self) {
        self.queue.revoke(self.epoch)
    }
}
#[derive(Debug, PartialEq, Eq)]
pub enum TxError<E> {
    Wire(E),
    NoProgress,
    Revoked,
}
struct InFlight<'a, const N: usize> {
    queue: &'a Queue<N>,
    epoch: u32,
    flushed: bool,
}
impl<const N: usize> Drop for InFlight<'_, N> {
    fn drop(&mut self) {
        if !self.flushed {
            self.queue.revoke(self.epoch)
        }
    }
}
/// Send a complete frame or revoke its capture epoch on failure or future
/// cancellation. The board still needs a bounded UART driver and must
/// quiesce any in-flight DMA before binding the next acquisition epoch.
pub async fn transmit_one<const N: usize, W: Write>(
    queue: &Queue<N>,
    tx: &mut W,
) -> Result<(), TxError<W::Error>> {
    let pkt = queue.items.receive().await;
    let mut pending = InFlight {
        queue,
        epoch: pkt.epoch,
        flushed: false,
    };
    let mut tail = &pkt.wire[..pkt.length];
    while !tail.is_empty() {
        if !queue.active(pkt.epoch) {
            return Err(TxError::Revoked);
        }
        let n = tx.write(tail).await.map_err(TxError::Wire)?;
        if !(1..=tail.len()).contains(&n) {
            return Err(TxError::NoProgress);
        }
        tail = &tail[n..];
    }
    if !queue.active(pkt.epoch) {
        return Err(TxError::Revoked);
    }
    tx.flush().await.map_err(TxError::Wire)?;
    if !queue.active(pkt.epoch) {
        return Err(TxError::Revoked);
    }
    pending.flushed = true;
    Ok(())
}
/// Run as a separate executor task with a board-supplied bounded UART.
/// Propagate partial writes as a fault and flush queued reports on loss.
pub async fn transmit<const N: usize, W: Write>(
    queue: &Queue<N>,
    tx: &mut W,
) -> Result<(), TxError<W::Error>> {
    loop {
        transmit_one(queue, tx).await?
    }
}
