# Lo que se ve mal, por qué, y cómo se arregla

Sale de videos publicados de verdad, corregidos cuadro por cuadro. Busca la queja en
la primera columna y no pierdas una hora adivinando.

| Lo que se nota | La causa | El arreglo |
|---|---|---|
| "Se ve flashy cuando aparezco" | el fondo pasa de claro a oscuro en **1 solo cuadro** | una disolvencia de 4 a 6 cuadros: `arreglo.py reel.mp4 --suavizar 12.4` |
| Un parpadeo negro o blanco | un cuadro vacío justo en el corte | `arreglo.py reel.mp4 --arreglar` lo tapa con el cuadro anterior |
| La transición se siente trabada | un fundido de 8 a 10 cuadros con la cara **congelada** mientras la voz sigue | fundidos cortos. La cara nunca se congela más de un par de cuadros |
| La cabeza brinca cuando entra algo | zoom o movimiento sobre la persona | la persona se queda quieta. Se mueve lo de arriba, no ella |
| Letras dobles, como fantasma | dos subtítulos vivos a la vez, o un fundido largo encima de ellos | cada línea termina exacto donde empieza la siguiente |
| "Suena a micrófono dañado" al empezar | un golpe grave debajo de la primera palabra | ningún efecto antes de 0.3 s |
| Un efecto molesta | glitch, riser o impacto grave encima de la voz | no se usan. Un clic o un pop corto hace el trabajo |
| Se repite una sílaba | dos cortes de la misma toma se pisan | el corte anterior termina donde empieza el siguiente |
| Un hueco mudo con subtítulo | se cortó con `-c copy`, que solo corta en keyframes | siempre recodificar al cortar |
| Falta el comienzo de una palabra | se confió en el tiempo de whisper | el corte se mueve hasta donde la voz tiene energía |
| El mismo efecto suena cinco veces | se usó un solo pop para todo | `sonidos.py` no repite archivo dentro de un video |

## Arreglar sin volver a montar

Para una corrección chica, trabaja sobre el mp4 terminado. Tarda un minuto y no puedes
romper nada más:

```bash
python tools/arreglo.py reel.mp4                  # busca y reporta
python tools/arreglo.py reel.mp4 --ver 12.4       # mira los cuadros de ese segundo
python tools/arreglo.py reel.mp4 --arreglar       # quita flashes
python tools/arreglo.py reel.mp4 --suavizar 12.4  # disuelve ese corte
```

Sale como `reel-v2.mp4`. El original no se toca y el audio se copia tal cual. No
suavices un corte entre dos tomas de la misma cara: ahí el corte seco se ve mejor.
