# Reel Printer 9000

**English** · [Español](README.es.md)

A Claude Code plugin for people who have never edited a video. Put your raw phone clips in a folder, type one command, and get a finished Reel, TikTok or Short.

![Example made with one command](docs/example.gif)

[Watch the example with sound](docs/example.mp4). It was made from four raw clips of [Redline](https://github.com/Daniell-pena/redline), with a computer voice and one line said twice on purpose. The plugin dropped the bad take by itself.

## Install

In Claude Code:

```
/plugin marketplace add Daniell-pena/reel-printer-9000
/plugin install reel-printer-9000@reel-printer
```

Then:

```
/setup
/reel my-clips
```

`/setup` asks for your colors, fonts and language, finds ffmpeg and installs what is missing. You do it once.

You need [Claude Code](https://claude.com/claude-code), Python 3.10 or newer, and ffmpeg.

## What you get

![Frames from the finished example](docs/sheet.jpg)

- **Cuts on your voice.** Long pauses go away. If you say a line twice, the last take stays.
- **Subtitles** that follow your words and stay off your face.
- **Your screenshots on screen** when you name them, in four layouts: window, full scene, full screen or top half.
- **429 sound effects** in 19 groups (click, typing, money, error, message and more), with no repeats inside a video.
- **Soft music** that drops when you talk.
- **HDR color fixed clip by clip**, so iPhone footage does not look gray.
- **Final volume near -14 LUFS**, checked on the finished file.
- **A cover line at the start and a button at the end**, if you want them.

Each run leaves the video, a version with no music, an `.srt` file and a sheet of frames so you can check it fast.

## Commands

| Command | What it does |
|---|---|
| `/setup` | Saves your brand. Once. |
| `/reel <folder>` | Raw clips in, finished video out. |
| `/caption <video>` | Writes the post text. |
| `/imagen <idea>` | Backgrounds and icons, free options first. |
| `/viral <links>` | Pulls the public numbers of videos that worked. |

If another plugin uses the same name, type the long one: `/reel-printer-9000:reel`.

## Put something on screen

Add `apoyo.json` next to your clips, or let Claude write it for you:

```json
[
  {"cuando": "your browser", "archivo": "menu.png", "segundos": 2.2, "modo": "ventana", "titulo": "In your browser"},
  {"cuando": "melt down", "sonido": "error"}
]
```

`cuando` is the words you say. `archivo` is the image or video to show. `modo` is `ventana` (window), `escena` (scene), `lleno` (full) or `mitad` (half).

## Use it without Claude Code

```sh
git clone https://github.com/Daniell-pena/reel-printer-9000
cd reel-printer-9000
pip install -r requirements.txt
python tools/verificar.py
python tools/reel.py my-clips --idioma en --gancho "Your hook" --cta "Save this"
```

| Option | What it does |
|---|---|
| `--solo-texto` | Shows what it heard and what it would cut. Renders nothing. |
| `--quitar 3,7` / `--dejar 2` | Remove or bring back a line by its number. |
| `--corrige "red line=Redline"` | Fixes a word it heard wrong. |
| `--guion script.txt` | You read a script: keeps the last take of each line. |
| `--musica no` | No music. You can also pass your own file. |

Other tools in `tools/`: `pantalla.py` takes a screenshot of a web page and highlights a line, `arreglo.py` finds flashes in a finished video (very dark footage can give false alarms), `sonidos.py` lists the sounds.

## What it does not do

- It never sends your footage through a video generator. Your face stays yours.
- It adds no filters and no skin smoothing.
- It does not post anything for you.
- It needs a voice. A video with no talking is not for this tool.

## Good to know

- Rendering takes about 3 to 8 times the length of the video on a normal laptop with no graphics card.
- Transcription runs on your computer. The first run downloads the speech model.
- Tested on Windows 11 with Python 3.12. Mac and Linux should work, but I have not tested them yet.
- Tool messages and the inside guides are in Spanish. Claude answers in your language.

## License

Code is [MIT](LICENSE). Sounds are CC0 or MIT ([list](sonidos/LICENCIAS.txt)). Fonts use the Open Font License.

Made by [Daniel Pena](https://github.com/Daniell-pena).
