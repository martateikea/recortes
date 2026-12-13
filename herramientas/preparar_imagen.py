#!/usr/bin/env python3
"""Prepara una obra para la web Recortes.

Dos usos:

  Imagen nueva (escaneo o foto):
    python3 -I herramientas/preparar_imagen.py ORIGEN img/nombre.jpg --titulo "Título"
    - corrige la orientación, pasa a RGB y reduce a 1100 px de ancho como máximo
    - descarta TODOS los metadatos del original (GPS, cámara, fechas, autor)
    - añade la autoría (EXIF + XMP) y guarda en JPEG de calidad web
    - imprime la proporción alto/ancho para la lista `works` de index.html

  Imagen ya preparada (solo autoría, sin recomprimir):
    python3 -I herramientas/preparar_imagen.py --solo-autoria img/nombre.jpg --titulo "Título"

Necesita Pillow.
"""
import argparse
import io
import struct
import sys
import unicodedata
from pathlib import Path

from PIL import Image, ImageOps

AUTORA = "Marta Sarabia"
WEB = "https://martateikea.github.io/recortes/"
ANCHO_MAX = 1100
CALIDAD = 82


def ascii_simple(texto: str) -> str:
    """EXIF solo admite ASCII: quita tildes y símbolos."""
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")


def xml_escape(texto: str) -> str:
    return (texto.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def bloque_exif(titulo: str, anio: int) -> bytes:
    exif = Image.Exif()
    exif[0x013B] = AUTORA                                              # Artist
    exif[0x8298] = f"Copyright (c) {anio} {AUTORA}. Todos los derechos reservados."  # Copyright
    exif[0x010E] = ascii_simple(f"{titulo}. Collage analogico de {AUTORA}. {WEB}")  # ImageDescription
    datos = exif.tobytes()
    if not datos.startswith(b"Exif\x00\x00"):
        datos = b"Exif\x00\x00" + datos
    return datos


def bloque_xmp(titulo: str, anio: int) -> bytes:
    t, a, w = xml_escape(titulo), xml_escape(AUTORA), xml_escape(WEB)
    paquete = f"""<?xpacket begin="﻿" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about=""
    xmlns:dc="http://purl.org/dc/elements/1.1/"
    xmlns:xmpRights="http://ns.adobe.com/xap/1.0/rights/"
    xmlns:plus="http://ns.useplus.org/ldf/xmp/1.0/">
   <dc:title><rdf:Alt><rdf:li xml:lang="x-default">{t}</rdf:li></rdf:Alt></dc:title>
   <dc:creator><rdf:Seq><rdf:li>{a}</rdf:li></rdf:Seq></dc:creator>
   <dc:rights><rdf:Alt><rdf:li xml:lang="x-default">© {anio} {a}. Obra original. Todos los derechos reservados. Para usarla, pide permiso a la autora.</rdf:li></rdf:Alt></dc:rights>
   <xmpRights:Marked>True</xmpRights:Marked>
   <xmpRights:WebStatement>{w}</xmpRights:WebStatement>
   <plus:DataMining>http://ns.useplus.org/ldf/vocab/DMI-PROHIBITED</plus:DataMining>
  </rdf:Description>
 </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""
    return b"http://ns.adobe.com/xap/1.0/\x00" + paquete.encode("utf-8")


def segmento(marcador: int, carga: bytes) -> bytes:
    if len(carga) + 2 > 0xFFFF:
        raise ValueError("bloque de metadatos demasiado grande")
    return struct.pack(">BBH", 0xFF, marcador, len(carga) + 2) + carga


def inyectar_autoria(jpeg: bytes, titulo: str, anio: int) -> bytes:
    """Sustituye los metadatos EXIF/XMP/IPTC de un JPEG sin recomprimir la imagen."""
    if jpeg[:2] != b"\xff\xd8":
        raise ValueError("no es un JPEG")
    i, conservar, app0 = 2, [], b""
    while i < len(jpeg):
        if jpeg[i] != 0xFF:
            raise ValueError("JPEG mal formado")
        marcador = jpeg[i + 1]
        if marcador == 0xDA:                       # inicio de los datos de imagen: el resto se copia tal cual
            resto = jpeg[i:]
            break
        largo = struct.unpack(">H", jpeg[i + 2:i + 4])[0]
        seg = jpeg[i:i + 2 + largo]
        if marcador == 0xE0 and not app0:
            app0 = seg                             # JFIF
        elif marcador in (0xE1, 0xED):             # EXIF/XMP y IPTC antiguos: fuera
            pass
        else:
            conservar.append(seg)                  # tablas, perfil de color (ICC), etc.
        i += 2 + largo
    else:
        raise ValueError("JPEG sin datos de imagen")
    nuevos = segmento(0xE1, bloque_exif(titulo, anio)) + segmento(0xE1, bloque_xmp(titulo, anio))
    return b"\xff\xd8" + app0 + nuevos + b"".join(conservar) + resto


def preparar(origen: Path, destino: Path, titulo: str, anio: int) -> None:
    im = Image.open(origen)
    im = ImageOps.exif_transpose(im).convert("RGB")
    if im.width > ANCHO_MAX:
        im = im.resize((ANCHO_MAX, round(im.height * ANCHO_MAX / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=CALIDAD, optimize=True, progressive=True)  # sin exif= ni icc: metadatos fuera
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(inyectar_autoria(buf.getvalue(), titulo, anio))
    print(f"{destino}  {im.width}x{im.height}  proporcion alto/ancho: {im.height / im.width:.3f}")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("rutas", nargs="+", help="ORIGEN DESTINO, o solo la imagen con --solo-autoria")
    p.add_argument("--titulo", required=True)
    p.add_argument("--anio", type=int, default=2026)
    p.add_argument("--solo-autoria", action="store_true")
    a = p.parse_args()
    if a.solo_autoria:
        ruta = Path(a.rutas[0])
        ruta.write_bytes(inyectar_autoria(ruta.read_bytes(), a.titulo, a.anio))
        with Image.open(ruta) as im:
            im.load()
            print(f"{ruta}  autoria anadida ({im.width}x{im.height})")
    else:
        if len(a.rutas) != 2:
            p.error("hacen falta ORIGEN y DESTINO")
        preparar(Path(a.rutas[0]), Path(a.rutas[1]), a.titulo, a.anio)
    return 0


if __name__ == "__main__":
    sys.exit(main())
