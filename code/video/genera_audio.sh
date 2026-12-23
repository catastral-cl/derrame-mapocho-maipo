#!/bin/bash
# Genera la narración por escena con ElevenLabs (lee code/video/narracion.json) → docs/audio/esc_NN.mp3
# uso: ELEVENLABS_API_KEY=sk_... bash genera_audio.sh [solo_escena]
set -e; cd "$(dirname "$0")"; OUT=../../docs/audio; mkdir -p $OUT
[ -z "$ELEVENLABS_API_KEY" ] && { echo "falta ELEVENLABS_API_KEY"; exit 1; }
VOZ=$(python3 -I -c "import json;print(json.load(open('narracion.json'))['voz']['id'])")
MOD=$(python3 -I -c "import json;print(json.load(open('narracion.json'))['voz']['modelo'])")
for n in $(python3 -I -c "import json;print(' '.join(str(e['n']) for e in json.load(open('narracion.json'))['escenas']))"); do
  [ -n "$1" ] && [ "$1" != "$n" ] && continue
  f=$OUT/esc_$(printf %02d $n).mp3
  python3 -I -c "
import json,sys; d=json.load(open('narracion.json')); e=[x for x in d['escenas'] if x['n']==$n][0]
print(json.dumps({'text':e['texto'],'model_id':'$MOD','language_code':'es','voice_settings':{'stability':0.6,'similarity_boost':0.8,'style':0.0,'use_speaker_boost':True,'speed':json.load(open('narracion.json'))['voz'].get('velocidad',1.0)}}))" > /tmp/_tts_$n.json
  code=$(curl -s -o "$f" -w "%{http_code}" -X POST "https://api.elevenlabs.io/v1/text-to-speech/$VOZ?output_format=mp3_44100_128" \
    -H "xi-api-key: $ELEVENLABS_API_KEY" -H "Content-Type: application/json" --data-binary @/tmp/_tts_$n.json)
  rm -f /tmp/_tts_$n.json
  [ "$code" != "200" ] && { echo "escena $n: HTTP $code"; cat "$f"; echo; rm -f "$f"; exit 1; }
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  echo "escena $n: ${dur}s → $f"
done
