# Color entre tomas

## Primero: tone map por clip

Antes de tocar nada, comprueba que el tone map va **por clip y no global**. Ver el
paso 2 del skill.

**Dato medido:** la cadena de tone map sube la piel **+19.5 L** en una toma HLG y
**cero** en una SDR. Si en la tanda hay de las dos, eso solo ya explica dos tercios
de la diferencia de brillo. Arréglalo ahí antes de intentar emparejar nada.

---

## Nunca uses gamma

`eq=gamma` levanta los medios **y los negros a la vez**. Medido: el percentil 5 pasó
de 41 a 69 y el contraste de 61 a 55. **Se ve con fade**, y es lo primero que nota
quien mira el video.

## Curves solo tampoco

`curves` con un punto de control en `0.12/0.12` ancla los negros y sube la luma, pero
**no toca el croma**: bajó de 26.8 a 25.4. **Se ve gris.**

## Lo que sí funciona

`curves` **más** `eq=saturation`. Uno sube la luz sin levantar el negro, el otro
devuelve el color que la curva aplanó.

```
curves=all='0/0 0.12/0.12 0.35/0.414 0.5/0.590 0.75/0.814 1/1',eq=saturation=1.30
```

Los valores exactos salen de medir contra una toma real de referencia, nunca de un
promedio.

---

## La trampa de medición que invierte el resultado

Si construyes la máscara de piel por color (`hsv[...,1] > 40`), **la máscara se mueve
cuando cambias el brillo**: al aclarar, baja la saturación, la máscara excluye los
píxeles de piel más claros, y la luminancia media te sale **más oscura en la imagen
más clara**.

Pasó dos veces seguidas antes de detectarlo.

**Dos formas de evitarlo:**
1. Congela la máscara sobre el cuadro **sin tocar** y aplícala a los dos.
2. Usa un **rectángulo fijo** dentro de la cara.

---

## Las cinco métricas

Empareja contra **una toma real**, no contra un promedio, y compara las cinco:

| métrica | cómo |
|---|---|
| cara | luminancia L media en el rectángulo fijo |
| croma | `sqrt((a*-128)² + (b*-128)²)` medio en el mismo rectángulo |
| negro | percentil 5 del cuadro |
| contraste | percentil 95 menos percentil 5 |
| blanco | percentil 99 |

**El croma es la que casi nadie mide, y es la que separa "quedó bien" de "quedó
gris".**

Un emparejado aceptado en la vida real:
cara 157.6 vs 157.2 · croma 33.2 vs 33.5 · negro 39 vs 42 · contraste 64.1 vs 64.8 ·
blanco 235 vs 239.

---

## Lo que no funciona

**Ganancia de exposición en luz lineal más tone map `hable` sobre un clip SDR.**
`hable` asume pico HDR y aplasta el resultado: la cara pasó de 140 a 94.
