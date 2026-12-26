//! W1F binary replay. Each frame starts with operation, swap, then packed
//! A,C,B,D shots. Return the little-endian 52-byte observation on every frame.
use blue_wind::{BAD_FRAME, Observation, Reference, SAMPLES, SHOTS, Sequence, wire};
use std::{
    io::{BufWriter, Read, Write, stdin, stdout},
    process::ExitCode,
};
// Keep simulated timing separate from the board cycle measurement. These
// frames use a deterministic request clock and carry zero measured DSP cycles.
fn send_wire(
    dst: &mut impl Write,
    cmd: wire::Command,
    serial: u32,
    out: &Observation,
    edges: Option<[f32; 6]>,
) -> Result<(), u8> {
    dst.write_all(&wire::header(
        cmd,
        serial,
        serial.wrapping_mul(1_000_000),
        out,
        0,
    ))
    .map_err(|_| 3)?;
    if let Some(edges) = edges.filter(|_| cmd.op() == 7 && out.status == 0) {
        let payload = wire::edge_payload(edges);
        dst.write_all(&payload).map_err(|_| 3)?;
    }
    Ok(())
}

fn run(mode: Option<String>) -> Result<(), u8> {
    let mut src = stdin().lock();
    let mut dst = BufWriter::new(stdout().lock());
    let mut reference = Reference::default();
    let mut epoch = 0u32;
    let mut command = [0; 2];
    let mut raw = [[0; SAMPLES]; SHOTS];
    if mode.as_deref() == Some("--behavioral-wire") {
        let mut sample = [0; 9];
        while src.read(&mut sample[..1]).map_err(|_| 1)? != 0 {
            src.read_exact(&mut sample[1..]).map_err(|_| 2)?;
            epoch = epoch.wrapping_add(1);
            let x = f32::from_le_bytes(sample[1..5].try_into().unwrap());
            let y = f32::from_le_bytes(sample[5..9].try_into().unwrap());
            let valid = sample[0] == 1 && x.is_finite() && y.is_finite() && x * x + y * y <= 484.;
            let out = if valid {
                Observation {
                    x,
                    y,
                    ..Observation::default()
                }
            } else {
                Observation {
                    status: BAD_FRAME,
                    ..Observation::default()
                }
            };
            send_wire(
                &mut dst,
                wire::Command::new(7).unwrap(),
                epoch,
                &out,
                valid.then_some([x, x, y, y, 0., 0.]),
            )?;
        }
        return dst.flush().map_err(|_| 1);
    }
    if mode.is_some() && mode.as_deref() != Some("--firmware-wire") {
        return Err(4);
    }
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
        if mode.is_some() {
            if command[1] != 0 || !matches!(command[0], 0 | 1 | 7) {
                return Err(4);
            }
            let cmd = wire::Command::new(command[0]).ok_or(4u8)?;
            let mut out = reference.evaluate(&raw, &seq, cmd.evaluation());
            let edges = (cmd.op() == 7)
                .then(|| reference.edges(&out, false))
                .flatten();
            if cmd.op() == 7 && out.status == 0 && edges.is_none() {
                out.reject(BAD_FRAME);
            }
            send_wire(&mut dst, cmd, epoch, &out, edges)?;
            continue;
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
    run(std::env::args().nth(1)).map_or_else(ExitCode::from, |_| ExitCode::SUCCESS)
}
