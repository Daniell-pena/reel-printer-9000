---
name: reel
description: Makes or fixes a vertical video (Reel, TikTok, Short) from a recording and a short script. Picks the good takes, times every scene to the voice, opens realistic windows with a moving mouse, adds word by word subtitles, sounds and music, and checks the result. Use when the user says "make a reel", "edit my video", "turn this idea into a video", "fix the video", "haz un reel", "edita mi video" or "corrige el video".
---

# Make a reel

The engine does the editing. Your work is a good script, good screens and a careful look at the result.

Set `ROOT` to the plugin folder (`${CLAUDE_PLUGIN_ROOT}`, or the cloned repo). Run everything from the user's own folder with the Python in its `.venv`. If there is no `.venv` or `config.json`, run `python ROOT/scripts/setup.py` first. Add `--model` when a person appears on screen. It downloads 176 MB, so tell the user.

Speak and write the script in the user's language.

## Steps

1. **Listen.** If there is a recording, run `python ROOT/engine/takes.py <folder>`. It lists what was said in each clip. Keep the last good take of each line, and take the whole line from one take. If there is no recording, write the script and let the user record it. Do not invent a voice unless they ask.
2. **Write `my-reel/script.json`.** Fields are in `ROOT/docs/script-format.md`, and a full example is in `ROOT/examples/four-questions/script.json`. Follow [references/style.md](references/style.md).
3. **Make the screens.** Write one HTML page per screen, 1400 px wide and at least 1180 px tall, and run `python ROOT/scripts/screens.py my-reel/screens`. Real captures from the user work too. Look at each image and write down the pixel position of what you will mark.
4. **Sheet first.** Run `python ROOT/engine/make.py my-reel --sheet` and look at `work/<id>/sheet.jpg`. Fix titles, marks and empty windows here. It takes seconds.
5. **Render.** Run `python ROOT/engine/make.py my-reel`. Read every WARNING it prints. Run it in the background if the video is long.
6. **Check.** Follow the list below and fix what you find. Only changed scenes are drawn again.
7. **Deliver.** Give the path of the mp4 and say in one line what you could not check. Never publish it for the user.

## Check

- `python ROOT/engine/check.py my-reel/script.json`: words that are missing or cut, repeats, silent gaps, black or empty frames.
- `python ROOT/engine/find_flashes.py out/<id>.mp4`: single frames that flash.
- Open the sheet. Every mark must sit on its target, every title must fit, and no text may cover another.
- Look at the first frame and the last one. The voice starts at once and the video ends on the last word.
- If the listener gets a word wrong, add it to `misheard` and run it again.
- Optional: `python ROOT/engine/review_gemini.py rev out/<id>.mp4 --script my-reel/script.json`. It uploads the video to Google and uses the user's own key, so ask first.

## Fix a finished video

A change in words, marks or sounds goes in the script, then render again. For one bad frame in the finished mp4, `python ROOT/engine/quickfix.py` repairs it in seconds without drawing anything.

## Study another reel

When the user shares a reel they like, learn how it is edited: how long each shot is, what enters on which word, when sounds play. Make a table of shots, then write your own script. Never copy its clips, text, logo or music. `review_gemini.py ref video.mp4` can write the table, if the user agrees to send it.
