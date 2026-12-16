// Plays a web build in a private headless Chrome, times it and photographs it.
//   node tools/webtest.mjs <build dir> <out prefix> [--dev "-mission sandbox -stage 7 -profile"] [--at 5,10,20] [--size 1920x1080] [--mbps 100] [--twice] [--free] [--keys "8:Enter,9:KeyW"] [--ua phone]
// --at     seconds after navigation at which to take a picture      --mbps   throttle the download      --twice   reload and time a second visit
// --cpu    slow the processor down this many times, as a weak laptop would be
// --free   lift the frame cap, to see how much room there is       --keys   second:KeyboardEvent.code pairs to press
// --saved  list what the game left in the browser's storage
// --press  second at which to press the button on the loading page (phones wait for one)
import http from 'http'; import fs from 'fs'; import os from 'os'; import path from 'path'; import { spawn } from 'child_process';
const argv = process.argv.slice(2), dir = path.resolve(argv[0]), out = path.resolve(argv[1]), opt = n => { const i = argv.indexOf('--' + n); return i < 0 ? null : argv[i + 1] ?? ''; }, has = n => argv.includes('--' + n);
const [W, H] = (opt('size') ?? '1920x1080').split('x').map(Number), at = (opt('at') ?? '10').split(',').map(Number), PORT = 8960 + Math.floor(Math.random() * 400), DBG = PORT + 500;
const types = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json', '.woff2': 'font/woff2', '.png': 'image/png', '.webp': 'image/webp' };
let sent = 0; const asked = [];
const srv = http.createServer((q, r) => {
  let p = path.join(dir, decodeURIComponent(q.url.split('?')[0])); if (p.endsWith('/')) p += 'index.html'; if (!path.resolve(p).startsWith(dir) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); }
  const n = fs.statSync(p).size; sent += n; asked.push(path.basename(p)); r.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream', 'Content-Length': n }); fs.createReadStream(p).pipe(r);
}).listen(PORT, '127.0.0.1');
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'ebbfall-chrome-')), flags = ['--headless=new', '--mute-audio', '--no-first-run', '--no-default-browser-check', '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', `--user-data-dir=${prof}`, `--remote-debugging-port=${DBG}`, `--window-size=${W},${H}`];
if (has('free')) flags.push('--disable-frame-rate-limit', '--disable-gpu-vsync');
const ch = spawn(process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [...flags, 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms)); let tgt; for (let i = 0; i < 80 && !tgt; i++) { await sleep(250); try { tgt = (await (await fetch(`http://127.0.0.1:${DBG}/json`)).json()).find(t => t.type === 'page'); } catch { } }
const ws = new WebSocket(tgt.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let id = 0; const wait = new Map(), logs = []; let t0 = Date.now();
const stamp = () => ((Date.now() - t0) / 1000).toFixed(2).padStart(6);
ws.onmessage = m => {
  const d = JSON.parse(m.data); if (d.id) { wait.get(d.id)?.(d.result ?? d); wait.delete(d.id); }
  else if (d.method === 'Runtime.consoleAPICalled') logs.push(stamp() + ' ' + d.params.type + ': ' + d.params.args.map(a => a.value ?? a.description).join(' ').slice(0, 900));
  else if (d.method === 'Runtime.exceptionThrown') logs.push(stamp() + ' EXCEPTION: ' + JSON.stringify(d.params.exceptionDetails.exception?.description ?? d.params.exceptionDetails.text).slice(0, 900));
  else if (d.method === 'Log.entryAdded') logs.push(stamp() + ' browser ' + d.params.entry.level + ': ' + d.params.entry.text.slice(0, 600));
};
const send = (method, params = {}) => new Promise(r => { const i = ++id; wait.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); }), js = async e => (await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })).result?.value;
await send('Runtime.enable'); await send('Log.enable'); await send('Page.enable'); await send('Network.enable'); await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: opt('ua') === 'phone' });
if (opt('ua') === 'phone') await send('Network.setUserAgentOverride', { userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1' });
if (opt('ua') === 'phone') await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
if (opt('mbps')) await send('Network.emulateNetworkConditions', { offline: false, latency: 30, downloadThroughput: +opt('mbps') * 125000, uploadThroughput: 2e6 });
if (opt('cpu')) await send('Emulation.setCPUThrottlingRate', { rate: +opt('cpu') });
if (has('nogl')) await send('Page.addScriptToEvaluateOnNewDocument', { source: 'HTMLCanvasElement.prototype.getContext=function(){return null}' });
// Every animation frame: how long the page's own code ran, and how far apart the frames came.
await send('Page.addScriptToEvaluateOnNewDocument', { source: `(()=>{const F=window.__f={gap:[],run:[]},real=window.requestAnimationFrame.bind(window);let last=0,acc=0,cur=0;window.requestAnimationFrame=cb=>real(t=>{const a=performance.now();cb(t);const b=performance.now();if(!document.getElementById('cover')){if(t!==cur){if(last)F.gap.push(t-last);last=t;cur=t;F.run.push(b-a);}else F.run[F.run.length-1]+=b-a;}else last=0;});})()` });
const url = `http://127.0.0.1:${PORT}/index.html` + (opt('dev') ? '?dev=' + encodeURIComponent(opt('dev')) : ''), keys = (opt('keys') ?? '').split(',').filter(Boolean).map(k => k.split(':')).map(([s, c]) => [+s, c]);
const go = async (tag, shots) => {
  sent = 0; asked.length = 0; t0 = Date.now(); logs.push('--- ' + tag); await send('Page.navigate', { url }); const todo = [...shots].sort((a, b) => a - b); let ready = 0, kq = [...keys], press = opt('press') === null ? null : +opt('press');
  while (todo.length || !ready) {
    const now = (Date.now() - t0) / 1000; if (!ready && await js(`performance.getEntriesByName('ebbfall-ready').length`)) { ready = await js(`performance.getEntriesByName('ebbfall-ready')[0].startTime/1000`); console.log(`${tag}: playable after ${ready.toFixed(2)} s, ${(sent / 1048576).toFixed(1)} MB sent in ${asked.length} files`); }
    if (press !== null && now >= press) { press = null; const c = await js(`(()=>{const r=document.getElementById('go').getBoundingClientRect();return JSON.stringify([r.x+r.width/2,r.y+r.height/2])})()`), [x, y] = JSON.parse(c); if (opt('ua') === 'phone') { await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }); await send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); } else for (const type of ['mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); }
    while (kq.length && now >= kq[0][0]) { const c = kq.shift()[1], b = { code: c, key: c.replace(/^Key|^Digit/, ''), windowsVirtualKeyCode: { Enter: 13, Escape: 27, Space: 32, ArrowDown: 40, ArrowUp: 38 }[c] ?? c.slice(-1).charCodeAt(0) }; await send('Input.dispatchKeyEvent', { type: 'rawKeyDown', ...b }); await sleep(120); await send('Input.dispatchKeyEvent', { type: 'keyUp', ...b }); }
    if (todo.length && now >= todo[0]) { const s = todo.shift(), r = await send('Page.captureScreenshot', { format: 'png' }); if (r.data) fs.writeFileSync(`${out}_${tag === 'first visit' ? '' : 'again_'}${s}.png`, Buffer.from(r.data, 'base64')); }
    if (now > 180 || (!todo.length && now > Math.max(...shots) + 60)) { console.log(tag + ': gave up waiting'); break; } await sleep(40);
  }
};
await go('first visit', at);
const st = await js(`(()=>{const q=(a,p)=>{a=[...a].sort((x,y)=>x-y);return a.length?a[Math.min(a.length-1,Math.floor(a.length*p))]:0},cut=a=>a.slice(60),g=cut(__f.gap),r=cut(__f.run);return JSON.stringify({frames:g.length,fps:+(1000*g.length/g.reduce((a,b)=>a+b,0)).toFixed(1),gap50:+q(g,.5).toFixed(2),gap95:+q(g,.95).toFixed(2),gap99:+q(g,.99).toFixed(2),late:g.filter(x=>x>20).length,code50:+q(r,.5).toFixed(2),code95:+q(r,.95).toFixed(2),code99:+q(r,.99).toFixed(2),codeMax:+q(r,1).toFixed(1)})})()`); console.log('frames ' + st);
const gpu = await js(`(()=>{try{const g=document.createElement('canvas').getContext('webgl2'),e=g.getExtension('WEBGL_debug_renderer_info');return g.getParameter(e.UNMASKED_RENDERER_WEBGL)+' | heap '+((window.ebbfall?.Module?.HEAP8?.length||0)/1048576|0)+' MB'}catch(e){return ''+e}})()`); console.log('gpu ' + gpu);
if (has('saved')) console.log('stored ' + await js(`(async()=>{const out=[];for(const d of await indexedDB.databases()){const db=await new Promise((r,j)=>{const q=indexedDB.open(d.name);q.onsuccess=()=>r(q.result);q.onerror=j});for(const st of db.objectStoreNames){const ks=await new Promise(r=>{const q=db.transaction(st).objectStore(st).getAll();q.onsuccess=()=>r(q.result)});const kk=await new Promise(r=>{const q=db.transaction(st).objectStore(st).getAllKeys();q.onsuccess=()=>r(q.result)});kk.forEach((k,i)=>out.push(d.name+' '+k+' '+(ks[i]&&ks[i].contents?new TextDecoder().decode(ks[i].contents).replace(/[^ -~]+/g,' ').slice(0,700):'')))}}return out.join(' | ')})()`));
if (has('twice')) await go('second visit', [at[0]]);
fs.writeFileSync(out + '.log', logs.join('\n')); const bad = logs.filter(l => /error|EXCEPTION|warning|PROFILE|DEVRESULT/i.test(l)); console.log(bad.length + ' notable log lines of ' + logs.length); console.log(bad.slice(0, 60).join('\n'));
ws.close(); ch.kill(); srv.close(); await sleep(800); fs.rmSync(prof, { recursive: true, force: true }); process.exit(0);
