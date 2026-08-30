# REEL PRINTER 9000

### Edita Reels y TikToks como un profesional sin saber nada de edición.

Le tiras las tomas crudas del teléfono a una carpeta. Te devuelve el video montado,
con subtítulos, gráficos, efectos de sonido y audio nivelado.

No es un tutorial. Es el pipeline que corre.

```
/setup     seis preguntas, una sola vez
/reel      tus clips crudos entran, el reel sale
```

---

## Por qué existe

Cada regla que hay aquí adentro costó un error caro. Reales, míos:

- Los subtítulos se me apilaban y la frase se leía **al revés**. 26 veces en 17
  segundos. No daba error. Nadie lo vio.
- Una toma se veía apagada y le eché la culpa a mis luces. Era el archivo.
- Mi voz sonaba tapada y le iba a subir agudos. Habría quedado peor.
- ffmpeg me daba "permiso denegado" sin decir por qué. Perdí una hora.

**Todo eso ya está resuelto aquí adentro.** Tú no lo tienes que aprender.

---

## Instalar

```bash
git clone https://github.com/daniell-pena/reel-printer-9000
cd reel-printer-9000
```

Abre Claude Code ahí y escribe:

```
/setup
```

Seis preguntas: tus colores, tus tipografías, dónde está tu ffmpeg. Se guarda en
`mi-marca.json` y **todo sale con tu marca, no con la mía.**

---

## Comandos

| | |
|---|---|
| `/setup` | las seis preguntas. Una sola vez |
| `/reel <carpeta>` | tus clips crudos salen montados |
| `/caption <video>` | el caption con el CTA de comentario |
| `/viral <urls>` | las métricas reales de los videos que pegaron |

---

## Lo que hace solo, sin que se lo pidas

**Corta por lo que dices.** Transcribe, encuentra el arranque real de tu voz y corta
palabra por palabra. Sin huecos muertos.

**Arregla el color de cada clip por separado.** Si mezclaste tomas HDR con SDR, el
truco de siempre te apaga una. Aquí cada clip se pregunta qué es.

**Pone subtítulos que no se apilan.** Cada línea termina exacto donde empieza la
siguiente, que es la única forma de que libass no dibuje una encima de la otra.

**Mete algo cada 3 segundos.** Un efecto, un corte duro, un zoom. Y lo verifica con
un `assert`: si el hueco más grande pasa de 3 segundos, **el build falla**. No es una
promesa, es una condición.

**Nunca te tapa la cara con un gráfico.** Mide dónde está tu cabeza en cada corte.

**Nivela el audio a -14 LUFS**, que es el estándar de Instagram.

---

## Lo que NO hace, a propósito

- **No pasa tu metraje por IA de video.** Te regenera la cara y te rompe el sync de
  labios. Tu cara se queda como es.
- **No te aplica filtro, grade ni suavizado de piel.** Solo lo que pidas.
- **No inventa números.** Si te dice que quedó a -14.1 LUFS, es porque lo midió.

Hay una puerta de calidad, `tools/verificar_reel.py`, que mide el resultado y falla
si algo está mal. **Mide, no opina.**

---

## Requisitos

- [Claude Code](https://claude.com/claude-code)
- Python 3.10+ con `numpy`, `Pillow` y `yt-dlp`
- ffmpeg y ffprobe (el `/setup` te ayuda a encontrarlos)

Todo lo demás es opcional. Para generar fondos e iconos hay opciones gratis y de
pago, y el `/setup` te recomienda cuál según tu caso. Ver
[`skills/imagenes/SKILL.md`](skills/imagenes/SKILL.md).

---

## Las reglas están escritas, no memorizadas

[`CLAUDE.md`](CLAUDE.md) se carga solo en cada sesión de Claude Code. Por eso el
kit **no se olvida** de tus colores, tus tipografías ni de ninguna de las 12 reglas,
por larga que sea la conversación.

---

## Licencia

MIT. Úsalo, véndelo, cámbiale lo que quieras.

---
---

# REEL PRINTER 9000 (English)

### Edit Reels and TikToks like a pro without knowing anything about editing.

Drop your raw phone clips in a folder. Get back a cut video with subtitles,
graphics, sound effects and levelled audio.

```bash
git clone https://github.com/daniell-pena/reel-printer-9000
cd reel-printer-9000
```

Open Claude Code and run `/setup`. Six questions, then everything comes out in your
colors and your fonts.

Commands: `/setup`, `/reel`, `/caption`, `/viral`.

**What it does on its own:** cuts on your actual speech, tone maps each clip
separately, writes subtitles that cannot stack, puts something on screen every 3
seconds (enforced by an `assert`, not a promise), never covers your face, and
levels audio to -14 LUFS.

**What it refuses to do:** run your footage through video AI, grade or smooth your
skin, or claim anything it did not measure.

Every rule in here came from a real mistake. They live in `CLAUDE.md`, which Claude
Code loads automatically, so it never forgets them mid-conversation.

MIT licensed.
