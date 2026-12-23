// Tiempo virtual: la página avanza solo cuando el grabador llama a __vt.step(ms).
(() => {
  let now = 0; let q = [];
  const perf = performance;
  perf.now = () => now;
  window.requestAnimationFrame = cb => { q.push(cb); return q.length; };
  window.cancelAnimationFrame = () => {};
  window.__vt = {
    step(ms){ now += ms; const cbs = q; q = []; for (const cb of cbs) { try { cb(now); } catch(e){ console.error('rAF', e); } } return cbs.length; },
    now: () => now, pending: () => q.length
  };
})();
