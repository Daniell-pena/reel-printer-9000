---
description: Monta un reel a partir de una carpeta de clips crudos.
argument-hint: <carpeta con tus clips>
---

# /reel $ARGUMENTS

Háblale a la persona en el idioma en que te escribe, español o inglés. Los
mensajes del motor salen en español: si te escribe en inglés, tradúceselos.

El kit está en `${CLAUDE_PLUGIN_ROOT}`. Si esa ruta sale vacía, es la carpeta del repo.

1. Si no hay `mi-marca.json` en esta carpeta, dilo y ofrece `/setup`. Puedes seguir con
   la marca de ejemplo si la persona solo quiere probar.
2. Carga el skill **reel**.
3. Corre `python "${CLAUDE_PLUGIN_ROOT}/tools/reel.py" "$ARGUMENTS" --solo-texto` y lee
   `$ARGUMENTS/listo/texto.txt`. Todo lo que hace el motor queda en esa carpeta `listo`.
4. Enseña qué frases se quitaron, propón el gancho y di qué imágenes o pantallas harían
   falta. Si ya hay imágenes en la carpeta, escribe `apoyo.json` con ellas.
5. Renderiza en segundo plano con `--gancho` y `--cta`.
6. Abre `$ARGUMENTS/listo/hoja.jpg` y mírala antes de decir que quedó bien.
7. Entrega la ruta del video y los números que midió el motor.

Solo lo que te pidieron. Sin filtros ni funciones extra. No publiques nada.
