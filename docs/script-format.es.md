# Formato del guion

[English](script-format.md) · **Español**

Un reel es una carpeta con un `script.json`, tu grabación y tus imágenes. Los nombres de los campos van en inglés.

```
my-reel/
  script.json
  voice.mp3        o take-1.mov, take-2.mov
  music.mp3        opcional
  screens/         tus imágenes
```

```
python engine/make.py my-reel                     el video completo
python engine/make.py my-reel --sheet             solo una hoja de cuadros, en segundos
python engine/make.py my-reel --clip a.mov b.mov  usa estas grabaciones
python engine/make.py my-reel --out final.mp4     lo guarda aquí
```

Sale `out/<id>.mp4`. La versión anterior pasa a `out/previous/`. La hoja de cuadros es `work/<id>/sheet.jpg`. Solo se dibujan otra vez las escenas que cambias.

El ejemplo completo está en [examples/four-questions/script.json](../examples/four-questions/script.json).

## Arriba del todo

| Campo | Qué es |
|---|---|
| `id` | Nombre del archivo que sale |
| `language` | Idioma de la voz: `en`, `es`, `pt`... |
| `handle` | Etiqueta pequeña arriba |
| `voice` o `clips` | Una grabación, o una lista en orden |
| `misheard` | Palabras que se oyen mal: `{"oída": "correcta"}` |
| `music`, `music_volume` | Archivo y nivel. `.07` suave, `.14` normal, `.28` fuerte |
| `music_duck` | Baja la música cuando hablas. `true` o `false` |
| `scenes` | La lista de escenas |

## Escena

| Campo | Qué es |
|---|---|
| `say` | Las palabras exactas que dices |
| `title` | Dos líneas. La primera en mayúsculas condensadas, la segunda en cursiva con serifa sobre una cinta amarilla |
| `face` | `true` te pone debajo de la ventana. Pide un video y el modelo de recorte |
| `background` | `paper` con persona, `ink` o `press` sin persona. Los nombres viejos `light`, `petrol` y `bay` siguen sirviendo |
| `keywords` | Palabras que salen sobre una cinta amarilla en los subtítulos |
| `events` | Nombres de momentos, para usar en `sounds` y `visual` |
| `sounds` | `[tiempo, "carpeta/nombre", volumen]`, volumen de `.15` a `.25` |
| `visual` | Lo que se abre en la ventana |

### Tiempos

Los tiempos van en segundos desde que empieza la escena.

- `0.55` es un tiempo fijo.
- `"@precio|.4"` es el momento en que dices "precio". Si no se oyó, es el 40% de la escena.
- En `sounds` y `visual` puedes usar un evento por su nombre, también un poco movido: `"p"`, `"p+.2"`, `"p-.2"`.

Ningún sonido suena antes de 0.3 s, para que la primera palabra salga limpia.

## Qué se ve

Las coordenadas son píxeles de tu propia imagen. La ruta de la imagen se escribe desde la carpeta del guion.

### `screen`: una ventana de navegador con tu imagen

```json
{
  "type": "screen",
  "url": "tutienda.com",
  "image": "screens/shop.jpg",
  "camera": [[0, 700, 587, 1], [0.9, 640, 560, 1.4, 0.6]],
  "marks": [{"kind": "box", "at": "p", "x": 76, "y": 512, "w": 730, "h": 62, "click": true}]
}
```

- `camera` es una lista de `[tiempo, centro x, centro y, zoom, segundos del movimiento]`. Zoom 1 muestra todo el ancho de la imagen.
- `marks`: `highlight` (resaltador), `box` (recuadro), `strike` (tachado), `cross` (cruz), `check` (visto), `wrong` (mal) o `type` (escribir). Con `"click": true` el mouse va y hace clic.
- `type` escribe encima de la imagen. También lleva `from`, `to`, `size`, `background`, `color` y `font`.
- `clicks`: `[{"at", "x", "y"}]`, clics sin marca.
- `numbers`: `{"count", "at", "suffix"}`, números grandes que aparecen.

Usa imágenes de 1400 px de ancho o más y unos 1180 px de alto para que llenen la ventana.

### Las demás

| `type` | Muestra | Campos |
|---|---|---|
| `address` | Texto que se escribe en la barra, con la página debajo | `text`, `image`, `note`, `at` |
| `record` | Una ficha donde cambia un dato | `header`, `rows`, `label`, `old`, `new`, `at`, `question: {text, answer, at, answer_at}` |
| `invoice` | Filas y un total | `header`, `columns`, `rows`, `total: {label, price, at}` |
| `compare_bars` | Un bloque contra una pila que crece | `left: {label, block, note, at}`, `right: {label, blocks, note, at}` |
| `two_windows` | Dos ventanas, una sobre otra | `top: {url, image, tag, at}`, `bottom` igual |
| `checklist` | Líneas que se van marcando | `items`, `note`, `at` |
| `saved_post` | Un post que se guarda | `title`, `numbers`, `tag`, `at` |

El ejemplo las usa todas.

## Cambiar el estilo

Los colores, letras y posiciones están en [templates/reel.html](../templates/reel.html). Los fondos y el cursor salen de `scripts/backgrounds.py` y la música del ejemplo de `scripts/music.py`. Para convertir tus páginas HTML en imágenes usa `scripts/screens.py`.
