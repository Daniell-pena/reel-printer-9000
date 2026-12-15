# Script format

**English** · [Español](script-format.es.md)

A reel is a folder with a `script.json`, your recording and your images.

```
my-reel/
  script.json
  voice.mp3        or take-1.mov, take-2.mov
  music.mp3        optional
  screens/         your images
```

```
python engine/make.py my-reel                     the whole video
python engine/make.py my-reel --sheet             only a sheet of frames, in seconds
python engine/make.py my-reel --clip a.mov b.mov  use these recordings
python engine/make.py my-reel --out final.mp4     save it here
```

You get `out/<id>.mp4`. The version before goes to `out/previous/`. The sheet of frames is `work/<id>/sheet.jpg`. Only the scenes you change are drawn again.

The full example is in [examples/four-questions/script.json](../examples/four-questions/script.json).

## Top level

| Field | What it is |
|---|---|
| `id` | Name of the output file |
| `language` | Language of the voice: `en`, `es`, `pt`... |
| `handle` | Small tag on top |
| `voice` or `clips` | One recording, or a list in order |
| `misheard` | Words the listener gets wrong: `{"heard": "right"}` |
| `music`, `music_volume` | File and level. `.07` soft, `.14` normal, `.28` loud |
| `music_duck` | Lowers the music under the voice. `true` or `false` |
| `scenes` | The list of scenes |

## Scene

| Field | What it is |
|---|---|
| `say` | The exact words you say in this scene |
| `title` | Two lines. The first in condensed capitals, the second in italic serif on a yellow strip |
| `face` | `true` puts you under the window. Needs a video recording and the cutout model |
| `background` | `paper` with a person, `ink` or `press` without. The old names `light`, `petrol` and `bay` still work |
| `keywords` | Words that get a yellow strip in the subtitles |
| `events` | Names for moments, used by `sounds` and `visual` |
| `sounds` | `[time, "folder/name", volume]`, volume from `.15` to `.25` |
| `visual` | What opens in the window |

### Times

Times are in seconds from the start of the scene.

- `0.55` is a fixed time.
- `"@price|.4"` is the moment you say "price". If the word was not heard, it is 40% of the scene.
- In `sounds` and `visual` you can use an event by name, also moved a little: `"p"`, `"p+.2"`, `"p-.2"`.

Sounds do not play before 0.3 s, so the first word is clean.

## Visuals

Coordinates are pixels of your own image. Image paths are relative to the script.

### `screen`: a browser window with your image

```json
{
  "type": "screen",
  "url": "yourshop.com",
  "image": "screens/shop.jpg",
  "camera": [[0, 700, 587, 1], [0.9, 640, 560, 1.4, 0.6]],
  "marks": [{"kind": "box", "at": "p", "x": 76, "y": 512, "w": 730, "h": 62, "click": true}]
}
```

- `camera` is a list of `[time, center x, center y, zoom, seconds of the move]`. Zoom 1 shows the full width of the image.
- `marks`: `highlight`, `box`, `strike`, `cross`, `check`, `wrong` or `type`. With `"click": true` the mouse goes there and clicks.
- A `type` mark writes over the image. It also takes `from`, `to`, `size`, `background`, `color` and `font`.
- `clicks`: `[{"at", "x", "y"}]`, clicks with no mark.
- `numbers`: `{"count", "at", "suffix"}`, big numbers that pop in.

Use images at least 1400 px wide and about 1180 px tall so the window is full.

### The others

| `type` | Shows | Fields |
|---|---|---|
| `address` | Text typed in a browser bar, page below | `text`, `image`, `note`, `at` |
| `record` | A record where one value changes | `header`, `rows`, `label`, `old`, `new`, `at`, `question: {text, answer, at, answer_at}` |
| `invoice` | Rows and a total | `header`, `columns`, `rows`, `total: {label, price, at}` |
| `compare_bars` | One block against a growing pile | `left: {label, block, note, at}`, `right: {label, blocks, note, at}` |
| `two_windows` | Two windows, one over the other | `top: {url, image, tag, at}`, `bottom` the same |
| `checklist` | Lines that get checked | `items`, `note`, `at` |
| `saved_post` | A post that gets saved | `title`, `numbers`, `tag`, `at` |

The example uses all of them.

## Change the look

Colors, fonts and layout are in [templates/reel.html](../templates/reel.html). The backgrounds and the cursor are made by `scripts/backgrounds.py` and the example music by `scripts/music.py`. To turn your own HTML pages into images for the windows, use `scripts/screens.py`.
