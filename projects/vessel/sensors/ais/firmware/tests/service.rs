//! Host test of the same bounded Embassy queue used for board integration.
use blue_n1::{
    Gap,
    link::{HEALTH, Reader},
    service::{Acquisition, Queue, TxError, transmit_one},
};
use core::{
    future::Future,
    pin::pin,
    task::{Context, Poll, Waker},
};
use embedded_io_async::{ErrorKind, ErrorType, Write};

#[derive(Default)]
struct Serial {
    writes: Vec<u8>,
    fault: u8,
}
impl ErrorType for Serial {
    type Error = ErrorKind;
}
impl Write for Serial {
    async fn write(&mut self, bytes: &[u8]) -> Result<usize, Self::Error> {
        match self.fault {
            1 => return Err(ErrorKind::Other),
            2 => return Ok(0),
            3 => return Ok(bytes.len() + 1),
            4 if !self.writes.is_empty() => core::future::pending().await,
            _ => (),
        }
        self.writes.push(bytes[0]);
        Ok(1)
    }
    async fn flush(&mut self) -> Result<(), Self::Error> {
        if self.fault == 5 {
            Err(ErrorKind::Other)
        } else {
            Ok(())
        }
    }
}

fn tick<T>(f: impl Future<Output = T>) -> Poll<T> {
    pin!(f).poll(&mut Context::from_waker(Waker::noop()))
}

#[test]
fn partial_write_flush_and_cancellation_invalidate_the_acquisition() {
    for fault in 1..=5 {
        let q = Queue::<2>::new();
        let mut rx = Acquisition::begin(&q, 1).unwrap();
        rx.heartbeat().unwrap();
        let mut tx = Serial {
            fault,
            ..Default::default()
        };
        let r = tick(transmit_one(&q, &mut tx));
        match fault {
            4 => assert_eq!(r, Poll::Pending),
            2 | 3 => assert_eq!(r, Poll::Ready(Err(TxError::NoProgress))),
            _ => assert_eq!(r, Poll::Ready(Err(TxError::Wire(ErrorKind::Other)))),
        }
        assert!(q.is_empty() && !rx.active());
        assert_eq!(rx.completed(1, &[0; 2048]), Err(Gap::Incomplete));
        assert!(Acquisition::begin(&q, 1).is_err());
    }
}

#[test]
fn retired_producer_and_pending_uart_cannot_invalidate_the_new_epoch() {
    let q = Queue::<2>::new();
    assert!(Acquisition::begin(&q, 0).is_err());
    let mut rx = Acquisition::begin(&q, 9).unwrap();
    let mut old = Serial {
        fault: 4,
        ..Default::default()
    };
    {
        let mut send = Box::pin(transmit_one(&q, &mut old));
        assert!(
            send.as_mut()
                .poll(&mut Context::from_waker(Waker::noop()))
                .is_pending()
        );
        let owner = Acquisition::begin(&q, 10).unwrap();
        rx.invalidate();
        drop(rx);
        drop(send);
        assert!(owner.active());
        assert!(Acquisition::begin(&q, 9).is_err());
        let mut tx = Serial::default();
        assert_eq!(tick(transmit_one(&q, &mut tx)), Poll::Ready(Ok(())));
        let mut reader = Reader::default();
        for (i, &b) in tx.writes.iter().enumerate() {
            let r = reader.push(b).unwrap();
            if i + 1 == tx.writes.len() {
                let r = r.unwrap();
                assert_eq!((r.epoch, r.sequence, r.channel), (10, 0, HEALTH))
            } else {
                assert!(r.is_none())
            }
        }
    }
    assert!(q.is_empty());
    assert!(Acquisition::begin(&q, 10).is_err());
    let mut final_owner = Acquisition::begin(&q, u32::MAX).unwrap();
    final_owner.heartbeat().unwrap();
    assert_eq!(final_owner.heartbeat(), Err(Gap::Overflow));
    assert!(!final_owner.active() && q.is_empty());
    assert!(Acquisition::begin(&q, 1).is_err());
}
