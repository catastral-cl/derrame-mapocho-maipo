# Video del recorrido (tour) de exp.catastral.cl/derrame

Graba la página en vivo fotograma a fotograma con tiempo virtual (sin saltos aunque el mapa tarde en cargar teselas).

```
cd code/video && npm i playwright && npx playwright install chromium
node record.js 30 ../../docs/tour_derrame_mapocho_v2_master.mp4      # ~30 min, 1920×1080 a 30 fps, crf 18
ffmpeg -i ../../docs/tour_derrame_mapocho_v2_master.mp4 -c:v libx264 -crf 23 -preset slow -pix_fmt yuv420p -movflags +faststart -an ../../docs/tour_derrame_mapocho_v2.mp4
```

- `vt.js`: reemplaza `requestAnimationFrame` y `performance.now` por un reloj que avanza solo cuando el grabador lo pide.
- `tour.js`: el guion (10 escenas: cámara, filtros, realce de indicadores, leyendas) sobre el DOM y el estado `S` de la página.
- `record.js`: Playwright (Chromium con ventana, para usar la GPU) → ffmpeg. `node record.js 2 prev.mp4 frames/` deja los fotogramas sueltos para revisar.
