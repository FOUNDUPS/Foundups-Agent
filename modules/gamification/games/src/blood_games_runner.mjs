// Hermetically sandboxed WebAssembly runner for `wasm/games_kernel.wasm` (`Blood v0.0.26`).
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
  if ((exp.games_root(0x30313032) >>> 0) !== 0x30313032) {
    throw new Error("WASM games_root magic check failed");
  }
  return { exp, byteLength: wasmBytes.length, sha256: actualSha };
}

function evalOp(exp, item) {
  const op = item.op;
  if (op === "ttt_step") {
    return exp.games_ttt_step(item.board >>> 0, item.cell >>> 0, item.player >>> 0) >>> 0;
  }
  if (op === "ttt_ai_move") {
    return exp.games_ttt_ai_move(item.board >>> 0, item.ai >>> 0) >>> 0;
  }
  if (op === "c4_drop") {
    const packed = BigInt.asUintN(
      64,
      exp.games_c4_drop(BigInt(item.lo), item.hi >>> 0, item.col >>> 0, item.player >>> 0)
    );
    if (packed === 0n) return null;
    return [
      Number((packed >> 40n) & 0xffn),
      Number((packed >> 32n) & 0xffn),
      Number(packed & 0xffffffffn),
    ];
  }
  if (op === "c4_ai_col") {
    return exp.games_c4_ai_col(BigInt(item.lo), item.hi >>> 0, item.ai >>> 0) >>> 0;
  }
  if (op === "othello_flips") {
    const flips = BigInt.asUintN(
      64,
      exp.games_othello_flips(BigInt(item.white), BigInt(item.black), item.sq >>> 0, item.is_black ? 1 : 0)
    );
    return flips.toString();
  }
  if (op === "othello_ai_sq") {
    return exp.games_othello_ai_sq(BigInt(item.white), BigInt(item.black), item.is_black ? 1 : 0) >>> 0;
  }
  if (op === "nim_step") {
    return exp.games_nim_step(item.stones >>> 0, item.take >>> 0) >>> 0;
  }
  if (op === "nim_ai_take") {
    return exp.games_nim_ai_take(item.stones >>> 0) >>> 0;
  }
  if (op === "rps_ai_pick") {
    return exp.games_rps_ai_pick(item.last_human >>> 0, item.prev_human >>> 0, item.round_num >>> 0) >>> 0;
  }
  if (op === "chess_validate_move" || op === "chess_best_move") {
    const buf = Buffer.from(item.state68_b64, "base64");
    const ptr = exp.blood_alloc(buf.length, 4) >>> 0;
    if (ptr === 0) throw new Error("blood_alloc failed for state68");
    try {
      new Uint8Array(exp.memory.buffer, ptr, buf.length).set(buf);
      if (op === "chess_validate_move") {
        const packed = BigInt.asUintN(
          64,
          exp.games_chess_validate_move(ptr, buf.length, item.from_sq >>> 0, item.to_sq >>> 0, item.promo >>> 0)
        );
        return packed.toString();
      }
      const packed = BigInt.asUintN(64, exp.games_chess_best_move(ptr, buf.length, item.depth >>> 0));
      return packed.toString();
    } finally {
      exp.blood_free(ptr, buf.length);
    }
  }
  if (op === "geoze_init") {
    const seed = item.seed >>> 0;
    const lo = BigInt.asUintN(64, exp.games_geoze_init_lo(seed));
    const hi = BigInt.asUintN(64, exp.games_geoze_init_hi(seed));
    return [lo.toString(), hi.toString()];
  }
  if (op === "geoze_step") {
    const loIn = BigInt(item.lo);
    const hiIn = BigInt(item.hi);
    const seed = item.seed >>> 0;
    const cmd = item.cmd >>> 0;
    const inGrace = item.in_grace >>> 0;
    const turnNo = item.turn_no >>> 0;
    const lo = BigInt.asUintN(64, exp.games_geoze_step_lo(loIn, hiIn, seed, cmd, inGrace, turnNo));
    const hi = BigInt.asUintN(64, exp.games_geoze_step_hi(loIn, hiIn, seed, cmd, inGrace, turnNo));
    const meta = exp.games_geoze_step_meta(loIn, hiIn, seed, cmd, inGrace, turnNo) >>> 0;
    return [lo.toString(), hi.toString(), meta];
  }
  throw new Error(`Unsupported games_kernel op: ${op}`);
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
      process.stdout.write(JSON.stringify({ ok: true, result: evalOp(exp, req) }) + "\n");
    } catch (err) {
      process.stdout.write(JSON.stringify({ ok: false, error: String(err?.message || err) }) + "\n");
    }
  });
} else {
  const req = JSON.parse(fs.readFileSync(0, "utf8"));
  process.stdout.write(JSON.stringify({ ok: true, result: evalOp(exp, req) }) + "\n");
}
