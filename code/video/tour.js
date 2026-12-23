// Recorrido guiado sobre exp.catastral.cl/derrame. Se inyecta con los datos ya cargados. Usa tiempo virtual (__vt).
(() => {
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const css = document.createElement('style'); css.textContent = `
  .legend, #tip { display:none !important; }
  #tour-cap { position:absolute; left:26px; bottom:44px; max-width:700px; z-index:9; background:rgba(11,15,20,.9); border-left:4px solid var(--rio);
    padding:18px 24px 20px 22px; box-shadow:0 14px 40px rgba(0,0,0,.55); backdrop-filter:blur(6px); opacity:0; }
  #tour-cap .k { font-size:12px; letter-spacing:.14em; text-transform:uppercase; color:var(--rio); margin-bottom:6px; }
  #tour-cap .t { font-family:var(--font-serif); font-size:31px; line-height:1.15; color:#fff; }
  #tour-cap .b { font-size:16.5px; line-height:1.45; color:var(--text-2); margin-top:10px; }
  #tour-cap .b b { color:#fff; font-weight:500; }
  #tour-cap .sw { width:.85em; height:.85em; vertical-align:-.08em; }
  #tour-bar { position:absolute; left:0; bottom:0; height:4px; width:0; background:var(--rio); z-index:9; box-shadow:0 0 10px rgba(57,255,20,.7); }
  .tour-hl { box-shadow:0 0 0 2px var(--rio), 0 0 26px rgba(57,255,20,.45) !important; transition:none !important; }
  #ticker .run { animation:none !important; }
  .maplibregl-ctrl-top-right { display:none !important; }
`; document.head.appendChild(css);
const mapEl = $('#map');
const cap = document.createElement('div'); cap.id='tour-cap'; cap.innerHTML='<div class="k"></div><div class="t"></div><div class="b"></div>'; mapEl.appendChild(cap);
const bar = document.createElement('div'); bar.id='tour-bar'; mapEl.appendChild(bar);
const run = $('#ticker .run');

const F = fmt;
const tile = i => $$('#tot div')[i], tileTxt = i => tile(i).querySelector('b').textContent, tileN = i => (tile(i).querySelector('small').textContent.match(/\(([\d.]+) predios\)/)||[])[1];
const SW = c => `<span class="sw" style="background:var(--${c})"></span>`;

// predio de muestra: Melipilla, directo, con frutales, cerca de la red, tamaño legible
const cand = S.predios.features.filter(f => { const p=f.properties; return p.nombre_comuna==='MELIPILLA' && p.categoria==='directo' && p.ha_frutal>15 && p.dist_m>=60 && p.dist_m<=400 && p.area_ha>=25 && p.area_ha<=140 && p.ha_riego<=p.area_ha && p.ha_riego>=p.area_ha*0.6; })
  .sort((a,b)=>b.properties.ha_frutal-a.properties.ha_frutal);
const SEL = cand[0] || S.predios.features.find(f=>f.properties.categoria==='directo');
const ring = SEL.geometry.type==='Polygon' ? SEL.geometry.coordinates[0] : SEL.geometry.coordinates[0][0];
const SELC = [ring.reduce((s,c)=>s+c[0],0)/ring.length, ring.reduce((s,c)=>s+c[1],0)/ring.length];
// capa de realce del predio elegido
const origSet = overlay.setProps.bind(overlay); let selOn=false;
overlay.setProps = props => { if (props.layers && selOn) props.layers = [...props.layers, new deck.GeoJsonLayer({ id:'tour-sel', data:SEL, filled:false, stroked:true, getLineColor:[255,255,255,255], getLineWidth:3.5, lineWidthUnits:'pixels', parameters:{depthTest:false} })]; origSet(props); };

const setSel = v => { const s=$('#'+v.id); s.value=v.value; s.dispatchEvent(new Event('change')); };
let hlSel = [];
const setHl = sels => { hlSel = sels; };
const kpi = $('#kpi'); let scrollT = 0;
const tcase = s => (s||'').toLowerCase().replace(/(^|\s)\S/g, c => c.toUpperCase());
let capState = { html:null, t0:0 };
const setCap = (k,t,b) => { const h = k+'|'+t+'|'+b; if (h===capState.html) return; capState = {html:h, t0:TOUR.now, k,t,b, pendingSwap:true}; };

const SCENES = [
 { dur:6.5, cam:{...VISTAS.valle}, jump:true,
   cap:['Derrame de Los Bronces · desde el 25 de noviembre de 2026', 'El relave bajó por el río San Francisco al Mapocho y al Maipo, hasta el mar', 'Mapa de <b>exp.catastral.cl/derrame</b>: los pulsos de luz recorren el agua en el sentido del flujo'] },
 { dur:8, fly:{...VISTAS.cordillera, duration:4500},
   cap:['Origen', 'Mina Los Bronces, de Anglo American', 'La línea roja es el trayecto simulado del relave hasta el río San Francisco, en la precordillera de Lo Barnechea'] },
 { dur:8, fly:{center:[-70.66,-33.44], zoom:10.9, pitch:58, bearing:-75, duration:5000}, hl:['#fijos div:nth-child(1)'],
   cap:['Red afectada', `${tileTxtFijos(0)} de río: San Francisco, Mapocho y Maipo bajo`, 'Todo el Mapocho nace aguas abajo del derrame: cruza Santiago y se junta con el Maipo en El Monte'] },
 { dur:8, fly:{center:[-70.905,-33.60], zoom:12.3, pitch:60, bearing:30, duration:5000}, hl:['#fijos div:nth-child(2)'],
   cap:['Bocatomas', `33 bocatomas toman de esos ríos y reparten el agua por ${tileTxtFijos(1)} de canales`, 'Los puntos magenta marcan dónde cada canal toma del río; la fuente la declara la CNR, no se infiere'] },
 { dur:8.5, fly:{center:[-71.17,-33.66], zoom:11.4, pitch:55, bearing:15, duration:4500},
   cap:['Predio por predio', `${tileTxt(0)} predios agrícolas del SII a menos de 1 km de la red`, `${SW('directo')}<b>Azul</b>: hoy riega (impacto directo) · ${SW('potencial')}<b>Ámbar</b>: secano arable, podría regarse (potencial) · ${SW('sinpot')}<b>Gris</b>: sin potencial`] },
 { dur:8.5, fly:{center:SELC, zoom:14.1, pitch:52, bearing:20, duration:3800}, at:[[3.6, ()=>{ selOn=true; $('#ficha').innerHTML=fichaHTML(SEL.properties); setHl(['#ficha']); const f=$('#ficha'); scrollT = f.getBoundingClientRect().top - kpi.getBoundingClientRect().top + kpi.scrollTop - 90; }]],
   cap:['La ficha de cada predio', 'Rol, clase de suelo SII, uso de la tierra CIREN y avalúo fiscal', `Este predio de Melipilla: <b>${F(SEL.properties.area_ha)} ha</b>, <b>${F(SEL.properties.ha_riego)} ha bajo riego</b>, ${F(SEL.properties.ha_frutal)} ha de frutales (${(SEL.properties.especie||'').toLowerCase()}), a ${F(SEL.properties.dist_m)} m del canal ${tcase(SEL.properties.cauce)||'afectado'}`] },
 { dur:10, fly:{center:[-71.05,-33.62], zoom:10.2, pitch:45, bearing:20, duration:3200}, hl:['#banda'],
   at:[[0.2, ()=>{ selOn=false; setHl(['#banda']); scrollT=0; }], [3.2, ()=>{ setSel({id:'banda',value:'250'}); setHl(['#banda','#tot div:nth-child(3)']); setCap('Filtrar por distancia', `A 250 m de la red: ${tileTxt(2)} bajo riego en ${F(+tileN(2).replace(/\./g,''))} predios`, 'Los indicadores de la derecha se recalculan con cada filtro'); }],
        [6.6, ()=>{ setSel({id:'banda',value:'100'}); setCap('Filtrar por distancia', `En la ribera misma, a 100 m: ${tileTxt(2)} bajo riego en ${F(+tileN(2).replace(/\./g,''))} predios`, 'Los indicadores de la derecha se recalculan con cada filtro'); }]],
   cap:['Filtrar por distancia', `Hasta 1.000 m: ${tileTxt(2)} bajo riego hoy`, 'Los indicadores de la derecha se recalculan con cada filtro'] },
 { dur:9, hl:['#comuna'],
   at:[[0.3, ()=>{ setSel({id:'banda',value:'1000'}); setSel({id:'comuna',value:'MELIPILLA'}); setHl(['#comuna','#tot div:nth-child(1)','#tot div:nth-child(3)']); }],
        [2.2, ()=>setCap('Por comuna', `Melipilla: ${tileTxt(2)} bajo riego en ${F(+tileN(2).replace(/\./g,''))} predios, la mayor exposición del valle`, 'Le siguen María Pinto, El Monte, Curacaví y Talagante: los canales Mallarauco y Las Mercedes llevan el agua del Mapocho hasta allí')]],
   cap:['Por comuna', '', ''] },
 { dur:9.5, at:[[0.3, ()=>{ $('#reset').click(); setHl(['#tot div:nth-child(3)','#tot div:nth-child(4)','#tot div:nth-child(5)']); }],
        [2.0, ()=>setCap('Toda la caja, de la cordillera al mar', `${tileTxt(2)} bajo riego hoy · ${tileTxt(3)} de potencial · ${tileTxt(4)} de avalúo fiscal`, `${tileTxt(0)} predios en 23 comunas; ${tileTxt(5)} de frutales y viñas y ${tileTxt(6)} de hortalizas y cultivos anuales (CIREN)`)]],
   cap:['Toda la caja, de la cordillera al mar', '', ''] },
 { dur:8.5, ease:{bearing:VISTAS.valle.bearing+35, pitch:58, duration:8500}, at:[[0.1, ()=>setHl([])]],
   cap:['Exposición no es riego comprobado', 'Método, datos y código abiertos', '<b>exp.catastral.cl/derrame</b> · fuentes: SII 2026S2, CNR y CIREN (IDE MINAGRI), DGA, OpenStreetMap · <b>catastral.cl</b>'] },
];
function tileTxtFijos(i){ return $$('#fijos div')[i].querySelector('b').textContent; }
// (las plantillas de arriba se evalúan al construir SCENES: fijos ya está renderizado, tot también)
let starts = []; let acc = 0; for (const s of SCENES) { starts.push(acc); acc += s.dur; }
const TOTAL = acc;
const TOUR = window.__tour = { now:0, total:TOTAL, scene:-1, fired:new Set() };

function update(ms){
  const t = ms/1000; TOUR.now = t;
  let i = SCENES.findIndex((s,k) => t < starts[k]+s.dur); if (i<0) i = SCENES.length-1;
  const s = SCENES[i], lt = t - starts[i];
  if (i !== TOUR.scene) {
    TOUR.scene = i;
    if (s.jump) map.jumpTo(s.cam);
    if (s.fly) map.flyTo({...s.fly, essential:true});
    if (s.ease) map.easeTo({...s.ease, essential:true, easing: x => x});
    if (s.hl) setHl(s.hl);
    if (s.cap) setCap(...s.cap);
  }
  for (const [at, fn] of (s.at||[])) { const key = i+':'+at; if (lt >= at && !TOUR.fired.has(key)) { TOUR.fired.add(key); fn(); } }
  // leyenda: aparece 0.5 s después de empezar la escena (o del cambio), se va 0.5 s antes del final
  const since = t - capState.t0;
  if (capState.pendingSwap && since >= 0) { cap.querySelector('.k').innerHTML = capState.k; cap.querySelector('.t').innerHTML = capState.t; cap.querySelector('.b').innerHTML = capState.b; cap.querySelector('.b').style.display = capState.b ? '' : 'none'; capState.pendingSwap=false; }
  const left = starts[i]+s.dur - t;
  let op = Math.min(1, since/0.55); if (left < 0.5 && i < SCENES.length-1) op = Math.min(op, left/0.5);
  if (!capState.t || capState.t==='') op = 0;
  cap.style.opacity = op; cap.style.transform = `translateY(${(1-Math.min(1,since/0.55))*10}px)`;
  bar.style.width = (t/TOTAL*100)+'%';
  if (run) run.style.transform = `translateX(-${(ms/150000)%1*50}%)`;
  kpi.scrollTop += (scrollT - kpi.scrollTop)*0.12;
}
TOUR.update = update;
// se llama al final de cada fotograma: render() reconstruye las tarjetas, así que el realce se aplica después
TOUR.post = () => { const t = TOUR.now;
  $$('.tour-hl').forEach(e => { e.classList.remove('tour-hl'); e.style.boxShadow=''; });
  hlSel.flatMap(s=>$$(s)).forEach(e => { e.classList.add('tour-hl'); e.style.boxShadow = `0 0 0 2px var(--rio), 0 0 ${18+10*Math.sin(t*4)}px rgba(57,255,20,${.3+.2*Math.sin(t*4)})`; }); };
})();
