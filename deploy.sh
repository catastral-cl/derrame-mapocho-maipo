#!/usr/bin/env bash
# Publica la página en exp.catastral.cl/derrame: copia viz/ (derrame.html + derrame-data/) al servidor estático.
# Uso: ./deploy.sh [--dry-run]
set -euo pipefail
VPS="${DEPLOY_HOST:?define DEPLOY_HOST=usuario@servidor}"; DEST="${DEPLOY_DEST:-/var/www/exp.catastral.cl}"   # el host se pasa por entorno, no va en el repo
DRY=""; [ "${1:-}" = "--dry-run" ] && DRY="--dry-run"
cd "$(dirname "$0")"
for f in viz/derrame-data/*.geojson viz/derrame-data/*.json; do gzip -k -9 -f "$f"; done   # nginx sirve el .gz (gzip_static)
V=$(date +%Y%m%d%H%M)
TMP=$(mktemp); trap 'rm -f "$TMP"' EXIT
SIZE=$(stat -f %z viz/derrame-data/predios.geojson 2>/dev/null || stat -c %s viz/derrame-data/predios.geojson)
sed "s|__V__|$V|g; s|__SIZE__|$SIZE|g" viz/derrame.html > "$TMP"; chmod 644 "$TMP"   # mktemp crea 0600 y nginx respondería 403
rsync -av $DRY --delete viz/derrame-data/ "$VPS:$DEST/derrame-data/"
rsync -av $DRY "$TMP" "$VPS:$DEST/derrame.html"
[ -z "$DRY" ] && curl -s -o /dev/null -w "exp.catastral.cl/derrame -> %{http_code}\n" https://exp.catastral.cl/derrame
