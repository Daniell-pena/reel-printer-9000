# claude-content-kit

**Edita tus reels y escribe tus captions con Claude Code. Con tu marca, no con la mía.**

Este es el sistema con el que hago mi contenido. Lo saqué del disco duro y lo puse
aquí para que lo uses. No es un tutorial: es el pipeline que corre.

No genera tu cara con IA. No te pone filtros. Toma tus tomas crudas del teléfono y
saca un reel montado, con subtítulos, gráficos, efectos de sonido y audio nivelado,
en una sola pasada de ffmpeg.

---

## Instalar

```bash
git clone https://github.com/daperk/claude-content-kit
cd claude-content-kit
```

Abre Claude Code en esa carpeta y escribe:

```
/setup
```

Te hace seis preguntas (tus colores, tus tipografías, dónde está tu ffmpeg) y
guarda las respuestas en `mi-marca.json`. **Eso es todo el setup.** A partir de ahí
todo sale con tu identidad.

---

## Comandos

| comando | qué hace |
|---|---|
| `/setup` | las seis preguntas. Se corre una vez |
| `/reel <carpeta>` | toma tus clips crudos y saca el reel montado |
| `/caption <archivo>` | el caption del post, con el CTA de comentario |
| `/viral <urls>` | métricas reales de videos virales, para copiar el formato con datos |

Todavía no: `/carrusel` y `/blog`. Vienen en la próxima versión.

Cada comando pasa por **prompt-master** antes de ejecutar, así que no importa cómo
lo escribas. Le puedes hablar mal y entiende.

---

## Qué hace distinto

Estas son las reglas que me costaron errores caros. Están dentro del skill, así que
Claude las aplica solo.

**Video**
- Tone map por clip, **no global**. Si mezclas una toma HLG con una SDR y aplicas la
  misma cadena, le quitas el rango dos veces a la que ya era SDR.
- El corte de audio es **seco**. `acrossfade` hace fade-in sobre la primera palabra
  y se oye pisada.
- Whisper da los tiempos **0.4 s adelantados**. Se mide el arranque real de voz con
  RMS y se corrige.
- Un solo encode. Tres pasadas te mueven la piel 6 puntos.

**Subtítulos**
- Cada línea termina **exactamente** donde empieza la siguiente. Si la estiras aunque
  sea 0.06 s, libass **apila** en vez de sustituir y la frase se lee al revés dos
  cuadros. A mí me pasó 26 veces en 17 segundos sin darme cuenta.
- Siempre `fontsdir`, o libass sustituye por la fuente del sistema.

**Gráficos**
- **Nunca sobre la cara.** O pantalla completa opaca, o fuera de ella. La banda de
  arriba no siempre existe: en planos de pie el pelo llega a y=62.
- Enumeraciones = iconos, cero palabras. Si el gráfico repite el subtítulo, sobra.
- Zona segura de Reels: **y entre 300 y 1560**. Instagram tapa el resto.

**Sonido**
- Algo cada **3 segundos o menos**: un efecto, un corte duro, un zoom. Va con un
  `assert`, no de palabra.
- Cada efecto entra **0.07 s antes** que su gráfico, no después.

**Audio de voz**
- Cuando una toma suena "filtrada", casi nunca son los agudos: es barro en
  **250-500 Hz**. Se mide cada banda contra 500-1k **de la misma toma**, nunca
  contra el promedio ni contra otra toma.

---

## Lo que NO hace

- No pasa tu metraje por IA de video. Los modelos image-to-video te regeneran la
  cara y rompen el sync de labios.
- No te aplica grade, suavizado de piel ni oscurecimiento global. Solo lo que pidas.
- No inventa números. Si dice que el reel quedó a -14 LUFS, es porque lo midió.

---

## Requisitos

- Claude Code
- Python 3.10+ con `numpy`, `Pillow` y `yt-dlp`
- ffmpeg y ffprobe (el `/setup` te ayuda a encontrarlos)
- Opcional: [HyperFrames](https://www.npmjs.com/package/hyperframes) para los gráficos animados

---

## Licencia

MIT. Úsalo, véndelo, cámbiale lo que quieras.

---
---

# English

**Edit your reels and write your captions with Claude Code. In your brand, not mine.**

This is the system I use to make my own content. Clone it, open Claude Code, run
`/setup`, answer six questions. Everything after that comes out in your colors and
your fonts.

It does not run your footage through video AI. It does not grade or smooth your
skin. It takes raw phone clips and returns a cut reel with subtitles, graphics,
sound effects and levelled audio in a single ffmpeg pass.

Commands: `/setup`, `/reel`, `/caption`, `/viral`. Every command routes
through prompt-master first, so rough input is fine.

The hard-won rules baked into the skill are listed in the Spanish section above.
The short version: tone map per clip not globally, dry audio cuts, subtitle lines
must end exactly where the next begins or libass stacks them, never put a graphic
over a face, and something has to happen on screen every 3 seconds.

MIT licensed.
