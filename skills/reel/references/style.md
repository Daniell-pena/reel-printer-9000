# Style

## Script

- 8 to 11 scenes of 2 to 4 seconds. 25 to 40 seconds in total.
- One idea for the whole video. Short sentences, the way the user talks.
- The first sentence says what the viewer gets. The first frame works as a cover: title, full window, and it makes sense with the sound off.
- One call to action, at the end.
- With a person, mix scenes: about half with `"face": true`, half without.

## Picture

- Something new every 2 or 3 seconds, on the word being said: a click, a mark, a number, a value that changes.
- Two title lines per scene. The second is the important one. Keep each under about 24 characters.
- The person stays still. No zoom on them, no shake, nothing on top of them.
- Show the real thing. If the voice says "invoice", show an invoice with rows and a total, not an icon.
- Fill the window. No empty half, no tiny text. Text in a screen must be 28 px or more once it is on the video.
- New screens for each video. Do not reuse them.
- Made-up names, `.example` addresses and 555 phone numbers. No real customer data and no other company's page without permission.
- Strong contrast between the mark and what is behind it.

## Look

The default look is a print shop: printer paper with sprocket holes, press proofs, crop marks and process ink. Change it in `templates/reel.html` and `scripts/backgrounds.py`.

| Color | Hex | Used for |
|---|---|---|
| Press Black | `#1C1B19` | Text, borders, the `ink` background |
| Charcoal | `#2B2A26` | Sprocket strips on `ink` |
| Press Green | `#145C42` | The `press` background, invoice header, bars |
| Deep Green | `#0F4A35` | Sprocket strips on `press` |
| Green-bar Paper | `#F6F8F3` | The `paper` background, text on dark |
| Green-bar Band | `#DDEBDF` | Bands on `paper` |
| Sprocket Strip | `#E6EAE3` | Sprocket strips on `paper` |
| Plate Gray | `#C9CCC4` | Panel borders |
| Process Yellow | `#FFD400` | Title strip, key words, totals, cursor outline |
| Highlighter | `#FFE45C` | The `highlight` mark |
| Process Magenta | `#E5007E` | Box and click marks, arrows, strip shadow |
| Dark Magenta | `#C2006A` | Small notes on light windows |
| Proof Red | `#D7263D` | Strike, wrong, new values |
| Stamp Green | `#1E7B4F` | Check, right |
| Slug Gray | `#8C877C` | Slug text on the backgrounds |

Black on yellow, black on paper and paper on ink or press all pass WCAG AA.

- **Sofia Sans Condensed**, black and in capitals, for the first title line. It reads like a newspaper headline and fits long lines.
- **Newsreader Italic** for the second line, on a yellow strip with a hard magenta shadow, like the deck line under a headline.
- **Sofia Sans** for subtitles and text in the windows. Same family as the titles, so the frame stays calm.
- **Courier Prime** for the handle tag and slug lines, like the text a printer puts on the edge of the sheet.
- Marks are print marks: magenta crop corners for `box`, a registration target for the click, a yellow highlighter for `highlight`.
- Hard shadows only. No soft glow, no gradients, no rounded toy shapes.

## Sound

- Each sound has a cause on screen: a click, a page that opens, an error.
- Volume from .15 to .25. One or two per scene. Nothing before 0.3 s.
- Change the sounds from one scene to the next. Pick them from `sounds/manifest.json`, which says what each folder is for.
- Soft music under the voice. `.07` soft, `.14` normal, `.28` loud. Use music you have the right to publish. `scripts/music.py` makes a simple track.

## Cuts

- Hard cuts. No fades and no flashes.
- No silence longer than 0.35 s between sentences.
- Never mix two takes inside one sentence.
