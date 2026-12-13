# Reel Printer 9000

[English](README.md) · **Español**

Un plugin de Claude Code para gente que nunca ha editado un video. Pones tus clips crudos del teléfono en una carpeta, escribes un comando y sale un Reel, TikTok o Short terminado.

![Ejemplo hecho con un comando](docs/example.gif)

[Mira el ejemplo con sonido](docs/example.mp4). Salió de cuatro clips crudos de [Redline](https://github.com/Daniell-pena/redline), con voz de computadora y una frase repetida a propósito. El plugin quitó solo la toma mala.

## Instalar

En Claude Code:

```
/plugin marketplace add Daniell-pena/reel-printer-9000
/plugin install reel-printer-9000@reel-printer
```

Después:

```
/setup
/reel mis-clips
```

`/setup` te pregunta colores, letras e idioma, encuentra ffmpeg e instala lo que falta. Se hace una sola vez.

Necesitas [Claude Code](https://claude.com/claude-code), Python 3.10 o más nuevo, y ffmpeg.

## Lo que sale

![Cuadros del ejemplo terminado](docs/sheet.jpg)

- **Corta por tu voz.** Quita las pausas largas. Si dices una frase dos veces, se queda con la última.
- **Subtítulos** que siguen tus palabras y no te tapan la cara.
- **Tus capturas en pantalla** cuando las nombras, en cuatro formas: ventana, escena, pantalla completa o mitad de arriba.
- **429 efectos de sonido** en 19 grupos (clic, tecla, dinero, error, notificación y más), sin repetir en el mismo video.
- **Música suave** que baja cuando hablas.
- **Color HDR corregido clip por clip**, para que lo grabado con iPhone no salga gris.
- **Volumen final cerca de -14 LUFS**, medido en el archivo terminado.
- **Una frase al principio y un botón al final**, si los quieres.

Cada vez deja el video, una versión sin música, un archivo `.srt` y una hoja con cuadros para revisarlo rápido.

## Comandos

| Comando | Qué hace |
|---|---|
| `/setup` | Guarda tu marca. Una sola vez. |
| `/reel <carpeta>` | Entran clips crudos, sale el video. |
| `/caption <video>` | Escribe el texto del post. |
| `/imagen <idea>` | Fondos e iconos, con las opciones gratis primero. |
| `/viral <links>` | Saca los números públicos de videos que funcionaron. |

Si otro plugin usa el mismo nombre, escribe el largo: `/reel-printer-9000:reel`.

## Poner algo en pantalla

Agrega `apoyo.json` junto a tus clips, o deja que Claude lo escriba:

```json
[
  {"cuando": "entré a la página", "archivo": "web.png", "segundos": 3, "modo": "ventana", "titulo": "La página"},
  {"cuando": "le doy clic", "sonido": "click"}
]
```

`cuando` son las palabras que dices. `archivo` es la imagen o el video que se ve. `modo` es `ventana`, `escena`, `lleno` o `mitad`.

## Usarlo sin Claude Code

```sh
git clone https://github.com/Daniell-pena/reel-printer-9000
cd reel-printer-9000
pip install -r requirements.txt
python tools/verificar.py
python tools/reel.py mis-clips --gancho "Tu frase" --cta "Guárdalo"
```

| Opción | Qué hace |
|---|---|
| `--solo-texto` | Muestra lo que oyó y lo que quitaría. No hace el video. |
| `--quitar 3,7` / `--dejar 2` | Quita o recupera una frase por su número. |
| `--corrige "jeison=JSON"` | Arregla una palabra que oyó mal. |
| `--guion guion.txt` | Si leíste un texto, se queda con la última toma de cada línea. |
| `--musica no` | Sin música. También acepta tu propio archivo. |

Otras herramientas en `tools/`: `pantalla.py` captura una página web y resalta una frase, `arreglo.py` busca flashes en un video terminado (con tomas muy oscuras puede avisar de más), `sonidos.py` lista los sonidos.

## Lo que no hace

- Nunca pasa tu video por un generador. Tu cara se queda como es.
- No pone filtros ni suaviza la piel.
- No publica nada por ti.
- Necesita una voz. Un video sin hablar no es para esta herramienta.

## Bueno saberlo

- El render tarda unas 3 a 8 veces lo que dura el video, en una laptop normal sin tarjeta gráfica.
- La transcripción corre en tu computadora. La primera vez descarga el modelo de voz.
- Probado en Windows 11 con Python 3.12. En Mac y Linux debería funcionar, pero todavía no lo he probado.

## Licencia

El código es [MIT](LICENSE). Los sonidos son CC0 o MIT ([lista](sonidos/LICENCIAS.txt)). Las letras usan la Open Font License.

Hecho por [Daniel Pena](https://github.com/Daniell-pena).
