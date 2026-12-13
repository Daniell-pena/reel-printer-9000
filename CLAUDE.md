# REEL PRINTER 9000: reglas que no se negocian

Claude Code carga este archivo solo cuando abres **la carpeta de este repo**. Si
instalaste el kit como plugin, las mismas reglas llegan con el skill `reel`.

**Antes de tocar nada:** lee `mi-marca.json`. Si no existe, ofrece
`/setup`. Para un video de verdad nunca uses los colores ni las tipografías del autor del repo.

---

## Las 12 reglas

Cada una costó un error. No las re-deduzcas.

**Video**
1. **Tone map por clip, nunca global.** Pregúntale el `color_transfer` a cada
   archivo. Aplicar la cadena HDR a un clip que ya es SDR le quita el rango dos veces.
2. **Un solo encode.** Tres pasadas mueven la piel 6 puntos.
3. **El corte de audio es seco.** `acrossfade` pisa la primera palabra.
4. **Whisper no da el tiempo exacto.** El corte se mueve hasta donde la voz tiene
   energía.

**Subtítulos**
5. **Cada línea termina exacto donde empieza la siguiente.** Si te pasas 0.06 s,
   libass apila en vez de sustituir y la frase se lee al revés.
6. **Siempre `fontsdir`.** Si no, libass sustituye la fuente sin avisar.
7. **3 a 5 palabras por pantalla**, 14 caracteres por renglón, 2 renglones.

**Gráficos**
8. **Nunca sobre la cara.** Pantalla completa opaca, o fuera de ella. La persona se
   queda quieta: se mueve lo de arriba, no ella.
9. **Zona segura: y entre 300 y 1560.** Verifícalo sobre el canal alfa.
10. **Enumeraciones = iconos, cero palabras.** Si repite el subtítulo, sobra.

**Ritmo y sonido**
11. **Algo cambia cada 3 segundos o menos.** Nada suena antes de 0.3 s, ningún efecto
    se repite en el mismo video.

**Honestidad**
12. **Nunca digas que quedó bien sin medirlo.** Corre `tools/verificar_reel.py` y
    reporta los números que salieron, no los que esperabas.

---

## Lo que este kit NO hace

- No pasa el metraje por IA de video. Regenera la cara y rompe el sync de labios.
- No aplica grade, filtro ni suavizado de piel. Solo lo que pidan.
- No inventa cifras.

---

## Dónde está cada cosa

| necesitas | lee |
|---|---|
| **algo se ve o suena mal** | `skills/reel/referencias/errores.md` |
| copiar el formato de un video que funcionó | `skills/reel/referencias/estudiar.md` |
| video de un producto | `skills/reel/referencias/producto.md` |
| medidas, plantillas, encuadre | `skills/reel/referencias/formato.md` |
| subtítulos y el bug de apilado | `skills/reel/referencias/subtitulos.md` |
| audio de voz y el barro en 250 Hz | `skills/reel/referencias/audio.md` |
| emparejar color entre tomas | `skills/reel/referencias/color.md` |
| **gráficos, vidrio y estilos** | `skills/reel/referencias/graficos.md` |
| **efectos de sonido y música** | `skills/reel/referencias/sonido.md` |
| **imágenes, iconos, logos** | `skills/imagenes/SKILL.md` |
| el caption y el CTA | `skills/caption/SKILL.md` |
| no repetir temas | `skills/publicar/SKILL.md` |

## Herramientas

| | |
|---|---|
| `tools/verificar.py` | ¿está listo el entorno? |
| `tools/verificar_reel.py` | **la puerta de calidad**, mide el resultado |
| `tools/reel.py` | **el motor**: de los clips al reel terminado |
| `tools/ventana.py` | las ventanas con movimiento, lo usa el motor |
| `tools/arreglo.py` | quita flashes y suaviza cortes en un mp4 ya terminado |
| `tools/pantalla.py` | captura una página web y resalta una frase |
| `tools/sonidos.py` | 429 efectos por categoría, sin repetir |
| `tools/sfx.py` | efectos y música hechos con código |
| `tools/imagen.py` | fondos y texturas, con opción gratis |
| `tools/iconos.py` | iconos SVG de verdad, teñidos a tu color |
| `tools/viral.py` | métricas reales de videos que pegaron |

---

## Cómo hablarle a quien lo usa

En el idioma en que te escribe, español o inglés. Palabras simples. Frases cortas. **Nunca guiones largos.** Sin buzzwords, sin emoji.
Si algo falla, di qué falló y qué se hace, sin pedir perdón.
