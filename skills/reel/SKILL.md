---
name: reel
description: Monta un reel vertical a partir de tomas crudas de teléfono. Corte por transcripción, tone map por clip, subtítulos quemados, ventanas con imágenes, efectos de sonido y audio nivelado. Usar siempre que pidan editar un video, un reel, un short, o mencionen sus tomas, clips o metraje.
---

# Montar un reel

**El motor hace el video. Tú eliges el contenido.** `tools/reel.py` corta, corrige el
color, pone subtítulos, imágenes, sonidos y música, y mide el resultado. No escribas tu
propio montaje con ffmpeg si el motor ya hace lo que piden.

En todo este skill, `KIT` es la carpeta del plugin: `${CLAUDE_PLUGIN_ROOT}`, o la
carpeta del repo si lo clonaron.

## El camino normal

Todo sale en `listo/`, **dentro de la carpeta de los clips**: `clips/listo/reel.mp4`.

```bash
python "$KIT/tools/reel.py" clips/ --solo-texto
python "$KIT/tools/reel.py" clips/ --gancho "La primera frase en pantalla" --cta "Guárdalo"
```

1. **`--solo-texto` primero.** Lee `listo/texto.txt`: cada frase con su número, lo que
   dura y lo que se quitó. Si una frase es basura (un número suelto, media palabra),
   quítala: el motor no siempre la detecta. Corrige con `--dejar 4` o `--quitar 7,8`. Si la persona leyó un guion,
   pásalo con `--guion guion.txt` y se queda con la última toma de cada línea. Si oyó
   mal un nombre, arréglalo con `--corrige "red line=Redline; jeison=JSON"`.
2. **El gancho:** máximo 9 palabras, la cifra o el resultado más concreto que **dijo**
   la persona. No lo inventes.
3. **Escribe `apoyo.json`** en la carpeta de los clips. Busca una imagen para cada cosa
   concreta que se nombra. Detalle abajo.
4. **Renderiza** en segundo plano: tarda unas 3 a 8 veces lo que dura el video.
5. **Abre `listo/hoja.jpg` y mírala.** Si algo tapa la cara, se corta o se repite,
   corrige y vuelve a correr. La transcripción queda guardada.
6. Reporta los números que imprimió, no los que esperabas.

## apoyo.json

```json
[
  {"cuando": "entré a la página", "archivo": "web.png", "segundos": 3,
   "modo": "ventana", "titulo": "La página"},
  {"cuando": "mira el resultado", "archivo": "demo.mp4", "modo": "escena"},
  {"cuando": "le doy clic", "sonido": "click"}
]
```

`cuando` son palabras que se dicen en el video, tal como salen en `texto.txt`. La imagen
entra en la primera de esas palabras: si la frase es corta, usa las primeras, o la imagen
se verá sobre la frase siguiente. En los últimos 3 segundos va el botón de `--cta`, así
que ahí una ventana sale sin `titulo`.

| modo | qué se ve | úsalo para |
|---|---|---|
| `ventana` | marco redondeado arriba, la persona quieta abajo | casi todo |
| `escena` | la ventana sola en pantalla completa | la prueba, el resultado |
| `lleno` | la imagen ocupa todo | una foto o un video vertical |
| `mitad` | la mitad de arriba, sin marco | una foto horizontal |

- Alterna los modos. Dos ventanas seguidas con la misma entrada aburren; el motor ya
  rota la entrada y el fondo.
- **Pantallas reales antes que maquetas.** `tools/pantalla.py` captura una página y
  resalta la frase que importa.
- **Sonido con sentido:** `python "$KIT/tools/sonidos.py"` lista las categorías. Dinero
  para un precio, notificación para un mensaje. Si no pones `sonido`, el motor elige uno
  que va con la entrada.
- Algo cambia en pantalla cada 2 o 3 segundos. El motor no lo obliga: mira en
  `texto.txt` qué frases largas quedan sin imagen y cúbrelas.

## Regla número uno

**El metraje de la persona nunca pasa por IA de video.** Le regenera la cara y rompe el
sync de labios. Y nunca apliques grade, filtro ni suavizado de piel sin que lo pidan.

**La persona se queda quieta y sin tapar.** Se mueve lo que está arriba, no ella.

## Lo que el motor ya resuelve

No lo repitas a mano. Está aquí para que sepas por qué el código es así.

- **Corte:** whisper no da el tiempo exacto, así que cada corte se mueve hasta donde la
  voz tiene energía. Se queda con la última toma de una frase repetida.
- **Color:** le pregunta a cada clip si es HDR y solo a esos les baja el rango. Aplicarlo
  a un clip que ya es SDR lo apaga.
- **Subtítulos:** detecta la cara y los pone donde no la tapen. Cada línea termina exacto
  donde empieza la siguiente.
- **Sonido:** no repite efecto, ninguno en el segundo 0, la música baja sola cuando
  hablas y el total queda a -14 LUFS.

## Lo que se hace a mano, si lo piden

El motor no hace match cuts, recorte de fondo, igualar el color entre tomas ni
animaciones a medida.

| necesitas | lee |
|---|---|
| algo se ve o suena mal | [`errores.md`](referencias/errores.md) |
| copiar el formato de un video que funcionó | [`estudiar.md`](referencias/estudiar.md) |
| video de un producto | [`producto.md`](referencias/producto.md) |
| medidas, plantillas y zona segura | [`formato.md`](referencias/formato.md) |
| gráficos de vidrio animados | [`graficos.md`](referencias/graficos.md) |
| una toma más apagada que otra | [`color.md`](referencias/color.md) |
| una voz que suena encerrada | [`audio.md`](referencias/audio.md) |
| efectos y música | [`sonido.md`](referencias/sonido.md) |
| cómo se queman los subtítulos | [`subtitulos.md`](referencias/subtitulos.md) |

**Match cut** (la misma frase desde dos posiciones): zooms distintos, por ejemplo 1.00x y
1.22x, video con `xfade` de 0.10 s y **audio con corte seco**. `acrossfade` pisa la
primera palabra de la segunda toma.

## Antes de entregar

1. `verificar_reel.py` ya corrió dentro del motor. Si marcó algo, arréglalo.
2. `python "$KIT/tools/arreglo.py" clips/listo/reel.mp4` busca flashes. Es más
   sensible que el paso 1: en pantallas oscuras o juegos da falsas alarmas. Mira cada
   segundo que marque con `--ver 12.4` antes de usar `--arreglar`.
3. Mira `hoja.jpg`. Los números no ven una tarjeta encima de otra.
4. Di duración, sonoridad, qué frases se quitaron y qué no pudiste comprobar.

Si algo costó un error nuevo, escríbelo en `referencias/errores.md`.
