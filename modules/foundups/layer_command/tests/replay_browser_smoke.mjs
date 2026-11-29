// Read-only replay UI QA; uses installed Playwright/Chrome, never downloads.
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {join} from 'node:path';
const packagePath=process.env.LAYER_COMMAND_PLAYWRIGHT;
if(!packagePath)throw new Error('Set LAYER_COMMAND_PLAYWRIGHT to an existing module.');
const {chromium}=await import(pathToFileURL(packagePath).href);
const root=process.env.LAYER_COMMAND_REPLAY_QA;
if(!root)throw new Error('Set LAYER_COMMAND_REPLAY_QA to a retained QA directory.');
await mkdir(root,{recursive:true});
const base=process.env.LAYER_COMMAND_REPLAY_URL||'http://127.0.0.1:8769/frontend/replay/';
const sample=JSON.parse(await readFile(new URL('../frontend/replay/sample.json',import.meta.url),'utf8'));
const pickerSamples=[
  {path:'./commander-baseline.json',label:'Role priorities',data:JSON.parse(await readFile(new URL('../frontend/replay/commander-baseline.json',import.meta.url),'utf8'))},
  {path:'./commander-observe.json',label:'Observe scouts',data:JSON.parse(await readFile(new URL('../frontend/replay/commander-observe.json',import.meta.url),'utf8'))},
];
const terminal=sample.frames.at(-1).turn,results=[];
const browser=await chromium.launch({headless:true,executablePath:process.env.LAYER_COMMAND_CHROMIUM||undefined});
try{
  for(const [name,viewport]of [['desktop',{width:1440,height:1000}],['phone',{width:390,height:844}]]){
    const context=await browser.newContext({viewport,serviceWorkers:'block'}),page=await context.newPage(),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
    assert.equal((await page.goto(base)).status(),200);
    await page.waitForFunction(()=>document.getElementById('turn').textContent.startsWith('0 /'));
    assert.equal(await page.locator('#arena').evaluate(e=>e.namespaceURI),'http://www.w3.org/2000/svg');
    assert.equal(await page.locator('#pieces .piece').count(),4);
    assert(await page.locator('#first').isDisabled());
    const piece=page.locator('#pieces [data-unit-id="A1"]');
    await piece.focus();await page.keyboard.press('Enter');
    assert.match(await page.locator('#unit-title').textContent(),/A1/);
    assert(await piece.evaluate(e=>e===document.activeElement),'selection should preserve SVG keyboard focus');
    await page.locator('#next').click();
    assert.equal(await page.locator('#turn').textContent(),'1 / 60');
    await page.locator('#previous').click();
    assert.equal(await page.locator('#turn').textContent(),'0 / 60');
    await page.locator('#last').click();
    assert.equal(await page.locator('#turn').textContent(),`${terminal} / 60`);
    assert.match(await page.locator('#match-status').textContent(),/Faction A wins/);
    assert.equal(await page.locator('#pieces .piece').count(),1);
    assert.equal(await page.locator('#unit-title').textContent(),'Select a piece','vanished units must clear inspector');
    assert(await page.locator('#last').isDisabled());
    await page.locator('#play').click();
    await page.waitForFunction(()=>document.getElementById('turn').textContent==='1 / 60');
    await page.locator('#play').click();
    assert.equal(await page.locator('#play').textContent(),'Play');
    const paused=await page.locator('#turn').textContent();await page.waitForTimeout(750);
    assert.equal(await page.locator('#turn').textContent(),paused);
    await page.locator('#turn-slider').fill('12');
    assert.equal(await page.locator('#turn').textContent(),'12 / 60');
    await page.locator('#replay-file').setInputFiles({name:'invalid.json',mimeType:'application/json',buffer:Buffer.from('{"version":"unknown"}')});
    await page.waitForFunction(()=>document.getElementById('message').classList.contains('error'));
    assert.equal(await page.locator('#turn').textContent(),'12 / 60','invalid input must preserve the current replay');
    const malicious=structuredClone(sample);malicious.frames[0].events=['<img src=x onerror="window.__replayXss=true">'];
    await page.locator('#replay-file').setInputFiles({name:'literal-events.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(malicious))});
    await page.waitForFunction(()=>document.getElementById('turn').textContent==='0 / 60');
    assert.match(await page.locator('#events').textContent(),/<img/);
    assert.equal(await page.locator('#events img').count(),0);
    assert.equal(await page.evaluate(()=>window.__replayXss),undefined);
    await page.locator('#replay-file').setInputFiles({name:'too-large.json',mimeType:'application/json',buffer:Buffer.alloc(2*1024*1024+1,32)});
    await page.waitForFunction(()=>document.getElementById('message').textContent.includes('2 MiB'));
    await page.locator('#replay-file').setInputFiles({name:'sample.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(sample))});
    await page.waitForFunction(()=>document.getElementById('message').textContent.startsWith('sample.json'));
    assert.equal(await page.locator('#sample-select').inputValue(),'','file import must not masquerade as a selected bundled sample');
    assert.deepEqual(await page.locator('#sample-select option').evaluateAll(options=>options.filter(o=>o.value).map(o=>o.value)),['./sample.json','./commander-baseline.json','./commander-observe.json']);
    for(const candidate of pickerSamples){
      await page.locator('#play').click();
      await page.locator('#unit-list [data-unit-id="A0"]').click();
      await page.locator('#sample-select').selectOption(candidate.path);
      await page.waitForFunction(label=>document.getElementById('message').textContent.startsWith(label+' ·'),candidate.label);
      assert.equal(await page.locator('#turn').textContent(),`0 / ${candidate.data.horizon}`,'changing sample resets the frame');
      assert.equal(await page.locator('#unit-title').textContent(),'Select a piece','changing sample clears selection');
      assert.equal(await page.locator('#play').textContent(),'Play','changing sample stops playback');
      assert.match(await page.locator('#perspective').textContent(),/^Faction A/);
      await page.locator('#last').click();
      assert.equal(await page.locator('#turn').textContent(),`${candidate.data.frames.at(-1).turn} / ${candidate.data.horizon}`);
      assert.equal(await page.locator('#match-status').textContent(),candidate.data.frames.at(-1).winner==='draw'?'Draw':`Faction ${candidate.data.frames.at(-1).winner} wins`);
    }
    // A slow older static request may not replace a newer local file import.
    let release,started;
    const pending=new Promise(resolve=>{release=resolve;}),requested=new Promise(resolve=>{started=resolve;});
    const routePattern='**/commander-baseline.json';
    await page.route(routePattern,async route=>{started();await pending;await route.continue();});
    await page.locator('#sample-select').selectOption('./commander-baseline.json');
    await requested;
    await page.locator('#replay-file').setInputFiles({name:'race-winner.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(sample))});
    await page.waitForFunction(()=>document.getElementById('message').textContent.startsWith('race-winner.json'));
    release();await page.waitForTimeout(300);
    assert.match(await page.locator('#message').textContent(),/^race-winner.json/,'late sample must not overwrite newer file');
    assert.equal(await page.locator('#sample-select').inputValue(),'');
    await page.unroute(routePattern);
    // Returning to the original is possible directly after an import.
    await page.locator('#sample-select').selectOption('./sample.json');
    await page.waitForFunction(()=>document.getElementById('message').textContent.startsWith('Original reference ·'));
    await page.locator('#turn-slider').fill('10');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'responsive layout must not overflow');
    await page.screenshot({path:join(root,name+'.png'),fullPage:true});
    assert.deepEqual(errors,[],name+' browser errors');
    results.push({viewport:name,status:'PASS',checks:'sample,projection,transport,scrub,selection,keyboard_focus,terminal,invalid_import,xss_literal,byte_limit,sample_picker_reset,sample_import_race,return_original,responsive'});
    await context.close();
  }
  const coordinator=JSON.parse(await readFile(join(root,'coordinator-receipt.json'),'utf8'));
  const context=await browser.newContext({serviceWorkers:'block'}),page=await context.newPage();
  await page.goto(base);await page.waitForFunction(()=>document.getElementById('turn').textContent.startsWith('0 /'));
  for(const perspective of ['B','referee']){
    const exported=coordinator.outputs.find(row=>row.perspective===perspective);
    await page.locator('#replay-file').setInputFiles(join(exported.path,'replay.json'));
    await page.waitForFunction(expected=>document.getElementById('perspective').textContent.startsWith(expected),perspective==='B'?'Faction B':'Referee export');
    assert.equal(await page.locator('#pieces .piece').count(),exported.first_units);
    await page.locator('#last').click();
    assert.equal(await page.locator('#pieces .piece').count(),exported.last_units);
    if(perspective==='B')assert(await page.locator('#empty').isVisible());
    else{
      assert.equal(await page.locator('#pieces .dead').count(),7);
      assert.match(await page.locator('#material-label').textContent(),/BOTH FACTIONS/);
    }
  }
  results.push({case:'actual_B_and_referee_exports',status:'PASS',checks:'single_perspective,empty_B_terminal,explicit_omniscience,dead_units,own_vs_both_material'});
  await context.close();
  const receipt={base,model:sample.version,perspective:sample.perspective,frames:sample.frames.length,results};
  await writeFile(join(root,'browser-receipt.json'),JSON.stringify(receipt,null,2));
  console.log(JSON.stringify(receipt));
}finally{await browser.close();}
