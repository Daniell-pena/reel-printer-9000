---
description: Gets Reel Printer ready on this computer. Run it once.
---

Get Reel Printer ready in the current folder.

1. Ask the user, in their language and in one message: the handle to show on top of the video, the language they speak in their recordings, and if they will appear on camera.
2. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/setup.py" --handle <handle> --language <code>`. Use `python3` if `python` is not there. Add `--model` only if they appear on camera, and tell them first that it downloads a 176 MB file.
3. If ffmpeg is missing, show the install command the script printed and ask before you run it.
4. Render the example with the command printed at the end, look at `work/four-questions/sheet.jpg`, and tell the user where the mp4 is.
