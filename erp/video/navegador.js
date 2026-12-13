// Mini-control de Chrome sin librerías externas: habla el protocolo de depuración (CDP)
// con el WebSocket que ya trae Node. Solo implementa lo que usa grabar.js.
const { spawn, execFileSync } = require('child_process');
const fs = require('fs'), os = require('os'), path = require('path');
const dormir = ms => new Promise(r => setTimeout(r, ms));

exports.abrir = async ({ ancho, alto, carpetaVideo }) => {
  const perfil = fs.mkdtempSync(path.join(os.tmpdir(), 'gf-chrome-'));   // perfil vacío, no el tuyo
  const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    ['--headless=new', '--remote-debugging-port=9333', `--user-data-dir=${perfil}`, `--window-size=${ancho},${alto}`, '--hide-scrollbars', '--lang=es-ES', 'about:blank'], { stdio: 'ignore' });
  let destino;
  for (let i = 0; i < 50 && !destino; i++) { await dormir(200); destino = await fetch('http://127.0.0.1:9333/json').then(r => r.json()).then(l => l.find(t => t.type === 'page')).catch(() => null); }
  const ws = new WebSocket(destino.webSocketDebuggerUrl);
  await new Promise(r => ws.onopen = r);
  let n = 0; const pendientes = new Map(), fotogramas = [];
  const enviar = (method, params = {}) => new Promise((ok, mal) => { pendientes.set(++n, { ok, mal }); ws.send(JSON.stringify({ id: n, method, params })); });
  const marcos = path.join(carpetaVideo, 'fotogramas'); fs.mkdirSync(marcos, { recursive: true });
  ws.onmessage = e => {
    const m = JSON.parse(e.data);
    if (m.id) { const p = pendientes.get(m.id); pendientes.delete(m.id); return m.error ? p.mal(new Error(m.error.message)) : p.ok(m.result); }
    if (m.method === 'Page.screencastFrame') {
      const f = path.join(marcos, String(fotogramas.length).padStart(6, '0') + '.jpg');
      fs.writeFileSync(f, Buffer.from(m.params.data, 'base64')); fotogramas.push([f, m.params.metadata.timestamp]);
      enviar('Page.screencastFrameAck', { sessionId: m.params.sessionId });
    }
    if (m.method === 'Page.javascriptDialogOpening') enviar('Page.handleJavaScriptDialog', { accept: true });
  };
  await enviar('Page.enable'); await enviar('Runtime.enable');
  await enviar('Emulation.setDeviceMetricsOverride', { width: ancho, height: alto, deviceScaleFactor: 1, mobile: false });
  await enviar('Emulation.setTimezoneOverride', { timezoneId: 'Europe/Madrid' });
  const t0 = Date.now() / 1000;
  await enviar('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: ancho, maxHeight: alto });

  const evaluar = async (fn, arg) => {
    const r = await enviar('Runtime.evaluate', { expression: `(${fn})(${JSON.stringify(arg === undefined ? null : arg)})`, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || 'error en la página');
    return r.result.value;
  };
  const TECLAS = { Enter: 13, Tab: 9, Escape: 27, ArrowDown: 40, Delete: 46 };
  const tecla = async k => {
    const base = { key: k, code: k, windowsVirtualKeyCode: TECLAS[k] };
    await enviar('Input.dispatchKeyEvent', { type: 'keyDown', ...base, ...(k === 'Enter' ? { text: '\r' } : {}) });
    await enviar('Input.dispatchKeyEvent', { type: 'keyUp', ...base });
  };
  const hasta = async (fn, arg, ms, que) => { const fin = Date.now() + ms; while (Date.now() < fin) { if (await evaluar(fn, arg).catch(() => false)) return; await dormir(200); } throw new Error('No aparece: ' + que); };
  // Un localizador es una cadena de selectores CSS; siempre se toma el primer elemento de cada paso.
  const buscar = cadena => `(()=>{let e=document;for(const s of ${JSON.stringify(cadena)}){e=e&&e.querySelector(s)}return e})()`;
  const locator = cadena => ({
    first: () => locator(cadena), locator: s => locator([...cadena, s]),
    count: () => evaluar(`()=>${buscar(cadena)}?1:0`),
    isVisible: () => evaluar(`()=>{const e=${buscar(cadena)};return !!(e&&e.getClientRects().length)}`),
    click: async ({ timeout = 8000 } = {}) => {
      await hasta(`()=>{const e=${buscar(cadena)};return !!(e&&e.getClientRects().length)}`, null, timeout, cadena.join(' '));
      const p = await evaluar(`()=>{const e=${buscar(cadena)};e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}}`);
      for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await enviar('Input.dispatchMouseEvent', { type, ...p, button: 'left', clickCount: 1 });
    },
    fill: async v => {
      await hasta(`()=>!!${buscar(cadena)}`, null, 8000, cadena.join(' '));
      await evaluar(`()=>{const e=${buscar(cadena)};e.focus();e.select&&e.select()}`);
      if (v) await enviar('Input.insertText', { text: v }); else await tecla('Delete');
    },
    press: tecla,
    evaluate: fn => evaluar(`()=>(${fn})(${buscar(cadena)})`),
  });

  const page = {
    goto: async url => { await evaluar('()=>{window.__vieja=1}'); await enviar('Page.navigate', { url }); await hasta('()=>!window.__vieja && document.readyState==="complete"', null, 30000, url); },
    waitForTimeout: dormir, evaluate: evaluar, keyboard: { press: tecla }, locator: s => locator([s]),
    fill: (s, v) => locator([s]).fill(v), click: s => locator([s]).click(),
    waitForSelector: (s, o = {}) => hasta(s2 => !!document.querySelector(s2), s, o.timeout || 30000, s),
    waitForLoadState: async () => { await dormir(500); await hasta(() => !document.querySelector('.o_loading_indicator, .o_blockUI'), null, 20000, 'fin de carga').catch(() => {}); },
    screenshot: async ({ path: f }) => { await dormir(150); const r = await enviar('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(f, Buffer.from(r.data, 'base64')); },
    request: {
      get: async url => { const r = await evaluar(async u => { const x = await fetch(u); const b = new Uint8Array(await x.arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return { ok: x.ok, status: x.status, b64: btoa(s) }; }, url); return { ok: () => r.ok, status: () => r.status, body: async () => Buffer.from(r.b64, 'base64') }; },
      post: async (url, { data }) => { const j = await evaluar(async a => (await fetch(a.url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(a.data) })).json(), { url, data }); return { json: async () => j }; },
    },
  };
  // Une los fotogramas respetando lo que duró cada uno en pantalla.
  const cerrar = async salida => {
    const fin = Date.now() / 1000;
    await enviar('Page.stopScreencast'); ws.close(); chrome.kill();
    const lista = fotogramas.map(([f, t], i) => `file '${f}'\nduration ${Math.max(0.02, (i + 1 < fotogramas.length ? fotogramas[i + 1][1] : fin) - (i ? t : t0)).toFixed(3)}`).join('\n') + `\nfile '${fotogramas.at(-1)[0]}'\n`;
    const txt = path.join(carpetaVideo, 'lista.txt'); fs.writeFileSync(txt, lista);
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', txt, '-vf', `fps=25,scale=${ancho}:${alto},format=yuv420p`, '-c:v', 'libx264', '-crf', '21', '-movflags', '+faststart', salida]);
    fs.rmSync(marcos, { recursive: true }); fs.rmSync(txt);
  };
  return { page, cerrar, inicio: t0 * 1000 };
};
