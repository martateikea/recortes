#!/usr/bin/env python3
"""Reel corto de una postal: la postal entera, zoom lento hasta un detalle y una frase.

Uso:
  python3 -I herramientas/reel/postal_reel.py FOTO SALIDA.mp4 --detalle X,Y,ANCHO \\
      --titulo "Palmeras" --frase "Lo ves." --remate "Y la calma."
--detalle: esquina superior izquierda y ancho del detalle, en píxeles de la foto original
(el alto sale solo, en vertical 9:16). Necesita Pillow, ffmpeg y node con Playwright.
"""
import argparse, os, subprocess, tempfile
from PIL import Image, ImageOps

W, H, FPS, BG = 1080, 1920, 30, (243, 243, 240)
AQUI = os.path.dirname(os.path.abspath(__file__))

def suave(t):
    return 4*t*t*t if t < .5 else 1 - (-2*t + 2)**3 / 2

def main():
    a = argparse.ArgumentParser(); a.add_argument('foto'); a.add_argument('salida')
    a.add_argument('--detalle', required=True); a.add_argument('--titulo', required=True)
    a.add_argument('--frase', required=True); a.add_argument('--remate', default='')
    a = a.parse_args()
    dx, dy, dw = map(int, a.detalle.split(','))
    foto = ImageOps.exif_transpose(Image.open(a.foto)).convert('RGB')

    # Lienzo a doble resolución con la postal centrada y algo de margen
    E = 2; CW, CH = W*E, H*E
    k = min((CW - 160*E) / foto.width, (CH - 380*E) / foto.height)
    pw, ph = round(foto.width*k), round(foto.height*k)
    px, py = (CW - pw)//2, (CH - ph)//2 + 40*E
    lienzo = Image.new('RGB', (CW, CH), BG); lienzo.paste(foto.resize((pw, ph), Image.LANCZOS), (px, py))

    # Encuadre inicial (todo) y final (el detalle, en 9:16, centrado en la caja pedida)
    dh = dw * 16 / 9
    cx, cy = px + (dx + dw/2)*k, py + (dy + dw*1.25/2)*k   # centro aproximado del detalle
    fw, fh = dw*k, dh*k
    ini = (0, 0, CW, CH); fin = (cx - fw/2, cy - fh/2, cx + fw/2, cy + fh/2)

    tramos = [(0.6, 0), (3.6, 'zoom'), (3.8, 1)]   # quieto en la postal, zoom, quieto en el detalle con la frase
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['node', os.path.join(AQUI, 'postal_rotulos.js'), tmp, a.titulo, a.frase, a.remate], check=True)
        n = 0
        for dur, modo in tramos:
            for i in range(round(dur*FPS)):
                t = 0 if modo == 0 else 1 if modo == 1 else suave((i+1) / round(dur*FPS))
                caja = tuple(ini[j] + (fin[j] - ini[j])*t for j in range(4))
                lienzo.resize((W, H), Image.LANCZOS, box=caja).save(f'{tmp}/f{n:04d}.png', compress_level=1); n += 1
        zoom_fin = 0.6 + 3.6
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', f'{tmp}/f%04d.png',
            '-loop', '1', '-i', f'{tmp}/titulo.png', '-loop', '1', '-i', f'{tmp}/frase.png', '-filter_complex',
            f"[0:v][1:v]overlay=shortest=1:enable='between(t,0.2,{zoom_fin})'[a];"
            f"[a][2:v]overlay=shortest=1:enable='gte(t,{zoom_fin + 0.2})',format=yuv420p[v]",
            '-map', '[v]', '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-r', str(FPS),
            '-movflags', '+faststart', a.salida], check=True)
    print(a.salida, f'{n/FPS:.1f} s')

if __name__ == '__main__':
    main()
