"""Manual native Windows qualification of an isolated, integrity-verified package.

Not selected by pytest or CI. Fetch/verify official lock artifacts separately;
this script never installs dependencies, reads npm account config or opens ports.
Run with --help. The existing bounded child owner confines the full process tree.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from modules.infrastructure.foundups_mcp_bridge.src.reddog_bounded_child_process import bounded_child_runner


NODE_CASES = r'''
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const spawn = require(process.argv[2]);
const root = process.argv[3];
const results = [];
const env = { ...process.env, QUALIFICATION_VAR: 'expanded', 'QUALIFICATION_VAR^': 'expanded' };
const cwd = path.join(root, 'cwd');
const fixtures = path.join(root, 'fixtures');
const echo = path.join(fixtures, 'echo.cjs');
const batch = path.join(fixtures, 'forward.cmd');
const args = JSON.parse(fs.readFileSync(path.join(root, 'arguments.json'), 'utf8'));

async function run(method, command, argv = [], extra = {}) {
    const options = { cwd, env, windowsHide: true, timeout: 3000, ...extra };
    if (method === 'sync') {
        const result = spawn.sync(command, argv, { ...options, encoding: 'utf8' });
        return { code: result.status, stdout: result.stdout || '', error: result.error };
    }
    return new Promise(resolve => {
        let stdout = '', error;
        const child = spawn(command, argv, options);
        child.stdout.on('data', data => { stdout += data; });
        child.stderr.resume();
        child.on('error', value => { error = value; });
        child.on('close', code => resolve({ code, stdout, error }));
    });
}

async function check(name, operation) {
    try {
        await operation();
        results.push({ name, pass: true });
    } catch (error) {
        // Do not echo command output, environment contents or arbitrary errors.
        results.push({ name, pass: false, failure: error.code || error.name });
    }
}

async function exact(method, command, argv, options) {
    const result = await run(method, command, argv, options);
    if (/(?:^|\r?\n)CROSS_SPAWN_UNINTENDED(?:\r?\n|$)/.test(result.stdout)) {
        const failure = new Error('Synthetic shell marker executed');
        failure.code = 'UNINTENDED_SHELL_OUTPUT';
        throw failure;
    }
    assert.ifError(result.error);
    assert.equal(result.code, 0);
    assert.deepEqual(JSON.parse(result.stdout), argv);
}

(async () => {
    for (const method of ['sync', 'async']) {
        await check(`${method}:native-argument-roundtrip`, async () => {
            const result = await run(method, process.execPath, [echo, ...args]);
            assert.ifError(result.error); assert.equal(result.code, 0);
            assert.deepEqual(JSON.parse(result.stdout), args);
        });
        for (const [label, command] of [
            ['batch-direct', batch], ['batch-path-lookup', 'forward'],
            ['batch-quoted-path', `"${batch}"`], ['batch-trailing-space', `${batch} `],
            ['npm-style-shim', path.join(fixtures, 'node_modules', '.bin', 'forward.cmd')],
            ['batch-space-path', path.join(fixtures, 'tool space.cmd')],
        ]) {
            await check(`${method}:${label}`, () => exact(method, command, args));
        }
        await check(`${method}:batch-injection-marker`, () => exact(method, batch,
            ['" & echo CROSS_SPAWN_UNINTENDED & "']));
        await check(`${method}:child-pathext`, async () => {
            const original = process.env.PATHEXT;
            try {
                process.env.PATHEXT = '.COM;.EXE';
                await exact(method, 'forward', args, { env: { ...env, PATHEXT: '.CMD;.EXE;.COM' } });
            } finally { process.env.PATHEXT = original; }
        });
        await check(`${method}:batch-own-directory`, async () => {
            const result = await run(method, 'print-own-dir');
            assert.ifError(result.error); assert.equal(result.code, 0);
            assert.equal(path.resolve(result.stdout.trim()).toLowerCase(),
                         path.join(fixtures, 'own-dir').toLowerCase());
        });
        // Upstream treats a trailing tab/non-program command string as safe to reject.
        for (const suffix of ['\t', ' extra', ',extra', ';extra', '=extra']) {
            await check(`${method}:command-is-a-program-${JSON.stringify(suffix)}`, async () => {
                const result = await run(method, `forward${suffix}`, ['safe']);
                assert.equal(result.error && result.error.code, 'ENOENT');
                assert.ok(!result.stdout.includes('CROSS_SPAWN_UNINTENDED'));
            });
        }
        for (const linebreak of ['\n', '\r']) {
            await check(`${method}:reject-${linebreak === '\n' ? 'LF' : 'CR'}-batch-argument`, async () => {
                await assert.rejects(run(method, batch, [`safe${linebreak}echo CROSS_SPAWN_UNINTENDED`]), TypeError);
            });
        }
        await check(`${method}:missing-command`, async () => {
            const result = await run(method, 'foundups_qualification_missing_program');
            assert.equal(result.error && result.error.code, 'ENOENT');
        });
        await check(`${method}:exit-code`, async () => {
            const result = await run(method, process.execPath, ['-e', 'process.exit(25)']);
            assert.ifError(result.error); assert.equal(result.code, 25);
        });
    }
    console.log(JSON.stringify({ platform: process.platform, node: process.version,
        version: require(path.join(process.argv[2], 'package.json')).version, results,
        passed: results.filter(item => item.pass).length,
        failed: results.filter(item => !item.pass).length }));
    process.exitCode = results.some(item => !item.pass) ? 1 : 0;
})().catch(() => { console.error('Qualification failed before result'); process.exitCode = 2; });
'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-dir', required=True, type=Path)
    parser.add_argument('--work-dir', required=True, type=Path, help='New owned staging directory; must not already exist')
    parser.add_argument('--node', required=True, type=Path)
    options = parser.parse_args()
    if os.name != 'nt':
        parser.error('Native Windows is required; no skip is a passing qualification')
    package = options.package_dir.resolve(strict=True)
    version = json.loads((package / 'package.json').read_text(encoding='utf-8'))
    if version['name'] != 'cross-spawn' or version['version'] not in {'7.0.6', '7.1.2'}:
        parser.error('Only the recorded baseline and candidate package versions are in scope')
    node = options.node.resolve(strict=True)
    stage = options.work_dir.resolve()
    stage.mkdir(parents=True, exist_ok=False)
    fixtures = stage / 'fixtures'
    fixtures.mkdir()
    (stage / 'cwd').mkdir()
    arguments = ['', 'hello world', '日本語', 'a"b', 'a' + '\\' * 2 + '"b',
                 'C:' + '\\' + 'dir' + '\\', 'C:' + '\\' + 'dir' + '\\' * 2,
                 '\\' * 2 + 'server' + '\\' + 'share' + '\\',
                 '()[]!^<>&|;,', '%QUALIFICATION_VAR%', '!QUALIFICATION_VAR!',
                 '" & echo CROSS_SPAWN_UNINTENDED & "']
    (stage / 'arguments.json').write_text(json.dumps(arguments), encoding='utf-8')
    (fixtures / 'echo.cjs').write_text('process.stdout.write(JSON.stringify(process.argv.slice(2)));\n', encoding='utf-8')
    # Synthetic fixtures forward only test arguments; no install or deploy commands.
    forward = '@node "%~dp0echo.cjs" %*\r\n'
    (fixtures / 'forward.cmd').write_bytes(forward.encode())
    (fixtures / 'tool space.cmd').write_bytes(forward.encode())
    shim = fixtures / 'node_modules' / '.bin'
    shim.mkdir(parents=True)
    (shim / 'forward.cmd').write_bytes(b'@node "%~dp0..\\..\\echo.cjs" %*\r\n')
    own_dir = fixtures / 'own-dir'
    own_dir.mkdir()
    (own_dir / 'print-own-dir.cmd').write_bytes(b'@echo %~dp0\r\n')
    script = stage / 'qualification.cjs'
    script.write_text(NODE_CASES, encoding='utf-8')
    system = Path(os.environ['SystemRoot'])
    env = {'SystemRoot':str(system), 'WINDIR':str(system), 'ComSpec':str(system/'System32/cmd.exe'),
           'PATH':os.pathsep.join(map(str, (node.parent, fixtures, own_dir, system/'System32'))),
           'PATHEXT':'.COM;.EXE;.BAT;.CMD', 'TEMP':str(stage), 'TMP':str(stage)}
    result = bounded_child_runner([str(node), str(script), str(package), str(stage)],
        cwd=str(stage), env=env, timeout=45, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, shell=False,
        creationflags=subprocess.CREATE_NO_WINDOW)
    if result.output_oversized or result.output_read_failed:
        raise RuntimeError('Qualification output incomplete')
    report = json.loads(result.stdout)
    (stage / 'result.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report))
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
