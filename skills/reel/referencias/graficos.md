# Gráficos: vidrio y los demás estilos

Los gráficos son lo que separa un reel casero de uno que parece de agencia. Estas
son las formas que funcionan y cómo se hacen.

**Antes de nada, las tres reglas que no se rompen** (están en `CLAUDE.md`):
1. Nunca sobre la cara. Pantalla completa opaca, o fuera de ella.
2. Zona segura `y` entre 300 y 1560, verificado sobre el **canal alfa**.
3. Enumeraciones = iconos, cero palabras.

---

## Los seis estilos

Elige **uno por video** y mantenlo. Mezclar estilos es lo que hace que se vea hecho
a pedazos.

### 1. Vidrio (glassmorphism)

El más versátil. Funciona sobre metraje y sobre screen recordings.
Plantilla lista: [`plantillas/graficos/vidrio.html`](../../../plantillas/graficos/vidrio.html)

Necesita **tres capas**, y las tres importan:
```css
backdrop-filter: blur(28px) saturate(150%);          /* 1. desenfoca lo de atrás */
background: linear-gradient(160deg,
  rgba(255,255,255,.16), rgba(255,255,255,.06));     /* 2. le da cuerpo */
box-shadow:
  0 24px 60px rgba(0,0,0,.45),
  inset 0 1px 0 rgba(255,255,255,.45),               /* 3. el canto de arriba */
  inset 0 -1px 0 rgba(0,0,0,.25);                    /*    y el de abajo */
```
**Sin la capa 3 no parece vidrio, parece un rectángulo borroso.** El brillo del
canto superior es lo que el ojo lee como cristal.

El `saturate(150%)` es lo que hace que el color del video se vea a través. Sin él
queda gris y muerto.

### 2. Tarjeta sólida

Fondo opaco, radio grande, una barra de acento. Se lee mejor que el vidrio cuando
el video de atrás es muy movido. Menos bonita, más legible.

### 3. Cifra sola

Un número enorme, tipografía negra, y una línea de pie pequeña. **Es el que más
funciona** cuando tienes un dato medido. Nada compite con el número.

### 4. Rectángulo de realce sobre código

Para señalar una línea dentro de un screen recording: un rectángulo redondeado del
color de acento, sin relleno, encima de la línea. **Sin flechas y sin texto.**
El subtítulo ya dice qué es.

### 5. Fila de iconos

Para enumerar. De 3 a 7 iconos en fila, mismo trazo, mismo tamaño, del color de
acento. **Cero palabras.** Los sacas con `tools/iconos.py`.

Va debajo del mentón y encima de los subtítulos. En 1080x1920 eso es la franja
`y 1352..1516`, que son 164 px. Ahí caben iconos de 104 px con aire.

### 6. Pantalla completa de acento

Un plano entero del color de acento, con una palabra o un icono. Una vez por video,
en el medio. Es el golpe visual que rompe el ritmo.

---

## Animarlos sin que se rompan

**Todo tiene que ser un tween de propiedad. Nada de `tl.call()`.**

Los cuadros se capturan **en paralelo** por varios workers que saltan a cualquier
tiempo. Un callback puesto en el segundo 3 no se ejecuta nunca para el worker que
empieza en el segundo 8, así que ese cuadro sale con el estado equivocado **y no da
error**. Es el bug más caro de este pipeline.

Mal:
```javascript
tl.call(() => mostrar("#panel"), null, 1.02);   // no lo hagas
```

Bien:
```javascript
tl.from("#panel", { y:30, opacity:0, duration:.28, ease:"power3.out" }, 1.02);
tl.to  ("#panel", { y:-24, opacity:0, duration:.22, ease:"power2.in"  }, 4.10);
```

Si necesitas alternar entre varios estados, ponlos todos apilados en el DOM y
enciéndelos con `opacity`.

### Entradas y salidas que funcionan

| | |
|---|---|
| entrada | `y:30, opacity:0` con `power3.out`, 0.24 a 0.30 s |
| salida | `y:-24, opacity:0` con `power2.in`, 0.20 a 0.24 s |
| panel a pantalla completa | `yPercent:-100` con `power3.out`, 0.16 s |

**La salida del panel va DESPUÉS del corte, no antes.** Y nunca con un fundido de
dos cuadros: se ve trabado. Si el panel se tiene que ir, que se vaya con el corte.

### El offset de entrada te saca de la zona segura

Si anclas a `y=1180` y animas `y:30`, más 15 px de glow, terminas en 1225 en el
peor cuadro. Eso está bien. Pero si anclas cerca del borde, no. **Mide el canal
alfa del render**, no la posición del ancla.

---

## Render

```bash
npx hyperframes check      # caza clips solapados y salidas sin hard kill
npx hyperframes render --format webm -w 3 --protocol-timeout 600000
```

**`-w 3`.** Con `auto` (6 workers) el render se muere alrededor del cuadro 600 con
`Page.captureScreenshot timed out`. Con 3 termina, y además va más rápido que el
intento que falló.

`--format webm` para tener canal alfa y poder componer encima del video.
