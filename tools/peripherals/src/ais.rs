//! Synthetic baseband and UART parity. Compare every emitted sample, channel
//! and payload against each of the four unmodified historical receiver profiles.
use blue_n1::{
    Decode, Gap, Lean, Wide,
    link::{HEALTH, Reader, Record, WIRE},
    service::{Acquisition, Queue},
};
use std::{
    f64::consts::{PI, TAU},
    ffi::c_void,
};

type Reports = Vec<(u8, u32, Vec<u8>)>;
type Sink = extern "C" fn(*mut c_void, u32, u32, *const u8, usize);
type Read = unsafe extern "C" fn(*mut c_void, u32, *const u8, usize, Sink, *mut c_void) -> i32;
type Reset = unsafe extern "C" fn(*mut c_void);
#[repr(C, align(8))]
struct Opaque([u8; 8192]);

#[repr(C)]
struct CRecord {
    epoch: u32,
    seq: u32,
    sample: u32,
    channel: u8,
    faults: u8,
    payload: *const u8,
    length: usize,
}
unsafe extern "C" {
    fn n1_write(dst: *mut u8, r: &CRecord) -> usize;
    fn lean_n1_reset(r: *mut c_void);
    fn legacy_n1_reset(r: *mut c_void);
    fn wide_n1_reset(r: *mut c_void);
    fn fixed_n1_reset(r: *mut c_void);
    fn lean_n1_radio_buffer(
        r: *mut c_void,
        cut: u32,
        b: *const u8,
        n: usize,
        s: Sink,
        u: *mut c_void,
    ) -> i32;
    fn legacy_n1_radio_buffer(
        r: *mut c_void,
        cut: u32,
        b: *const u8,
        n: usize,
        s: Sink,
        u: *mut c_void,
    ) -> i32;
    fn wide_n1_radio_buffer(
        r: *mut c_void,
        cut: u32,
        b: *const u8,
        n: usize,
        s: Sink,
        u: *mut c_void,
    ) -> i32;
    fn fixed_n1_radio_buffer(
        r: *mut c_void,
        cut: u32,
        b: *const u8,
        n: usize,
        s: Sink,
        u: *mut c_void,
    ) -> i32;
}
extern "C" fn log(user: *mut c_void, c: u32, index: u32, data: *const u8, len: usize) {
    // SAFETY: synchronous callback from n1_radio_buffer, owned destination and
    // C payload borrowed only for the duration of this call.
    unsafe {
        (*user.cast::<Reports>()).push((
            c as u8,
            index,
            std::slice::from_raw_parts(data, len).to_vec(),
        ))
    }
}

// Independent noiseless, continuous-phase two-level fixture. Includes HDLC
// stuffing, X.25 frame check and deliberate corruption. No transmit path.
fn signal(kind: u8, channel: usize, offset: f64, corrupt: bool) -> Vec<[f64; 2]> {
    let mut payload = vec![kind << 2];
    payload.extend(
        [255, 0, 15, 137, 3]
            .into_iter()
            .cycle()
            .take(if kind == 19 { 38 } else { 20 }),
    );
    let mut crc = 0xffffu16;
    for b in &payload {
        crc ^= u16::from(*b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ if crc & 1 != 0 { 0x8408 } else { 0 }
        }
    }
    payload.extend((!crc ^ u16::from(corrupt)).to_le_bytes());
    let mut bits = "01".repeat(12);
    bits.push_str("01111110");
    let mut ones = 0;
    for x in payload {
        for bit in 0..8 {
            if x & (1 << bit) != 0 {
                bits.push('1');
                ones += 1
            } else {
                bits.push('0');
                ones = 0
            }
            if ones == 5 {
                bits.push('0');
                ones = 0
            }
        }
    }
    bits.push_str("01111110");
    let mut phase = vec![0.];
    let mut level = 1.;
    for b in bits.bytes() {
        if b == b'0' {
            level = -level
        }
        phase.push(phase.last().unwrap() + level * PI / 2.)
    }
    (0..6500)
        .map(|n| {
            let t = n as f64 / 125000.;
            let u = (t - [0.001, 0.0023][channel]) * 9600.;
            if u < 0.0 || u >= bits.len() as f64 {
                return [0., 0.];
            }
            let j = u as usize;
            let a = phase[j]
                + u.fract() * (phase[j + 1] - phase[j])
                + TAU * ([-12500., 37500.][channel] + offset) * t;
            [8500. * a.cos(), 8500. * a.sin()]
        })
        .collect()
}
fn samples(cut: u8) -> Vec<u8> {
    let mut raw = Vec::new();
    for (k, kind) in [1, 2, 3, 18, 19, 1, 2].into_iter().enumerate() {
        let hz = if k < 5 { 0. } else { 1800. };
        let a = signal(kind, 0, hz, false);
        let b = signal(if kind == 19 { 1 } else { 19 }, 1, -hz, k == 6);
        for (x, y) in a.iter().zip(b) {
            for j in 0..2 {
                let value = (x[j] + y[j]).round() as i16;
                raw.extend(if cut == 1 {
                    value.to_be_bytes()
                } else {
                    value.to_le_bytes()
                })
            }
        }
    }
    raw
}
fn check<R: Decode>(reset: Reset, read: Read) {
    for cut in [1, 2] {
        let raw = samples(cut);
        let mut storage = vec![0; raw.len() + 3];
        // Exercise all word alignments and partial five-IQ groups against C.
        for (offset, block) in [(0, 1), (0, 127), (0, 512), (1, 508), (2, 509), (3, 511)] {
            let stream = &mut storage[offset..offset + raw.len()];
            stream.copy_from_slice(&raw);
            let mut state = Opaque([0; 8192]);
            let ptr = std::ptr::addr_of_mut!(state).cast::<c_void>();
            let mut expected = Reports::new();
            let mut actual = Reports::new();
            let mut receiver = R::default();
            // SAFETY: tests/receiver_size.c checks this buffer against each compiled
            // n1_receiver. Each cast keeps the original storage alive and exclusive.
            unsafe { reset(ptr) }
            for frame in stream.chunks(block * 4) {
                let result = unsafe {
                    read(
                        ptr,
                        cut.into(),
                        frame.as_ptr(),
                        frame.len(),
                        log,
                        std::ptr::addr_of_mut!(expected).cast(),
                    )
                };
                assert_eq!(result, 1);
                receiver
                    .feed(cut, frame, &mut |c, i, p| actual.push((c, i, p.to_vec())))
                    .unwrap();
            }
            assert!(
                expected.len() >= 8,
                "inactive test vector, got {}",
                expected.len()
            );
            assert_eq!(actual, expected, "cut {cut} block {block} offset {offset}");
            assert_eq!(
                receiver.feed(cut, &stream[..3], &mut |_, _, _| unreachable!()),
                Err(Gap::Incomplete)
            );
            assert_eq!(receiver.samples(), 0);
        }
    }
}
#[test]
fn equalized() {
    check::<Lean<true>>(lean_n1_reset, lean_n1_radio_buffer)
}
#[test]
fn legacy() {
    check::<Lean<false>>(legacy_n1_reset, legacy_n1_radio_buffer)
}
#[test]
fn adaptive() {
    check::<Wide<false>>(wide_n1_reset, wide_n1_radio_buffer)
}
#[test]
fn fixed() {
    check::<Wide<true>>(fixed_n1_reset, fixed_n1_radio_buffer)
}

#[test]
fn escaped_wire_and_bounded_queue() {
    for kind in [0, 1, 2, 3, 18, 19] {
        let mut data = [0x7e; 39];
        data[0] = kind << 2;
        let length = match kind {
            0 => 0,
            19 => 39,
            _ => 21,
        };
        let channel = if kind == 0 { HEALTH } else { kind & 1 };
        let r = Record {
            epoch: 0x7d7e,
            sequence: u32::MAX,
            sample: 1,
            channel,
            faults: 0,
            payload: &data[..length],
        };
        let c = CRecord {
            epoch: r.epoch,
            seq: r.sequence,
            sample: r.sample,
            channel,
            faults: 0,
            payload: data.as_ptr(),
            length,
        };
        let mut wire = [0; WIRE];
        let mut golden = [0; WIRE];
        let n = r.write(&mut wire).unwrap();
        // SAFETY: maximum encoded length WIRE and exact repr(C) record from link.h.
        assert_eq!(unsafe { n1_write(golden.as_mut_ptr(), &c) }, n);
        assert_eq!(&golden[..n], &wire[..n]);
        let mut reader = Reader::default();
        for (i, &b) in wire[..n].iter().enumerate() {
            assert_eq!(reader.push(b).unwrap(), (i + 1 == n).then_some(r));
        }
    }
    let q = Queue::<1>::new();
    let mut owner = Acquisition::begin(&q, 1).unwrap();
    assert_eq!(owner.heartbeat(), Err(Gap::Overflow));
    assert!(q.is_empty());
    assert_eq!(owner.completed(2, &[0; 2048]), Err(Gap::Incomplete));
    let mut next = Acquisition::begin(&q, 2).unwrap();
    assert_eq!(next.completed(0, &[0; 2048]), Err(Gap::Cut));
    assert!(q.is_empty())
}
