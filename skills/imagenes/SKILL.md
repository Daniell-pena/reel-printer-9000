---
name: imagenes
description: Fondos, texturas, iconos y logos para los gráficos del video. Elige el generador según el bolsillo y la necesidad de quien lo usa. Usar cuando pidan una imagen, un fondo, un icono, un logo o material visual para una pieza.
---

# Imágenes, iconos y logos

**La regla que casi todo el mundo se salta: cada cosa se hace con la herramienta
que le toca.** Pedirle un icono a un generador de imágenes es la forma más rápida
de que el video se vea amateur.

| necesitas | herramienta | por qué |
|---|---|---|
| **icono** | `tools/iconos.py` (SVG) | trazo limpio, mismo grosor, escala sin pixelarse |
| **fondo o textura** | `tools/imagen.py` | es justo lo que un generador hace bien |
| **vidrio, tarjetas, paneles** | `plantillas/graficos/vidrio.html` | es CSS, no una imagen |
| **logo de una app** | el oficial, descargado | generarlo sale deforme y además es su marca |
| **tu propio logo** | el archivo del cliente | nunca lo generes |

---

## Pregunta antes de gastar

Cuando pidan material visual, **pregunta primero** con `AskUserQuestion`, y da una
recomendación según el caso:

**Si no quiere gastar nada** (el caso normal al empezar):
- iconos → `tools/iconos.py`, gratis y sin cuenta
- fondos → `tools/imagen.py`, que usa **pollinations** por defecto: sin clave, sin
  cuenta, calidad decente
- **Con esos dos ya se hace un reel completo.** Dilo, no lo escondas.

**Si ya paga algo o quiere lo mejor:**
- **Gemini 3 Pro Image** es lo mejor que hay hoy para fondos y ambientes. Clave
  gratis en `aistudio.google.com`, y tiene cuota gratis antes de cobrar.
- **gpt-image-1** de OpenAI, unos $0.04 a $0.08 por imagen. Muy bueno cuando el
  prompt es muy específico.

**Nunca elijas por él sin decirle el costo.** Y si tiene la clave puesta pero el
trabajo se hace gratis igual, propón lo gratis primero.

Para ver qué hay disponible ahora mismo:
```bash
python tools/imagen.py --motores
```

---

## Iconos

```bash
python tools/iconos.py jeringa cita megafono
python tools/iconos.py --buscar mensaje
python tools/iconos.py star --color "#D88057" --grosor 2.5 --tam 256
```

Salen de Lucide, licencia ISC, uso comercial permitido. Más de 1000 iconos con el
**mismo trazo**, que es lo que hace que un set se vea parejo. Acepta nombres en
español (`jeringa`, `cita`, `dinero`, `cliente`, `regalo`, `tienda`...).

Sin `--color` toma el acento de `mi-marca.json`.

**Recuerda la regla 10:** en una enumeración van iconos y **cero palabras**. Si el
gráfico repite el subtítulo, sobra.

---

## Fondos

```bash
python tools/imagen.py "fondo oscuro con vetas de luz coral, cinematografico"
python tools/imagen.py "..." --motor gemini --ancho 1080 --alto 1920
```

Lo que funciona en un prompt de fondo:
- **nombra el color en hex**: "near-black #0A0A0A with #D88057 streaks"
- **di la sensación**, no el objeto: cinematográfico, suave, con grano, con niebla
- **pide que no haya nada más**: el script ya añade "no text, no letters, no logo,
  no people" a todos los prompts

Lo que sale mal:
- pedir texto dentro de la imagen. Sale ilegible **siempre**. El texto se pone
  encima con CSS.
- pedir una interfaz o una captura de pantalla. Para eso se graba la pantalla de
  verdad, que además es la prueba.
- pedir una cara. Si el video necesita una cara, es la tuya.

---

## Logos de apps

Si el video habla de Claude, n8n o Supabase, **usa el logo oficial**, bajado de su
página de marca. No lo generes y no lo redibujes.

Y acuérdate de la regla de color: **el acento de ese video es el color oficial de
esa app**, no el tuyo. El tuyo es para cuando el video es sobre ti.

---

## Lo que NO está disponible (comprobado el 2026-08-30)

- **fal.ai / FLUX**: saldo en negativo. No funciona hasta recargar.
- **Higgsfield por API**: devuelve 403. Se usa desde su propia interfaz, no desde
  un script.

Si alguna de las dos vuelve, se añade como motor en `tools/imagen.py`. No las
recomiendes mientras estén así.

---

## Antes de meter una imagen en el video

**Ábrela y mírala.** Un fondo generado puede traer una marca de agua, una cara
borrosa o texto ilegible que no pediste. Es más rápido mirarla que descubrirlo en
el render final.
