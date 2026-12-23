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

## Narración (ElevenLabs) y reel

```
export ELEVENLABS_API_KEY=sk_...        # clave con permisos text_to_speech, text_to_voice y music (plan Starter o superior)
bash genera_audio.sh                    # narracion.json → docs/audio/esc_NN.mp3 (una llamada por escena, ~1.270 caracteres)
for n in 01 02 03 04 05 06 07 08 09 10; do ffmpeg -y -i ../../docs/audio/esc_$n.mp3 -af "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.25,areverse,atempo=1.05,aresample=48000" -ac 2 ../../docs/audio/wav/esc_$n.wav; done
python3 mezcla.py                       # → docs/tour_derrame_mapocho_v2_voz.mp4 (16:9) y docs/tour_derrame_mapocho_v2_reel.mp4 (9:16)
```

- `narracion.json`: guion por escena (números escritos en palabras para que la voz los lea bien), voz y modelo. Voz actual: «Fa - Podcast y academia» (chilena, de la biblioteca de ElevenLabs)
  Las voces generadas por Voice Design pronunciaban la «ll» rioplatense; las de biblioteca exigen plan pago por API.
- La voz sale a ~11 caracteres/s: cada escena del video se estira lo justo (`setpts`) para que quepa su narración + 0,4 s; el video
  pasa de 84,5 s a ~95 s. Si se re-graba el tour, conviene copiar esas duraciones a `dur` en `tour.js`.
- Reel: mapa con subtítulo arriba (recorte x 425–1355 → 1080×1254) y huincha de 4 indicadores debajo; pie libre para la interfaz de Instagram.

## Música de fondo (Eleven Music) y salida LinkedIn

```
# pista instrumental tensa de la duración del video (Starter: 17 min/mes, uso comercial en línea, sin atribución)
curl -X POST "https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128" -H "xi-api-key: $ELEVENLABS_API_KEY" -H "Content-Type: application/json" \
  -d '{"prompt":"Tense, uneasy, cinematic documentary underscore. Dark ambient synth pads, low sustained strings, slow pulsing sub bass, sparse ticking percussion, gradual build of unease, no melody hook, no vocals, minimal and restrained, suitable under a narrator voice.","music_length_ms":104000,"model_id":"music_v2_5","force_instrumental":true}' -o ../../docs/audio/musica_tensa.mp3
# mezcla bajo la voz: música a 0,28 con ducking (sidechaincompress) cuando habla, fade in 3 s / out 5 s, loudnorm −14 LUFS; el video se copia sin recodificar
#   → docs/tour_derrame_mapocho_v2_linkedin.mp4 (16:9 1920×1080 H.264 + AAC 48 kHz, lo que pide LinkedIn)
#   → docs/tour_derrame_mapocho_v2_reel.mp4 (9:16 con música; sin música queda en _reel_sinmusica.mp4)
```
