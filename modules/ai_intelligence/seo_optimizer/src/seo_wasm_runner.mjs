// Hermetically sandboxed WebAssembly runner for `wasm/seo_kernel.wasm` (`Blood v0.0.26`).
// Enforces WSP 71 fail-closed SHA-256 verification and zero host imports (`imports.length === 0`).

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
  if ((exp.seo_root(0x30313032) >>> 0) !== 0x30313032) {
    throw new Error("WASM seo_root magic check failed");
  }
  return { exp, byteLength: wasmBytes.length, sha256: actualSha };
}

function evalOp(exp, item) {
  const op = item.op;
  if (op === "score_metadata") {
    const packed = BigInt.asUintN(
      64,
      exp.seo_score_metadata_packed(
        item.title_chars >>> 0,
        item.title_hashtags >>> 0,
        item.desc_chars >>> 0,
        item.desc_hashtags >>> 0,
        item.chapter_count >>> 0,
        item.flags >>> 0
      )
    );
    return [
      Number((packed >> 56n) & 0xffn),
      Number((packed >> 32n) & 0xffffn),
      Number(packed & 0xffffffffn),
    ];
  }
  if (op === "autoresearch_lift") {
    const packed = BigInt.asUintN(
      64,
      exp.seo_autoresearch_lift_packed(
        BigInt(item.elapsed_sec),
        item.views_before >>> 0,
        item.age_days_x100_before >>> 0,
        item.views_now >>> 0
      )
    );
    return [
      Number((packed >> 56n) & 0xffn),
      Number((packed >> 48n) & 0xffn),
      Number((packed >> 32n) & 0xffffn),
      Number(packed & 0xffffffffn),
    ];
  }
  if (op === "reschedule_priority") {
    return (
      exp.seo_reschedule_priority(
        item.views >>> 0,
        item.cutoff_views >>> 0,
        item.age_days_x100 >>> 0,
        item.seo_score_bp >>> 0,
        item.blocked_flag >>> 0
      ) >>> 0
    );
  }
  throw new Error(`Unsupported seo_kernel op: ${op}`);
}

const [, , wasmPath, expectedSha256, modeFlag] = process.argv;
const { exp } = loadVerifiedInstance(wasmPath, expectedSha256);

if (modeFlag === "--stream") {
  const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on("line", (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    try {
      const req = JSON.parse(trimmed);
      const res = evalOp(exp, req);
      process.stdout.write(JSON.stringify({ ok: true, result: res }) + "\n");
    } catch (err) {
      process.stdout.write(JSON.stringify({ ok: false, error: String(err?.message || err) }) + "\n");
    }
  });
} else {
  const req = JSON.parse(fs.readFileSync(0, "utf8"));
  process.stdout.write(JSON.stringify({ ok: true, result: evalOp(exp, req) }) + "\n");
}
