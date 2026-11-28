/*
 * Runs the AI leaf finder (SlimSAM via ONNX Runtime) in its own worker, so the
 * app can shut it down and give all of its memory back at once. iPhones close a
 * web app that holds a lot of memory while the camera or photo picker is open,
 * which restarted the app; segment.js now ends this worker before that happens.
 *
 * Messages in:  {id, type: "load", enc, dec, threads}   model bytes (transferred)
 *               {id, type: "run", which: "enc"|"dec", feeds: {name: {type, data, dims}}}
 * Messages out: {id, ok: true, outputs?: {name: {type, data, dims}}, threads?}  or  {id, ok: false, error}
 */
const ORT_DIR = new URL("vendor/ort/", self.location.href).href;
let ort = null;
let sessions = null;

self.onmessage = async (ev) => {
  const m = ev.data;
  try {
    if (m.type === "load") {
      ort = ort || await import(ORT_DIR + "ort.wasm.min.mjs");
      ort.env.wasm.wasmPaths = ORT_DIR;
      ort.env.wasm.numThreads = self.crossOriginIsolated ? Math.max(1, m.threads || 1) : 1;
      const opts = { executionProviders: ["wasm"], graphOptimizationLevel: "all" };
      // Low-memory mode (iPhone): no memory reserve kept between runs, no pre-planned
      // buffers. A little slower, much smaller peak memory.
      if (m.lowMem) { opts.enableCpuMemArena = false; opts.enableMemPattern = false; }
      sessions = {
        enc: await ort.InferenceSession.create(new Uint8Array(m.enc), opts),
        dec: await ort.InferenceSession.create(new Uint8Array(m.dec), opts)
      };
      self.postMessage({ id: m.id, ok: true, threads: ort.env.wasm.numThreads });
      return;
    }
    if (m.type === "run") {
      if (!sessions) throw new Error("The leaf finder is not loaded");
      const feeds = {};
      for (const k in m.feeds) {
        const t = m.feeds[k];
        feeds[k] = new ort.Tensor(t.type, t.data, t.dims);
      }
      const out = await sessions[m.which].run(feeds);
      const outputs = {}, transfer = [];
      for (const k in out) {
        const t = out[k];
        const data = t.data.slice();   // own copy (may be a view of shared wasm memory), then transferred
        outputs[k] = { type: t.type, data, dims: t.dims };
        transfer.push(data.buffer);
      }
      self.postMessage({ id: m.id, ok: true, outputs }, transfer);
    }
  } catch (e) {
    self.postMessage({ id: m.id, ok: false, error: String((e && e.message) || e) });
  }
};
