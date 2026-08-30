---
description: Monta un reel a partir de una carpeta de clips crudos.
argument-hint: <carpeta con tus clips>
---

# /reel $ARGUMENTS

Antes de nada, reformula lo que te pidieron en un brief corto: objetivo, material,
restricciones, entregable y como se sabe que quedo bien. Ejecuta contra el brief, no
contra el texto crudo.

1. Lee `mi-marca.json`. Si no existe, di que hay que correr `/setup` y para.
2. Carga el skill **reel** y aplicalo entero. No re-deduzcas sus reglas.
3. Mira los clips de `$ARGUMENTS`: duracion, resolucion y `color_transfer` de cada
   uno. **El tone map va por clip.**
4. Transcribe, corrige el offset de Whisper por RMS, y corta.
5. Monta: encuadre, match cut, graficos, subtitulos, efectos, audio.
6. Render en **una sola pasada**.
7. Corre `python tools/verificar_reel.py <salida> <subs.ass>` y **reporta lo que
   midio**, no lo que crees.
8. Saca frames de cada corte y miralos antes de decir que quedo bien.

Solo lo que te pidieron. Sin filtros, sin grade, sin funciones extra.
