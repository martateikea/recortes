---
name: subir-obra
description: Añade o sustituye una obra (collage, página del cuaderno, postal) en la web Recortes de Marta Sarabia. Úsala siempre que Marta suba una imagen nueva para la web, mande un escaneo mejor de una pieza que ya está, o pida cambiar el título o la posición de una obra. Prepara la imagen (tamaño web, sin metadatos del original, con autoría), la coloca en la pared y la lista, revisa privacidad y la publica en GitHub.
---

# Subir una obra a Recortes

La web es `index.html` (un solo archivo) con las imágenes en `img/`, publicada con GitHub Pages desde la rama `main` en https://martateikea.github.io/recortes/. Cada imagen que entra en la web pasa por los mismos pasos, sin excepciones: así ninguna se escapa a tamaño de impresión o con el GPS del móvil dentro.

Habla con Marta en español, directo y sin exceso de formato.

## 1. Lo que hace falta saber antes

- **Título.** Los títulos los pone Marta. Si no lo da, usa uno provisional descriptivo y díselo.
- **Dónde va.** Sala 1 (collage suelto), Sala 2 (Cuaderno de Japón, archivos `japon-*`) u otra serie nueva. Si es una serie nueva (por ejemplo las postales), no la improvises: propón la sala y pregunta.
- **Si sustituye a otra.** Un escaneo mejor de una pieza existente reutiliza el mismo nombre de archivo y su sitio en la pared; solo cambia la proporción si hace falta.
- Mira la imagen antes de nada: escaneo torcido, bordes blancos del escáner, reflejos. Si hay borde, recórtalo antes de preparar (como se hizo con «Creamos mundos»).

## 2. Preparar la imagen

```bash
python3 -I herramientas/preparar_imagen.py RUTA_ORIGINAL img/nombre-en-minusculas.jpg --titulo "Título"
```

El script reduce a 1100 px de ancho como máximo, corrige la orientación, borra todos los metadatos del original (GPS, cámara, fecha, nombre del dispositivo) y escribe la autoría en EXIF y XMP: © Marta Sarabia, todos los derechos reservados, la URL de la web y la marca de «minería de datos prohibida» (PLUS DataMining). Imprime la proporción alto/ancho.

Nombre de archivo: minúsculas, sin tildes ni espacios, con guiones (`cafe-comercial.jpg`).

Si solo cambia el título de una obra ya preparada, actualiza la autoría sin recomprimir:

```bash
python3 -I herramientas/preparar_imagen.py --solo-autoria img/nombre.jpg --titulo "Nuevo título"
```

## 3. Colocarla en la web

En `index.html`, la lista `works` tiene una fila por obra:

```js
["archivo","Título",ancho_en_pared,fila,columna,proporcion_alto_ancho,"publicación opcional"]
```

- `fila` 0–2 y `columna` 0–8 indexan `ROW` y `COL`. Las columnas 0–6 son la Sala 1; la 7 y la 8 están tras el separador de la Sala 2.
- Busca un hueco libre. No pongas una obra encima del texto «Aquí no hay Ctrl+Z» (columna 5, fila 1), del título (columna 0–1 arriba a la izquierda, comprueba en pantalla) ni del texto de la Sala 2 (columna 7, fila 0).
- Anchos habituales: 250–340. Las piezas de una fila cuelgan centradas en la misma línea.
- Si no queda hueco, amplía la pared (`W`, `COL`) en vez de apretar, y avisa a Marta.
- Texto propio de la obra (si lo tiene): añade la entrada en el mapa `texts` con el archivo como clave.

## 4. Comprobar

Abre la página con Playwright (Chromium ya está instalado) a tamaño escritorio y de móvil (iPhone 13). Revisa: la obra carga, no se solapa con nada en la pared, sale en la lista y su ficha abre con el título correcto, y la consola no da errores. Si Marta tiene un borrador en claude.ai, actualízalo también para que no se desincronice.

## 5. Privacidad

Antes de publicar, usa la skill `revision-privacidad` si está disponible, centrada solo en lo nuevo: caras de personas reconocibles que no salen de revistas, menores, direcciones, matrículas, datos de un viaje en curso, nombres de clientes. Las fechas de viajes pasados no son problema. Confirma que la imagen no tiene EXIF de origen:

```bash
python3 -I -c "from PIL import Image; e=Image.open('img/NOMBRE.jpg').getexif(); print(dict(e))"
```

Solo deben salir Artist, Copyright e ImageDescription.

## 6. Publicar

Commit en `main` con un mensaje en español que diga qué obra entra («Añade "Título" a la Sala 1»), firmado como Marta, y push. GitHub Pages tarda uno o dos minutos en actualizar.

## Lo que ya está y no hay que repetir

- Línea de derechos (`.legal`) en la lista, en «Sobre mí» y en cada ficha.
- `<meta name="robots" content="noai, noimageai">` en la cabecera.
- `robots.txt` que bloquea los rastreadores de IA conocidos. Ojo: en `martateikea.github.io/recortes/` los rastreadores solo leen el robots.txt de la raíz del dominio, así que este archivo empieza a contar de verdad cuando la web tenga dominio propio. Si sale un rastreador nuevo de IA, añádelo a la lista.

- Estadísticas sin cookies con GoatCounter (panel en https://martateikea-recortes.goatcounter.com). Cada ficha abierta cuenta como `/obra/<archivo>`, así que una obra nueva se mide sola sin tocar nada. Si añades un botón importante, mételo en el listener de clics del final de `index.html`.

## Lo que esto no hace

Nada de esto impide técnicamente que alguien descargue una imagen. Sirve para que la autoría viaje con el archivo, para dejar constancia de que no se autoriza su uso para entrenar IA, y para que cualquier copia sea de baja resolución. No añadas marcas de agua visibles sobre la obra salvo que Marta lo pida.
