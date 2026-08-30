# Subtítulos quemados (ASS / libass)

## El bug que nadie ve

**Cada línea tiene que terminar exactamente donde empieza la siguiente.**

Si estiras el final de una línea aunque sea 0.06 s más allá de su última palabra, y
la siguiente ya empezó, **libass apila en vez de sustituir**. Y dibuja la línea nueva
**encima** de la vieja, así que la frase se lee al revés durante dos cuadros.

Es silencioso. No da error. Pasó 26 veces en un reel de 17.6 segundos sin que nadie
lo notara hasta que se midió.

```python
for i, g in enumerate(lineas):
    txt = " ".join(w[2] for w in g).upper()
    fin = lineas[i+1][0][0] if i+1 < len(lineas) else g[-1][1] + 0.30
    escribir(inicio=g[0][0], fin=max(fin, g[-1][1]), texto=txt)
```

Verifica al final: **0 solapes y 0 huecos**. Si no es exactamente cero, está mal.

---

## La fuente se sustituye sin avisar

**Pasa siempre `fontsdir` a ffmpeg.** Si libass no encuentra el archivo de la fuente,
usa la del sistema, no da error, y el video sale con otra tipografía.

Copia el `.ttf` al directorio de trabajo y apunta `fontsdir` ahí. No confíes en que
esté instalada.

---

## Dos estilos que alternan

Los reels que funcionan usan **exactamente dos** y alternan de frase en frase. Nunca
dos frases seguidas del mismo.

| | Estilo 1 | Estilo 2 |
|---|---|---|
| tipo | sans **negra** | **serif itálica** de alto contraste |
| para | datos, nombres, cifras | conectores, transiciones, respiros |
| color | blanco | blanco, o el acento si es el nombre del producto |

Tamaño medido en los reels que pegan: **~72 px de altura de mayúscula** en 1920. Es
más pequeño de lo que la gente cree, y deja respirar al gráfico.

---

## Posición

Se coloca **en el hueco vacío de cada plano**, no en una posición fija:

- sobre plano de cara: centro en **y ~1478** (77% del alto)
- sobre gráfico: sube a **y ~1170** (61%)
- descentrado a un lado cuando el gráfico ocupa el otro

---

## Estilo base

```
Style: Main,<TU_SANS>,112,&H00FFFFFF,&H000000FF,&HD0000000,&HB0000000,
       0,0,0,0,100,100,1,0,1,4,6,8,80,80,300,1
```

`WrapStyle: 0`. De **3 a 5 palabras** por pantalla, máximo **14 caracteres** por
renglón, **2 renglones**.

Para el borde, gris `#303030` con algo de transparencia queda mejor que negro puro:
```
{\blur1\bord4\3c&H303030&\3a&H5A&\shad6\4c&H303030&\4a&H48&}
```

---

## Corregir a Whisper

Whisper oye mal palabras concretas y hay que arreglarlas a mano.

**Hazlo por índice de palabra, nunca con buscar y reemplazar.** Si la palabra mal
transcrita aparece seis veces en el guion, el reemplazo global te rompe las otras
cinco.

```python
ARREGLOS = {6: "You just", 23: "PM,", 24: "", 36: "no"}
```

Y recuerda que los tiempos de Whisper vienen **~0.4 s adelantados**: mide el arranque
real de voz por RMS antes de usarlos.
