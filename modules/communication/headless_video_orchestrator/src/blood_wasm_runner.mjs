// Hermetically sandboxed WebAssembly runner for `wasm/yt_dae_kernel.wasm` (`Blood v0.0.26`).
// Enforces WSP 71 fail-closed SHA-256 verification and zero host imports (`imports.length === 0`)
// before instantiating `new WebAssembly.Instance(mod, {})`.
// Supports both one-shot stdin batch mode and persistent `--stream` JSONL mode (exiting cleanly on stdin EOF).

import crypto from "node:crypto";
import fs from "node:fs";
import readline from "node:readline";

function loadVerifiedInstance(wasmPath, expectedSha256) {
  if (typeof expectedSha256 !== "string" || !/^[0-9a-f]{64}$/.test(expectedSha256)) {
    throw new Error("WSP 71 violation: expectedSha256 must be a 64-char lowercase hex SHA-256 digest");
  }
  const wasmBytes = fs.readFileSync(wasmPath);
  const actualSha = crypto.createHash("sha256").update(wasmBytes).digest("hex");
  if (actualSha !== expectedSha256) {
    throw new Error(`WASM SHA-256 mismatch: expected ${expectedSha256}, got ${actualSha}`);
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

function allocUtf8Slice(exp, strVal) {
  const buf = Buffer.from(String(strVal ?? ""), "utf8");
  if (buf.length === 0) {
    return { ptr: 0, len: 0 };
  }
  const ptr = exp.blood_alloc(buf.length, 4) >>> 0;
  if (ptr === 0) {
    throw new Error(`blood_alloc failed for ${buf.length} UTF-8 bytes`);
  }
  new Uint8Array(exp.memory.buffer, ptr, buf.length).set(buf);
  return { ptr, len: buf.length };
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
  if (op === "slot_solver") {
    const occBuf = Buffer.from(item.occupied_b64 || "", "base64");
    const candBuf = Buffer.from(item.candidates_b64 || "", "base64");
    const occPtr = occBuf.length > 0 ? exp.blood_alloc(occBuf.length, 4) >>> 0 : 0;
    const candPtr = candBuf.length > 0 ? exp.blood_alloc(candBuf.length, 4) >>> 0 : 0;
    if ((occBuf.length > 0 && occPtr === 0) || (candBuf.length > 0 && candPtr === 0)) {
      if (occPtr) exp.blood_free(occPtr, occBuf.length);
      if (candPtr) exp.blood_free(candPtr, candBuf.length);
      throw new Error("blood_alloc failed for slot_solver");
    }
    try {
      if (occBuf.length > 0) new Uint8Array(exp.memory.buffer, occPtr, occBuf.length).set(occBuf);
      if (candBuf.length > 0) new Uint8Array(exp.memory.buffer, candPtr, candBuf.length).set(candBuf);
      const packed = BigInt.asUintN(
        64,
        exp.yt_dae_slot_solver(
          occPtr,
          occBuf.length,
          candPtr,
          candBuf.length,
          item.now_abs_min >>> 0,
          item.daily_cap >>> 0,
          item.min_spacing_min >>> 0,
          item.spread_days >>> 0,
          item.pick_bp >>> 0
        )
      );
      if ((packed >> 63n) === 0n) {
        return null;
      }
      return [
        Number((packed >> 32n) & 0x7fffffffn),
        Number((packed >> 16n) & 0xffffn),
        Number(packed & 0xffffn),
      ];
    } finally {
      if (occPtr) exp.blood_free(occPtr, occBuf.length);
      if (candPtr) exp.blood_free(candPtr, candBuf.length);
    }
  }
  if (op === "presave_policy") {
    return (
      exp.yt_dae_presave_policy_gate(
        item.gate_flags >>> 0,
        item.metadata_issues_mask >>> 0,
        item.slot_abs_min >>> 0,
        item.now_abs_min >>> 0
      ) >>> 0
    );
  }
  if (op === "reply_publishable") {
    const rawBuf = item.text_b64 !== undefined ? Buffer.from(item.text_b64, "base64") : Buffer.from(String(item.text ?? ""), "utf8");
    const ptr = rawBuf.length > 0 ? exp.blood_alloc(rawBuf.length, 4) >>> 0 : 0;
    if (rawBuf.length > 0 && ptr === 0) {
      throw new Error("blood_alloc failed for reply_publishable");
    }
    try {
      if (rawBuf.length > 0) new Uint8Array(exp.memory.buffer, ptr, rawBuf.length).set(rawBuf);
      return (exp.yt_dae_reply_publishable(ptr, rawBuf.length) >>> 0) === 1;
    } finally {
      if (ptr) exp.blood_free(ptr, rawBuf.length);
    }
  }
  if (op === "quote_grounded") {
    const qSlice = allocUtf8Slice(exp, item.quote ?? "");
    let cSlice = { ptr: 0, len: 0 };
    try {
      cSlice = allocUtf8Slice(exp, item.comment ?? "");
      return (exp.yt_dae_quote_grounded(qSlice.ptr, qSlice.len, cSlice.ptr, cSlice.len) >>> 0) === 1;
    } finally {
      if (cSlice.ptr) exp.blood_free(cSlice.ptr, cSlice.len);
      if (qSlice.ptr) exp.blood_free(qSlice.ptr, qSlice.len);
    }
  }
  if (op === "review_gate") {
    return (
      exp.yt_dae_review_gate(
        item.check_flags >>> 0,
        item.relevance_bp >>> 0,
        item.coherence_bp >>> 0
      ) >>> 0
    );
  }
  if (op === "view_cohort") {
    const viewsBuf = Buffer.from(item.views_b64 || "", "base64");
    const ptr = viewsBuf.length > 0 ? exp.blood_alloc(viewsBuf.length, 4) >>> 0 : 0;
    if (viewsBuf.length > 0 && ptr === 0) {
      throw new Error("blood_alloc failed for view_cohort");
    }
    try {
      if (viewsBuf.length > 0) {
        new Uint8Array(exp.memory.buffer, ptr, viewsBuf.length).set(viewsBuf);
      }
      const packed = BigInt.asUintN(64, exp.yt_dae_view_cohort(ptr, viewsBuf.length));
      const cutoff = Number((packed >> 32n) & 0xffffffffn) >>> 0;
      const topCutoff = Number(packed & 0xffffffffn) >>> 0;
      return [
        cutoff === 0xffffffff ? null : cutoff,
        topCutoff === 0xffffffff ? null : topCutoff,
      ];
    } finally {
      if (ptr) exp.blood_free(ptr, viewsBuf.length);
    }
  }
  if (op === "rsi_lift_window") {
    const packed = BigInt.asUintN(
      64,
      exp.yt_dae_rsi_lift_window(
        BigInt(item.elapsed_seconds),
        item.baseline_views >>> 0,
        item.current_views >>> 0
      )
    );
    return [
      Number((packed >> 32n) & 0xffffffffn) >>> 0,
      Number(packed & 0xffffffffn) >>> 0,
    ];
  }
  if (op === "o12_cooldown") {
    const safeFlags = Math.max(0, Math.trunc(Number(item.flags ?? 0))) >>> 0;
    const safeNow = BigInt(Math.max(0, Math.trunc(Number(item.now_sec ?? 0))));
    const safeBrk = BigInt(Math.max(0, Math.trunc(Number(item.break_until_sec ?? 0))));
    const packed = BigInt.asUintN(
      64,
      exp.yt_dae_012_cooldown_packed(
        safeFlags,
        safeNow,
        safeBrk,
        Math.max(0, Math.min(250, Math.trunc(Number(item.sessions_since_long_break ?? 0)))) >>> 0,
        Math.max(0, Math.trunc(Number(item.units_in_session ?? 0))) >>> 0,
        (Math.max(0, Math.trunc(Number(item.tokyo_hour ?? 0))) % 24) >>> 0,
        Math.max(0, Math.min(9999, Math.trunc(Number(item.trigger_roll_bp ?? 0)))) >>> 0,
        Math.max(0, Math.min(9999, Math.trunc(Number(item.tier_roll_bp ?? 0)))) >>> 0,
        Math.max(0, Math.min(10000, Math.trunc(Number(item.dur_roll_bp ?? 0)))) >>> 0
      )
    );
    return [
      Number((packed >> 56n) & 0xffn),
      Number((packed >> 48n) & 0xffn),
      Number(packed & 0xffffffffffffn),
    ];
  }
  if (op === "o2ing_localize") {
    const packed = BigInt.asUintN(
      64,
      exp.yt_dae_o2ing_layer_localize_packed(
        Math.max(0, Math.trunc(Number(item.metric_flags ?? 0))) >>> 0,
        BigInt.asUintN(64, BigInt(item.host_packed ?? 0)),
        BigInt.asUintN(64, BigInt(item.local_packed ?? 0)),
        BigInt.asUintN(64, BigInt(item.wan_packed ?? 0)),
        BigInt.asUintN(64, BigInt(item.transport_packed ?? 0)),
        BigInt.asUintN(64, BigInt(item.onset_packed_a ?? 0)),
        Math.max(0, Math.trunc(Number(item.onset_packed_b ?? 0))) >>> 0
      )
    );
    return [
      Number((packed >> 56n) & 0xffn),
      Number((packed >> 48n) & 0xffn),
      Number((packed >> 40n) & 0xffn),
      Number((packed >> 24n) & 0xffffn),
      Number(packed & 0xffffffn),
    ];
  }
  if (op === "o2ing_artifact_scan") {
    const rawBuf = item.text_b64 !== undefined
      ? Buffer.from(item.text_b64, "base64")
      : Buffer.from(String(item.text ?? ""), "utf8");
    const ptr = rawBuf.length > 0 ? exp.blood_alloc(rawBuf.length, 4) >>> 0 : 0;
    if (rawBuf.length > 0 && ptr === 0) {
      throw new Error("blood_alloc failed for o2ing_artifact_scan");
    }
    try {
      if (rawBuf.length > 0) new Uint8Array(exp.memory.buffer, ptr, rawBuf.length).set(rawBuf);
      const packed = BigInt.asUintN(64, exp.yt_dae_o2ing_artifact_scan(ptr, rawBuf.length));
      return [
        Number((packed >> 48n) & 0xffffn),
        Number((packed >> 32n) & 0xffffn),
        Number((packed >> 16n) & 0xffffn),
        Number(packed & 0xffffn),
      ];
    } finally {
      if (ptr) exp.blood_free(ptr, rawBuf.length);
    }
  }
  if (op === "o2ing_causal_window") {
    const packed = BigInt.asUintN(
      64,
      exp.yt_dae_o2ing_causal_window_assess_packed(
        item.artifact_present ? 1 : 0,
        Math.max(0, Math.trunc(Number(item.telemetry_coverage_mask ?? 0))) >>> 0,
        Math.max(0, Math.trunc(Number(item.fault_mask ?? 0))) >>> 0,
        Math.max(0, Math.min(0xffffffff, Math.trunc(Number(item.delta_net_ms ?? 0xffffffff)))) >>> 0,
        Math.max(0, Math.min(0xffffffff, Math.trunc(Number(item.delta_dev_ms ?? 0xffffffff)))) >>> 0,
        Math.max(1, Math.min(0xffffffff, Math.trunc(Number(item.window_ms ?? 1000)))) >>> 0
      )
    );
    return [
      Number((packed >> 40n) & 0xffn),
      Number((packed >> 32n) & 0xffn),
      Number(packed & 0xffffffffn) >>> 0,
    ];
  }
  if (op === "o2ing_sidecar_flags") {
    const rawBuf = item.text_b64 !== undefined
      ? Buffer.from(item.text_b64, "base64")
      : Buffer.from(String(item.text ?? ""), "utf8");
    const ptr = rawBuf.length > 0 ? exp.blood_alloc(rawBuf.length, 4) >>> 0 : 0;
    if (rawBuf.length > 0 && ptr === 0) {
      throw new Error("blood_alloc failed for o2ing_sidecar_flags");
    }
    try {
      if (rawBuf.length > 0) new Uint8Array(exp.memory.buffer, ptr, rawBuf.length).set(rawBuf);
      const packed = BigInt.asUintN(
        64,
        exp.yt_dae_o2ing_sidecar_marker_flags(
          ptr,
          rawBuf.length,
          Math.max(0, Math.trunc(Number(item.context_flags ?? 0))) >>> 0
        )
      );
      return [
        Number((packed >> 32n) & 0xffffffffn) >>> 0,
        Number(packed & 0xffffffffn) >>> 0,
      ];
    } finally {
      if (ptr) exp.blood_free(ptr, rawBuf.length);
    }
  }
  if (op === "o2ing_claim_transition") {
    const packed = BigInt.asUintN(
      64,
      exp.yt_dae_o2ing_claim_transition_packed(
        Math.max(0, Math.trunc(Number(item.ctrl_packed ?? 0))) >>> 0,
        BigInt.asUintN(64, BigInt(item.actors_packed ?? 0)),
        BigInt.asUintN(64, BigInt(item.ev_packed ?? 0)),
        BigInt.asUintN(64, BigInt(item.claim_ts_ms ?? 0)),
        BigInt.asUintN(64, BigInt(item.review_ts_ms ?? 0)),
        BigInt.asUintN(64, BigInt(item.now_ts_ms ?? 0)),
        BigInt.asUintN(64, BigInt(item.max_review_ttl_ms ?? 0))
      )
    );
    return [
      Number((packed >> 56n) & 0xffn),
      Number((packed >> 48n) & 0xffn),
      Number((packed >> 32n) & 0xffffn),
      Number(packed & 0xffffffffn) >>> 0,
    ];
  }
  throw new Error(`Unsupported op: ${op}`);
}

const args = process.argv.slice(2);
if (args[0] === "--stream") {
  const wasmPath = args[1];
  const expectedSha = args[2] || "";
  const { exp, byteLength, sha256 } = loadVerifiedInstance(wasmPath, expectedSha);
  process.stdout.write(JSON.stringify({ ok: true, event: "ready", wasm_bytes: byteLength, sha256 }) + "\n");

  const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on("line", (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    try {
      const req = JSON.parse(trimmed);
      if (req.op === "shutdown") {
        process.stdout.write(JSON.stringify({ ok: true, event: "closed" }) + "\n");
        rl.close();
        return;
      }
      const res = req.op === "batch"
        ? req.items.map((it) => evalOp(exp, it, Buffer.alloc(0)))
        : evalOp(exp, req, Buffer.alloc(0));
      process.stdout.write(JSON.stringify({ ok: true, result: res }) + "\n");
    } catch (err) {
      process.stdout.write(JSON.stringify({ ok: false, error: String(err?.message || err) }) + "\n");
    }
  });
  rl.on("close", () => {
    process.exit(0);
  });
} else {
  const chunks = [];
  for await (const chunk of process.stdin) {
    chunks.push(chunk);
  }
  const rawInput = Buffer.concat(chunks);
  const nlIdx = rawInput.indexOf(0x0a);
  const headerBuf = nlIdx >= 0 ? rawInput.subarray(0, nlIdx) : rawInput;
  const tailPayload = nlIdx >= 0 ? rawInput.subarray(nlIdx + 1) : Buffer.alloc(0);

  const req = JSON.parse(headerBuf.toString("utf8"));
  const { exp, byteLength, sha256 } = loadVerifiedInstance(req.wasm_path, req.expected_sha256);

  if (req.op === "batch") {
    const results = req.items.map((it) => evalOp(exp, it, tailPayload));
    process.stdout.write(JSON.stringify({ ok: true, wasm_bytes: byteLength, sha256, results }));
  } else {
    const result = evalOp(exp, req, tailPayload);
    process.stdout.write(JSON.stringify({ ok: true, wasm_bytes: byteLength, sha256, result }));
  }
}
