---
name: reel
description: Monta un reel vertical a partir de tomas crudas de teléfono. Corte por transcripción, tone map por clip, subtítulos quemados, gráficos, efectos de sonido y audio nivelado, en una sola pasada de ffmpeg. Usar siempre que pidan editar un video, un reel, un short, o mencionen sus tomas, clips o metraje.
---

# Montar un reel

Cada regla de aquí se pagó con un error. No las re-deduzcas, aplícalas.

**Antes de tocar nada, lee `mi-marca.json` en la raíz del proyecto.** Colores,
tipografías, formato y binarios salen de ahí. Si no existe, di que hay que correr
`/setup` y para.

## Regla número uno

**El metraje de la persona nunca pasa por IA de video.** Los modelos
image-to-video le regeneran la cara y rompen el sync de labios. La IA solo sirve
para generar **gráficos aislados sobre fondo negro** que después se componen encima.

**Nunca apliques grade, filtro, suavizado de piel ni oscurecimiento global.** Si te
piden algo concreto, haz solo eso.

---

## 1. Transcribir y cortar

Whisper devuelve los tiempos **~0.4 s adelantados**. No confíes en ellos.

Mide el arranque real de voz: RMS en bloques de 10 ms, busca el primer bloque sobre
**-30 dBFS**, y aplica ese offset a todas las palabras de esa toma.

Corta cada bloque desde su primera palabra **menos 0.05 s** hasta la última **más
0.13 s**. Colas más largas dejan huecos muertos que se notan.

Al final, verifica que no haya silencios de más de **0.35 s** entre bloques.

**Corrige a mano lo que Whisper oiga mal.** Hazlo **por índice de palabra**, nunca
con buscar y reemplazar: si la palabra mal transcrita aparece seis veces en el
guion, el reemplazo te rompe las otras cinco.

---

## 2. Color: tone map POR CLIP, nunca global

Los iPhone modernos graban **HLG de 10 bits** (`color_transfer = arib-std-b67`).
Sin tone map salen pálidos. Pero si en la misma tanda hay una toma que ya venía en
**bt709 SDR** y le aplicas la misma cadena, **le quitas el rango dos veces** y sale
apagada.

Pregúntale a cada archivo qué es, y decide por clip:

```python
def tonemap(path):
    trc = ffprobe(path, "stream=color_transfer")
    hdr = trc in ("arib-std-b67", "smpte2084")
    return CADENA_HDR if hdr else "format=yuv420p"
```

La cadena HDR:
```
zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,
tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p
```
más `-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv`.

**Dato medido:** el tone map sube la luminancia de la piel **+19.5 L** en una toma
HLG y **cero** en una SDR. Eso solo ya explica dos tercios de cualquier diferencia
de brillo entre tomas de la misma tanda.

Si después de eso todavía hay una toma más apagada, ve a
[`referencias/color.md`](referencias/color.md). **Nunca uses `eq=gamma`**: levanta
los negros y se ve con fade.

---

## 3. Encuadre y match cut

Detecta la cara y pon los **ojos al 40% de la altura**. Zoom máximo **1.15x** o le
cortas las manos. Si en la toma levanta la mano, **va sin zoom**.

Para un match cut (la misma frase desde dos posiciones, cortada a mitad de palabra):
- los zooms de las dos tomas tienen que ser **distintos** (ej. 1.00x y 1.22x). Con el
  mismo tamaño no es un corte, es un salto.
- video con `xfade` de **0.10 s**
- **audio con corte seco.** Nunca `acrossfade`: hace fade-in sobre la primera palabra
  de la segunda toma y se oye pisada.

---

## 4. Gráficos

Las cuatro plantillas, las medidas exactas y la zona segura están en
[`referencias/formato.md`](referencias/formato.md). Lo que no se negocia:

**Nunca tapes la cara.** Solo hay dos opciones válidas:
1. gráfico a **pantalla completa opaca**, donde no se le ve nada, o
2. gráfico **fuera de su cara**

**No des por hecho que hay banda arriba.** En planos de pie el pelo llega a `y=62`,
muy por encima del límite de la zona segura. Mide la posición de la cabeza **en cada
corte** antes de colocar nada.

**Zona segura de Reels: `y` entre 300 y 1560.** Instagram tapa el resto con su UI.
Verifícalo sobre el canal alfa del render, no a ojo: la animación de entrada y el
glow suman píxeles que el ancla del elemento no te dice.

**Las enumeraciones van con iconos, cero palabras.** Si el gráfico dice lo mismo que
el subtítulo, sobra. El texto es solo para lo que la voz **no** dice.

**El gráfico sale DESPUÉS del corte, no antes.** Y nunca con un fundido de dos
cuadros: se ve trabado. Si el panel tiene que irse, que se vaya con el corte.

Si el gráfico va sincronizado a un gesto, mide el **borde superior de la mano**, no
el centro del blob: el centro incluye el antebrazo y casi no se mueve.

---

## 5. Subtítulos

Reglas completas en [`referencias/subtitulos.md`](referencias/subtitulos.md). Las
dos que rompen el video si fallan:

**Cada línea termina exactamente donde empieza la siguiente.** Si la estiras aunque
sea 0.06 s, libass **apila** en vez de sustituir, y dibuja la línea nueva ENCIMA de
la vieja. La frase se lee al revés durante dos cuadros. Es un bug silencioso: pasa
26 veces en 17 segundos sin que nadie lo note hasta que lo mides.

**Pasa siempre `fontsdir`.** Si libass no encuentra la fuente, sustituye por la del
sistema sin dar error y el video sale con otra tipografía.

De 3 a 5 palabras por pantalla, máximo 14 caracteres por renglón, 2 renglones.

---

## 6. Ritmo y sonido

**Algo tiene que pasar cada 3 segundos o menos:** un efecto, un corte duro, un zoom
in o un zoom out. Es lo que sostiene la atención.

**Esto se verifica con un `assert`, no de palabra.** Calcula el hueco mayor entre
golpes y falla el build si pasa del límite de `mi-marca.json`.

**Cada efecto entra 0.07 s antes que su gráfico**, no después. Y el sonido tiene que
tener sentido físico con lo que el gráfico hace: si algo baja, el tono baja; si algo
se tacha, se oye el rayón.

Los efectos se sintetizan con numpy en `tools/sfx.py`. Cero descargas.

---

## 7. Audio de voz

Cadena base por toma: `highpass=f=85`, compresor 3.5:1 con umbral -20 dB, limitador
a 0.95, y `loudnorm I=-16` **antes** de concatenar.

**Cuando una toma suene "filtrada" o "menos clara", casi nunca son los agudos.** Es
barro en **250-500 Hz**. Ver [`referencias/audio.md`](referencias/audio.md) para
medirlo bien. La trampa: hay que normalizar cada banda contra **500-1000 Hz de la
misma toma**, no contra el promedio de bandas y no contra otra toma.

Master final a `loudnorm I=-14 TP=-1.0`, el estándar de Instagram.

**Pon `aresample=48000` después de loudnorm.** Sale a 192 kHz y el AAC te queda a
96 kHz si no lo fuerzas.

---

## 8. Render: una sola pasada

Concat, match cut, gráficos, subtítulos y mezcla de audio en **un solo comando
ffmpeg**. Tres encodes movieron la piel 6 puntos; uno solo la deja en 1.1.

`-preset veryslow -crf 14`, salida al formato de `mi-marca.json`.

**No uses `cv2.VideoWriter` para intermedios:** escribe MPEG-4 y degrada el cuadro
entero.

---

## 9. Antes de entregar

No digas que algo quedó bien sin haberlo medido. Corre `tools/verificar_reel.py` y
reporta:

1. Duración, LUFS, true peak y sample rate reales
2. Número de cortes y **el hueco mayor entre golpes**
3. Cuadros con un gráfico fijo sobre la cara: tiene que ser **0**
4. Zona segura: `y` mínimo y máximo ocupados
5. Subtítulos: líneas totales, solapes (debe ser 0), huecos (debe ser 0)
6. Silencios de más de 0.35 s entre bloques

Saca frames de cada corte y míralos antes de dar el video por bueno.

---

## Al terminar

Si algo costó un error nuevo, escríbelo en `referencias/` para que no vuelva a pasar.
El valor de este repo es esa lista, no el código.
