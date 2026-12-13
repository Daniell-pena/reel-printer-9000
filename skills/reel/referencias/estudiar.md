# Estudiar un video que funcionó, toma por toma

Se copia el **formato**, nunca los clips, la voz, el logo ni los textos de otra persona.

1. Baja el video para mirarlo: `python tools/viral.py bajar <url>`
2. Encuentra los cortes: `python tools/arreglo.py video.mp4` los lista con su segundo.
3. Saca un cuadro de cada toma y míralo. No lo describas de memoria.
4. Llena la tabla, una fila por toma:

| segundo | palabra que suena | qué se ve | cómo entra | texto en pantalla | sonido |
|---|---|---|---|---|---|
| 0.0 | "deja de" | cara, tarjeta arriba | ya está puesta | el problema en 5 palabras | ninguno |
| 2.1 | "esta página" | ventana con la web | crece desde el centro, 0.27 s | nombre de la web | clic |

5. Saca los números: tomas por minuto, cuánto tiempo sale la cara, cuánto dura la toma
   más larga, cuántos sonidos.
6. Pásalo a tu `apoyo.json`. Cada fila que no es cara es una entrada.

## Números de partida

Contados en 18 guiones de reels terminados con este método:

- **8 a 14 escenas**, casi siempre 9 o 10. En la mitad sale la persona.
- **Un cambio cada 1.8 a 3 s.**
- **14 a 44 efectos**, cortos y bajos. Los más usados: pop, whoosh corto, tecleo, clic,
  notificación y error.
- Ocho de cada diez escenas con gráfico son una **pantalla o foto real** en una
  ventana. Los chats, listas y facturas dibujados son la excepción.
- **El segundo 0 se entiende sin sonido.** Es la portada.
- **Un solo llamado a la acción**, al final.
