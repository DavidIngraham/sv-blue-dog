// The WASM adapter owns the virtual clock. Recreate views after possible memory growth.
export async function engine(binary) {
  const {
    instance: { exports: e },
  } = await WebAssembly.instantiate(binary, {});
  const decoder = new TextDecoder();
  function read(p) {
    const v = JSON.parse(
      decoder.decode(new Uint8Array(e.memory.buffer, p, e.output_len())),
    );
    if (v.error) throw Error(v.error);
    return v;
  }
  function send(fn, batch) {
    const data = new TextEncoder().encode(JSON.stringify(batch));
    const p = e.input(data.length);
    new Uint8Array(e.memory.buffer, p, data.length).set(data);
    return read(fn());
  }
  return {
    start: (batch) => send(e.start, batch),
    score: (batch) => send(e.score, batch),
    steer: (helm) => send(e.steer, helm),
    advance(ms) {
      if (!Number.isSafeInteger(ms) || ms < 0 || ms > 3600000)
        throw Error("Invalid virtual time");
      return read(e.advance(ms));
    },
  };
}
