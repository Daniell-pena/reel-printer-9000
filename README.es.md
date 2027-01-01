# Reel Printer 9000

[English](README.md) · **Español**

Graba tu voz, escribe un guion corto y corre un comando. Sale un Reel, TikTok o Short terminado.

![Ejemplo hecho con un comando](docs/example.gif)

[Míralo con sonido](docs/example.mp4). Todo lo que se ve sale de [este guion](examples/four-questions/script.json).

## Instalar

Necesitas Python 3.10 o más nuevo, [ffmpeg](https://ffmpeg.org/download.html) y Chrome o Edge.

### Con Claude Code

```
/plugin marketplace add Daniell-pena/reel-printer-9000
/plugin install reel-printer-9000@reel-printer
```

Abre la carpeta donde guardas tus videos y luego:

```
/setup
/reel mi-grabacion.mp4
```

### Sin Claude Code

```
git clone https://github.com/Daniell-pena/reel-printer-9000
cd reel-printer-9000
python scripts/setup.py --language es
```

Ahora haz el ejemplo. En Windows:

```
.venv\Scripts\python engine\make.py examples\four-questions
```

En Mac o Linux:

```
.venv/bin/python engine/make.py examples/four-questions
```

El video queda en `out/four-questions.mp4`.

## Lo que hace

![Cuadros del ejemplo](docs/sheet.jpg)

- **Las tomas buenas.** Si dices una frase dos veces, queda la última. Las pausas largas se van.
- **Ventanas que se abren en la palabra que dices**, con un mouse que hace clic, marca y escribe.
- **Ocho tipos de escena:** navegador, barra de dirección, ficha, factura, barras, dos ventanas, lista y post guardado.
- **Tú en cámara, si quieres.** Te recorta de tu cuarto y sales por delante del marco, debajo de la ventana. Sin zoom encima de ti.
- **Estilo de imprenta.** Papel de impresora con perforaciones, títulos condensados, una cinta amarilla de prueba y marcas de corte magenta.
- **Subtítulos** palabra por palabra, con las palabras clave sobre una cinta amarilla.
- **429 sonidos** y una música suave que puedes usar.
- **Cambios rápidos.** Solo se dibujan otra vez las escenas que editas.
- **1080 x 1920, 30 cuadros por segundo, cerca de -14 LUFS**, listo para publicar.

## Haz el tuyo

Copia `examples/four-questions`, cambia las palabras en `script.json` y pon tu grabación al lado. Escribe `"language": "es"` si hablas en español. Todos los campos están en [docs/script-format.es.md](docs/script-format.es.md).

Para salir en cámara, corre una vez `python scripts/setup.py --model`. Descarga un archivo de 176 MB que te recorta del fondo.

| Comando | Qué hace |
|---|---|
| `engine/make.py my-reel --sheet` | Una hoja de cuadros, para revisar antes del video completo |
| `engine/make.py my-reel` | El video |
| `engine/takes.py my-clips` | Lo que dijiste en cada clip |
| `engine/check.py my-reel/script.json` | Busca palabras que faltan, silencios y cuadros vacíos |
| `engine/find_flashes.py video.mp4` | Busca cuadros que parpadean |
| `engine/quickfix.py in.mp4 out.mp4` | Arregla cuadros sueltos sin dibujar otra vez |
| `engine/review_gemini.py` | Segunda opinión opcional, con tu propia clave de Gemini |
| `scripts/screens.py my-reel/screens` | Convierte tus páginas HTML en imágenes para las ventanas |

## Bueno saber

- Tus grabaciones se quedan en tu computadora. Solo `review_gemini.py` sube un video, y solo si lo corres.
- La primera vez descarga el modelo Whisper que escucha tu voz, unos 480 MB.
- No publica por ti.
- Probado en Windows 11, Mac y Linux. [Una prueba automática](https://github.com/Daniell-pena/reel-printer-9000/actions/workflows/test.yml) lo instala desde cero en cada uno y hace el ejemplo.
- Salir en cámara solo está probado en Windows.
- Si Windows bloquea un paquete, permítelo o pregunta a quien maneja tu computadora.
- La versión vieja está en el [historial](https://github.com/Daniell-pena/reel-printer-9000/commits/main).

## Licencia

[MIT](LICENSE). Los sonidos, letras y modelos tienen la suya, en [LICENSES.md](LICENSES.md).

Hecho por [Daniel Pena](https://danielpena.dev). Hago páginas web, apps y automatizaciones para negocios.
