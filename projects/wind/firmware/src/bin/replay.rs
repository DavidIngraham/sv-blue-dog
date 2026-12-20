//! W1F binary replay. Each frame starts with operation, swap, then packed
//! A,C,B,D shots. Return the little-endian 52-byte observation on every frame.
use blue_wind::{Reference, SAMPLES, SHOTS, Sequence};
use std::{
    io::{BufWriter, Read, Write, stdin, stdout},
    process::ExitCode,
};
fn run() -> Result<(), u8> {
    let mut src = stdin().lock();
    let mut dst = BufWriter::new(stdout().lock());
    let mut reference = Reference::default();
    let mut epoch = 0u32;
    let mut command = [0; 2];
    let mut raw = [[0; SAMPLES]; SHOTS];
    while src.read(&mut command[..1]).map_err(|_| 1)? != 0 {
        src.read_exact(&mut command[1..]).map_err(|_| 2)?;
        epoch = epoch.wrapping_add(1);
        let mut seq = Sequence::new(epoch, command[1] != 0);
        for (i, row) in raw.iter_mut().enumerate() {
            let mut bytes = [0; SAMPLES * 4];
            src.read_exact(&mut bytes).map_err(|_| 2)?;
            for (v, &b) in row.iter_mut().zip(bytes.as_chunks::<4>().0) {
                *v = u32::from_le_bytes(b)
            }
            seq.complete(epoch, i, SAMPLES, command[1] > 1);
        }
        let out = reference.evaluate(&raw, &seq, command[0]);
        for v in [out.x, out.y]
            .into_iter()
            .chain(out.delay)
            .chain([out.min_match, out.mismatch])
        {
            dst.write_all(&v.to_le_bytes()).map_err(|_| 3)?
        }
        dst.write_all(&out.status.to_le_bytes()).map_err(|_| 3)?
    }
    dst.flush().map_err(|_| 1)
}
fn main() -> ExitCode {
    run().map_or_else(ExitCode::from, |_| ExitCode::SUCCESS)
}
