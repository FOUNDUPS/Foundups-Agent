"""Offline synthetic Studio editor fixtures."""
import ast
import json
from pathlib import Path
import os
import shutil
import subprocess

def detail_snapshot_script():
    """Read the two static production literals without importing the Selenium scheduler."""
    source = Path(__file__).resolve().parents[1] / "src" / "video_policy.py"
    definitions = {node.targets[0].id: node.value for node in ast.parse(source.read_text(encoding="utf8")).body
                   if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
    snapshot = definitions["DETAIL_SNAPSHOT_SCRIPT"]
    assert isinstance(snapshot, ast.BinOp) and isinstance(snapshot.op, ast.Add)
    assert isinstance(snapshot.left, ast.Name) and snapshot.left.id == "DETAIL_ACTION_SCRIPT"
    return ast.literal_eval(definitions[snapshot.left.id]) + ast.literal_eval(snapshot.right)


DETAIL_DOM = r"""
    const source = JSON.parse(require('fs').readFileSync(0, 'utf8')).script;
    if (require('crypto').createHash('sha256').update(source).digest('hex') !== '5fb24db9b1757a43d9d86db8dcc5cd56facc764c1b4a2a19928027d05ef57c6e') throw Error('unreviewed fixture source');
    const reader = new Function(source);
    const current = 'https://studio.youtube.com/video/aaaaaaaaaaa/edit';
    global.window = {location:{href:current}};
    global.getComputedStyle = () => ({visibility:'visible'});
    function control(label, disabled) {
        return {disabled, innerText:label, matches:()=>false, getClientRects:()=>[{}],
            getBoundingClientRect:()=>({height:12}), getAttribute:()=>null,
            hasAttribute:key=>key==='disabled' && disabled, querySelectorAll:()=>[]};
    }
    function read(controls, legacy=[], headerCount=1) {
        const header = Object.assign(control('',false),{querySelectorAll:()=>controls});
        global.document = {querySelector:()=>null,querySelectorAll:selector=>
            selector.endsWith('entity-page-header') ? Array(headerCount).fill(header) :
            selector.includes('button#save-button') ? legacy : []};
        return reader().save_disabled;
    }
    const save = control('Save',true), undo = control('Undo changes',true);
    const mixed = Object.assign(control('Save',true),{querySelectorAll:()=>[control('Save',false)]});
    process.stdout.write(JSON.stringify([read([save,undo]),read([control('Save',false),undo]),
        read([save,save],[save]),read([mixed]),read([], [save],0),read([],[],0),
        read([save],[save],2),read([save],[control('Save',true)])]));
    """


def test_native_save_header_requires_one_disabled_control():
    node = os.environ.get("NODE_BINARY") or shutil.which("node")
    assert node, "Node is required for the native Studio fixture"
    result = subprocess.run([node, "-e", DETAIL_DOM], input=json.dumps({"script": detail_snapshot_script()}),
                            check=True, capture_output=True, text=True, timeout=5)
    assert json.loads(result.stdout) == [True, False, False, False, True, False, False, False]
