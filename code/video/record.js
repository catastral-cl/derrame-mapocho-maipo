// Graba el recorrido guiado de exp.catastral.cl/derrame en tiempo virtual, fotograma a fotograma.
// uso: node record.js <fps> <salida.mp4> [dirFrames]
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path'); const { spawn } = require('child_process');
const FPS = +process.argv[2] || 30, OUT = process.argv[3] || 'derrame.mp4', FRAMES = process.argv[4] || null;
const URL = 'https://exp.catastral.cl/derrame';
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch({ headless:false, args:['--hide-scrollbars','--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding','--disable-background-timer-throttling','--window-position=0,0'] });
  const ctx = await browser.newContext({ viewport:{width:1600, height:900}, deviceScaleFactor:1.2, locale:'es-CL' });
  const page = await ctx.newPage();
  page.on('pageerror', e => console.log('pageerror', e.message));
  page.on('console', m => { if (m.type()==='error') console.log('console', m.text().slice(0,200)); });
  await page.addInitScript({ path: path.join(__dirname, 'vt.js') });
  await page.goto(URL, { waitUntil:'load', timeout:90000 });
  // carga: avanzar el tiempo virtual hasta que estén los datos, el estilo y las fuentes
  const t0 = Date.now(); let ready = false;
  while (Date.now()-t0 < 180000) {
    ready = await page.evaluate(() => { window.__vt.step(16.7); return (typeof S!=="undefined" && !!S.predios) && document.getElementById('loading').style.display==='none' && map.loaded() && map.areTilesLoaded() && document.fonts.status==='loaded'; });
    if (ready) break; await sleep(40);
  }
  if (!ready) { console.log('no cargó'); await browser.close(); process.exit(1); }
  for (let i=0;i<10;i++) { await page.evaluate(()=>window.__vt.step(16.7)); await sleep(20); }
  await page.addScriptTag({ path: path.join(__dirname, 'tour.js') });
  const total = await page.evaluate(() => window.__tour.total);
  const N = Math.ceil(total*FPS), dt = 1000/FPS;
  console.log(`listo: ${total}s, ${N} fotogramas a ${FPS} fps`);
  let ff = null;
  if (FRAMES) fs.mkdirSync(FRAMES, { recursive:true });
  else { ff = spawn('ffmpeg', ['-y','-loglevel','error','-f','image2pipe','-framerate',String(FPS),'-i','-','-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-r',String(FPS), OUT], { stdio:['pipe','inherit','inherit'] }); }
  const tStart = Date.now();
  for (let f=0; f<N; f++) {
    await page.evaluate(dt => { const vt=window.__vt; window.__tour.update(vt.now()+dt); vt.step(dt); vt.step(0); vt.step(0); }, dt);
    for (let k=0; k<60; k++) { const ok = await page.evaluate(() => { window.__vt.step(0); return map.loaded() && map.areTilesLoaded(); }); if (ok) break; await sleep(50); }
    await page.evaluate(() => { window.__vt.step(0); window.__tour.post(); });
    let buf=null; for (let k=0;k<4 && !buf;k++) { try { buf = await page.screenshot({ type:'jpeg', quality:93, timeout:15000, animations:'allow', caret:'initial' }); } catch(e) { console.log('reintento captura', f, k, e.message.split('\n')[0]); await page.bringToFront(); await page.evaluate(()=>window.__vt.step(0)); } }
    if (!buf) throw new Error('captura imposible en el fotograma '+f);
    if (ff) { if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); }
    else fs.writeFileSync(path.join(FRAMES, `f${String(f).padStart(5,'0')}.jpg`), buf);
    if (f % Math.max(1,Math.round(FPS*2)) === 0) { const el=(Date.now()-tStart)/1000; console.log(`f ${f}/${N} escena ${await page.evaluate(()=>window.__tour.scene)} · ${el.toFixed(0)}s · ETA ${((N-f)*el/Math.max(1,f)).toFixed(0)}s`); }
  }
  if (ff) { ff.stdin.end(); await new Promise(r => ff.on('close', r)); }
  await browser.close(); console.log('fin', OUT);
})().catch(e => { console.error(e); process.exit(1); });
