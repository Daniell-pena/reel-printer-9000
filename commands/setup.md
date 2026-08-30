---
description: Configura el kit con tu marca. Se corre una sola vez.
---

# Setup

Vas a configurar este kit para la marca de quien lo está usando. **No asumas nada
del autor original del repo.** Todo sale de las respuestas de esta persona.

## Antes de preguntar

1. Si ya existe `mi-marca.json` en la raíz, léelo y di qué hay configurado. Pregunta
   si quiere cambiar algo en vez de empezar de cero.
2. Mira si el proyecto ya tiene identidad de la que puedas sacar valores: un
   `tailwind.config`, un `theme.css`, un `brand/` o un logo. Si encuentras colores o
   fuentes, **propónlos como valor por defecto** en vez de preguntar en frío.

## Las preguntas

Hazlas con `AskUserQuestion`, de dos en dos, con opciones concretas. Nunca pidas que
escriban un hex a mano si puedes ofrecer opciones.

1. **Tu color de acento.** El que usas cuando el contenido es sobre ti.
   Explica la regla: cuando el video habla de una app concreta (Claude, n8n,
   Supabase), el acento de **ese** video pasa a ser el color oficial de esa app. Este
   de aquí es el tuyo, para el resto.

2. **Fondo: oscuro o claro.** Ofrece los dos y explica que el sistema alterna entre
   ambos dentro del mismo video, uno para código y terminal, otro para diagramas.

3. **Tus dos tipografías.** Necesitas exactamente dos:
   - una **sans negra** para datos, nombres y cifras
   - una **serif itálica** para conectores y respiros

   Alternan de frase en frase. Si no tiene ninguna, ofrécele un par gratis de Google
   Fonts y descárgalas a `fonts/`. Si te da nombres, **verifica que el archivo exista**
   antes de guardarlo: si libass no encuentra la fuente, sustituye por la del sistema
   sin avisar y el video sale con otra tipografía.

4. **Formato.** Vertical 1080x1920 (Reels, TikTok, Shorts) o cuadrado o horizontal.

5. **Idioma de los subtítulos.**

6. **ffmpeg.** Corre `ffmpeg -version` y `ffprobe -version`.
   - Si los dos responden, guarda vacío para que use el PATH.
   - Si ffmpeg falla pero ffprobe corre, **es Application Control o el antivirus
     matando el binario**. Es un caso conocido y despista mucho. Dilo claramente y
     pide otra ruta.
   - Si no hay ninguno, dale el link de descarga para su sistema operativo.

## Después de preguntar

1. Escribe `mi-marca.json` en la raíz. Usa `ejemplos/mi-marca.ejemplo.json` como
   plantilla y respeta la forma de las llaves.
2. Añade `mi-marca.json` al `.gitignore` si el usuario va a hacer fork y no quiere
   publicar su config.
3. Corre `python tools/verificar.py`. Comprueba que ffmpeg responde, que las fuentes
   existen y que numpy y Pillow están instalados.
4. Enseña un resumen de tres líneas de lo que quedó configurado, y **un solo
   siguiente paso**: `/reel <carpeta con tus clips>`.

## Reglas

- No escribas el archivo hasta tener todas las respuestas.
- No inventes un valor que no te dieron. Si algo falta, pregúntalo.
- No dejes nunca una ruta de tu propia máquina en el archivo.
