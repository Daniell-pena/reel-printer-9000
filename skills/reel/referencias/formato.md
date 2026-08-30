# Formato: las cuatro plantillas

Medido cuadro por cuadro sobre reels que de verdad funcionaron. Las cifras están en
**1080x1920**. Si tu formato es otro, escálalas por proporción, no las copies.

## Zona segura

**Todo lo que importe va entre `y = 300` y `y = 1560`.** Instagram tapa arriba con el
nombre de la cuenta y abajo con el caption y los botones.

Verifícalo sobre el **canal alfa** del render, no a ojo. La animación de entrada y el
glow suman píxeles que el ancla del elemento no te dice: un panel anclado a 380 se
salió hasta 1615 por un offset de entrada de 60 px más 15 de glow.

---

## Las cuatro plantillas, y nada más

Un reel entero se arma con cuatro formas. No inventes una quinta.

| # | Plantilla | Cuándo |
|---|---|---|
| A | Cara a pantalla completa | la frase es opinión o es sobre la persona |
| B | Gráfico arriba / cara abajo | enseña un dato y quieres ver su reacción |
| C | Screen recording a pantalla completa | la prueba: el código, la app, la terminal |
| D | Gráfico de marca a pantalla completa | logos, diagramas, contadores |

**Ritmo: un cambio de plantilla cada ~2.3 s.** En un reel de 32 s eso son 14 cambios.

---

## Plantilla B — la que hay que hacer bien

Es la que da el look caro y la que casi nadie copia bien.

**El truco: se le recorta el fondo y la cabeza SE SALE por encima de la tarjeta.**
No es un split limpio arriba/abajo. La tarjeta con su fondo empieza en un sitio, y el
pelo recortado sube 240 px por encima del borde. Por eso no se ve a plantilla.

```
y = 0      ┌──────────────────────────┐
           │  zona de gráfico          │  fondo liso, claro u oscuro
y = 225    │      [logo de la app]     │  la marca, en su color oficial
y = 333    │      Nombre en serif      │  ~66 px de altura de mayúscula
           │                           │
y = 570    │   [tarjeta] [tarjeta]     │  iconos reales, 218 px, gris claro
           │      conectores punteados │
y = 880    │        SUBTITULO          │  centrado, sans negra, 72 px
y = 945    │   ▲ aquí rompe el pelo    │  <-- el recorte sube hasta aquí
y = 1185   ├──────────────────────────┤  <-- borde superior de la tarjeta
           │                           │  radio 90 px, ancho completo
           │        LA CARA            │
y = 1920   └──────────────────────────┘
```

**La razón técnica del vestuario:** prenda **oscura y lisa** contra **pared clara**
hace que el recorte de fondo salga sin halo. Sin eso, la plantilla B no funciona.

---

## Plantilla C — el screen recording

Nunca a sangre. Siempre una tarjeta flotando sobre una copia **borrosa y oscurecida
del mismo screen recording**.

- Ancho: **864 px** = 80% del ancho, centrada (x 162 a 918)
- Centro vertical: **y 595** (31% de la altura)
- Borde en el color de acento: **15 px**
- Radio de esquina: **36 px**

Para señalar algo dentro del código: **rectángulos redondeados del color de acento**
encima de la línea. Sin flechas, sin texto.

---

## El plano: cómo sentarse

- **Pared lisa**, un color desaturado. Sin cuadros, sin plantas, sin nada.
- **A 1.5 a 2 m de la pared.** El fondo queda suave y no hay sombra dura detrás.
- **Una fuente grande y suave de frente**, un poco por encima de los ojos y un poco a
  un lado.
- **Cámara a la altura de los ojos, centrada.** Nunca desde abajo.
- **Encuadre:** cabeza y hombros, ojos al **35-40% de la altura**.
- **Ropa oscura, lisa, sin logo.**

---

## Color

**El acento del video es el color oficial de la app o herramienta del tema**, no el
tuyo. Si el video es de n8n, todo es rojo n8n. Tu color de `mi-marca.json` es para
cuando el video es sobre ti.

Solo dos fondos, y alternan dentro del mismo video:
- casi negro, para código y terminal
- blanco roto o crema, para diagramas y logos

Una vez por reel, un plano **a sangre entera del color de acento**. Es el golpe
visual del medio.

---

## Reglas duras de gráficos

1. **Nunca sobre la cara.** Pantalla completa opaca, o fuera de ella.
2. **No des por hecho que hay banda arriba.** En planos de pie el pelo llega a `y=62`.
   Mide la cabeza en cada corte.
3. **Enumeraciones = iconos, cero palabras.** Si repite el subtítulo, sobra.
4. **El panel sale después del corte**, nunca con un fundido de dos cuadros.
