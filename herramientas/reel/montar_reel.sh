#!/usr/bin/env bash
# Monta el reel de lanzamiento de Recortes (1080×1920, 30 fps, sin audio: la música se pone en Instagram).
# Uso: herramientas/reel/montar_reel.sh VIDEO_REVISTA VIDEO_RECORTE SALIDA.mp4
#   VIDEO_REVISTA: pasando páginas (IMG_3237)   VIDEO_RECORTE: recortando desde arriba (IMG_3239)
# Necesita ffmpeg, node con Playwright y Python con Pillow.
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$AQUI/../.." && pwd)
REVISTA=$1; RECORTE=$2; SALIDA=$3
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

# 1. Rótulos y recorrido por la pared
node "$AQUI/grabar_rotulos.js" "$AQUI/rotulos.html" "$TMP"
node "$AQUI/grabar_pared.js" "$REPO/index.html" "$TMP/pared"

# 2. La pared dentro del marco de móvil
python3 -I - "$TMP" <<'EOF'
import sys, glob
from PIL import Image, ImageDraw, ImageFilter
T = sys.argv[1]
fondo = Image.open(f'{T}/fondo.png').convert('RGB')
W, H, X, Y = 664, 1090, 208, 400          # móvil escalado y centrado, libre de la zona del pie de Instagram
masc = Image.new('L', (W, H), 0); ImageDraw.Draw(masc).rounded_rectangle((0, 0, W-1, H-1), 40, fill=255)
sombra = Image.new('RGBA', fondo.size, (0, 0, 0, 0))
ImageDraw.Draw(sombra).rounded_rectangle((X, Y+30, X+W, Y+H+30), 40, fill=(0, 0, 0, 90))
sombra = sombra.filter(ImageFilter.GaussianBlur(30))
base = fondo.convert('RGBA'); base.alpha_composite(sombra); base = base.convert('RGB')
for i, f in enumerate(sorted(glob.glob(f'{T}/pared/f*.png'))):
    c = base.copy(); c.paste(Image.open(f).convert('RGB').resize((W, H), Image.LANCZOS), (X, Y), masc)
    c.save(f'{T}/pared/c{i:04d}.png', compress_level=1)
EOF

# 3. Montaje: tres tramos de vídeo con rótulo, la pared y el cierre (el corte a cámara lenta)
V="scale=1080:1920:flags=lanczos,hqdn3d=1.5:1.5:3:3,eq=contrast=1.06:saturation=1.08,fps=30,setsar=1"
ffmpeg -loglevel error -y \
  -ss 1 -t 6 -i "$REVISTA" \
  -ss 0 -t 4 -i "$RECORTE" \
  -ss 29.5 -t 4 -i "$RECORTE" \
  -framerate 30 -i "$TMP/pared/c%04d.png" \
  -ss 33.5 -t 1.06 -i "$RECORTE" \
  -loop 1 -i "$TMP/t1.png" -loop 1 -i "$TMP/t2.png" -loop 1 -i "$TMP/cierre.png" \
  -filter_complex "
   [0:v]setpts=(PTS-STARTPTS)/3,$V,trim=duration=2[a];
   [1:v]setpts=(PTS-STARTPTS)/2,$V,trim=duration=2[b];
   [2:v]setpts=(PTS-STARTPTS)/1.33,$V,trim=duration=3[c];
   [a][b]concat=n=2:v=1[ab];
   [ab][5:v]overlay=shortest=1:enable='gte(t,0.15)'[ab1];
   [c][6:v]overlay=shortest=1:enable='gte(t,0.3)'[c1];
   [3:v]fps=30,setsar=1,tpad=stop_mode=clone:stop_duration=0.3[d];
   [4:v]setpts=(PTS-STARTPTS)*2,scale=1080:1920:flags=lanczos,hqdn3d=1.5:1.5:3:3,eq=contrast=1.04:brightness=-0.10:saturation=0.85,vignette=PI/4,fps=30,setsar=1,tpad=stop_mode=clone:stop_duration=0.6[e0];
   [e0][7:v]overlay=shortest=1:enable='gte(t,0.2)'[e];
   [ab1][c1][d][e]concat=n=4:v=1,format=yuv420p[out]" \
  -map "[out]" -an -c:v libx264 -preset slow -crf 18 -r 30 -movflags +faststart "$SALIDA"
ffprobe -v error -show_entries format=duration:stream=width,height -of csv=p=0 "$SALIDA"
