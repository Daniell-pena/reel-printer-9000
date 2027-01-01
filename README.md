# Reel Printer 9000

**English** · [Español](README.es.md)

Record your voice, write a short script, run one command. You get a finished Reel, TikTok or Short.

![Example made with one command](docs/example.gif)

[Watch it with sound](docs/example.mp4). Everything in it comes from [this script](examples/four-questions/script.json).

## Install

You need Python 3.10 or newer, [ffmpeg](https://ffmpeg.org/download.html) and Chrome or Edge.

### With Claude Code

```
/plugin marketplace add Daniell-pena/reel-printer-9000
/plugin install reel-printer-9000@reel-printer
```

Open the folder where you keep your videos, then:

```
/setup
/reel my-recording.mp4
```

### Without it

```
git clone https://github.com/Daniell-pena/reel-printer-9000
cd reel-printer-9000
python scripts/setup.py
```

Now make the example. On Windows:

```
.venv\Scripts\python engine\make.py examples\four-questions
```

On Mac or Linux:

```
.venv/bin/python engine/make.py examples/four-questions
```

The video is in `out/four-questions.mp4`.

## What you get

![Frames of the example](docs/sheet.jpg)

- **The good takes.** Say a line twice and the last one stays. Long pauses go away.
- **Windows that open on the word you say**, with a mouse that clicks, marks and types.
- **Eight kinds of scenes:** browser, address bar, record, invoice, bars, two windows, checklist and saved post.
- **You on camera, if you want.** You are cut out of your room and step in front of the frame, under the window. No zooms on you.
- **A print shop look.** Printer paper with sprocket holes, condensed headlines, a yellow proof strip and magenta crop marks.
- **Subtitles** word by word, with the key words on a yellow strip.
- **429 sounds** and a soft music track you can use.
- **Fast changes.** Only the scenes you edit are drawn again.
- **1080 x 1920, 30 fps, about -14 LUFS**, ready to post.

## Make your own

Copy `examples/four-questions`, change the words in `script.json` and put your recording next to it. All the fields are in [docs/script-format.md](docs/script-format.md).

To appear on camera, run `python scripts/setup.py --model` once. It downloads a 176 MB file that cuts you out of the background.

| Command | What it does |
|---|---|
| `engine/make.py my-reel --sheet` | A sheet of frames, to check before the full video |
| `engine/make.py my-reel` | The video |
| `engine/takes.py my-clips` | What you said in each clip |
| `engine/check.py my-reel/script.json` | Finds missing words, silences and empty frames |
| `engine/find_flashes.py video.mp4` | Finds frames that flash |
| `engine/quickfix.py in.mp4 out.mp4` | Repairs single frames without drawing again |
| `engine/review_gemini.py` | Optional second opinion, with your own Gemini key |
| `scripts/screens.py my-reel/screens` | Turns your HTML pages into images for the windows |

## Good to know

- Your recordings stay on your computer. Only `review_gemini.py` uploads a video, and only when you run it.
- The first run downloads the Whisper listening model, about 480 MB.
- It does not post for you.
- Tested on Windows 11, Mac and Linux. [An automatic test](https://github.com/Daniell-pena/reel-printer-9000/actions/workflows/test.yml) installs it from zero on each one and makes the example.
- Putting yourself on camera is only tested on Windows.
- If Windows blocks a package, allow it or ask whoever manages your computer.
- The old version is in the [history](https://github.com/Daniell-pena/reel-printer-9000/commits/main).

## License

[MIT](LICENSE). Sounds, fonts and models have their own, in [LICENSES.md](LICENSES.md).

Made by [Daniel Pena](https://danielpena.dev). I build websites, apps and automations for businesses.
