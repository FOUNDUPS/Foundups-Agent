// Hermetically sandboxed WebAssembly runner for `wasm/yt_dae_kernel.wasm` (`Blood v0.0.26`).
// Enforces WSP 71 fail-closed SHA-256 verification and zero host imports (`imports.length === 0`)
// before instantiating `new WebAssembly.Instance(mod, {})`.

import crypto from "node:crypto";
import fs from "node:fs";

const EXPECTED_SHA256 = "4fb01f325d59a28de892db9b14e9322b35ca20b5009e74dcadb84fef2952c008";

function loadVerifiedInstance(wasmPath) {
  const wasmBytes = fs.readFileSync(wasmPath);
  const actualSha = crypto.createHash("sha256").update(wasmBytes).digest("hex");
  if (actualSha !== EXPECTED_SHA256) {
    throw new Error(`WASM SHA-256 mismatch: expected ${EXPECTED_SHA256}, got ${actualSha}`);
  }
  const mod = new WebAssembly.Module(wasmBytes);
  const imports = WebAssembly.Module.imports(mod);
  if (imports.length !== 0) {
    throw new Error(`WSP 71 capability violation: expected 0 WASM imports, got ${imports.length}`);
  }
  const instance = new WebAssembly.Instance(mod, {});
  const exp = instance.exports;
  if (typeof exp.__wasm_call_ctors === "function") {
    exp.__wasm_call_ctors();
  }
  if ((exp.yt_dae_root(0x30313032) >>> 0) !== 0x30313032) {
    throw new Error("WASM root anchor magic check failed");
  }
  return { exp, byteLength: wasmBytes.length, sha256: actualSha };
}

function evalOp(exp, item, pcmPayload) {
  const op = item.op;
  if (op === "rectify") {
    const packed = BigInt.asUintN(
      64,
      exp.yt_dae_rectify_packed(
        item.flags >>> 0,
        BigInt(item.now_ms),
        BigInt(item.last_rectified_ms),
        BigInt(item.cooldown_until_ms),
        item.prev_strikes >>> 0,
        BigInt(item.relapse_window_ms),
        item.max_strikes >>> 0,
        item.jitter_bp >>> 0
      )
    );
    return [
      Number((packed >> 56n) & 0xffn),
      Number((packed >> 48n) & 0xffn),
      Number(packed & 0xffffffffffffn),
    ];
  }
  if (op === "scrape_gate") {
    const packed = BigInt.asUintN(
      64,
      exp.yt_dae_scrape_gate_packed(
        item.in_break ? 1 : 0,
        BigInt(item.human_break_until_ms),
        BigInt(item.now_ms),
        BigInt(item.captcha_cooldown_until_ms),
        BigInt(item.channel_ratelimit_until_ms),
        BigInt(item.false_live_until_ms),
        BigInt(item.last_channel_scrape_ms),
        BigInt(item.min_channel_interval_ms),
        item.jitter_bp >>> 0
      )
    );
    return [Number((packed >> 48n) & 0xffffn), Number(packed & 0xffffffffffffn)];
  }
  if (op === "spool") {
    const packed = BigInt.asUintN(
      64,
      exp.yt_dae_spool_packed(
        item.bool_flags >>> 0,
        item.unlisted_count >>> 0,
        item.total_pipe_deficit >>> 0,
        item.scheduled_unindexed_count >>> 0,
        item.scheduled_unoptimized_count >>> 0,
        item.unlisted_preoptimized_count >>> 0,
        item.non_ask_backlog >>> 0,
        item.consecutive_complete >>> 0
      )
    );
    return [
      Number((packed >> 56n) & 0xffn),
      Number((packed >> 48n) & 0xffn),
      Number((packed >> 40n) & 0xffn),
      Number((packed >> 32n) & 0xffn),
      Number(packed & 0xffffffffn),
    ];
  }
  if (op === "pcm16_scan") {
    const buf = item.pcm_b64 ? Buffer.from(item.pcm_b64, "base64") : pcmPayload;
    if (!buf || buf.length === 0) {
      return [0, 0];
    }
    const ptr = exp.blood_alloc(buf.length, 16) >>> 0;
    if (ptr === 0) {
      throw new Error(`blood_alloc failed for ${buf.length} bytes`);
    }
    try {
      new Uint8Array(exp.memory.buffer, ptr, buf.length).set(buf);
      const packed = BigInt.asUintN(
        64,
        exp.yt_dae_pcm16_scan(ptr, buf.length, item.hop_samples >>> 0, item.silence_rms_bp >>> 0)
      );
      return [Number(packed >> 32n), Number(packed & 0xffffffffn)];
    } finally {
      exp.blood_free(ptr, buf.length);
    }
  }
  throw new Error(`Unsupported op: ${op}`);
}

const chunks = [];
for await (const chunk of process.stdin) {
  chunks.push(chunk);
}
const rawInput = Buffer.concat(chunks);
const nlIdx = rawInput.indexOf(0x0a);
const headerBuf = nlIdx >= 0 ? rawInput.subarray(0, nlIdx) : rawInput;
const tailPayload = nlIdx >= 0 ? rawInput.subarray(nlIdx + 1) : Buffer.alloc(0);

const req = JSON.parse(headerBuf.toString("utf8"));
const { exp, byteLength, sha256 } = loadVerifiedInstance(req.wasm_path);

if (req.op === "batch") {
  const results = req.items.map((it) => evalOp(exp, it, tailPayload));
  process.stdout.write(JSON.stringify({ ok: true, wasm_bytes: byteLength, sha256, results }));
} else {
  const result = evalOp(exp, req, tailPayload);
  process.stdout.write(JSON.stringify({ ok: true, wasm_bytes: byteLength, sha256, result }));
}

