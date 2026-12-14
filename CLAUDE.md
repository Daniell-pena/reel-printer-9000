# Reel Printer 9000

Video engine plus a Claude Code plugin. The skill is in `skills/reel/SKILL.md`.

- `engine/make.py` runs everything: listen, clean, time, draw, mix, check.
- `templates/reel.html` draws one frame for a given time with `seek(t)`. It has no clock and no random values, so every render is the same.
- Machine settings go in `config.json` (not in git) or environment variables. Never put a path or a key in the code.
- Names of files, folders and code are in English. `README.md` and `README.es.md` say the same thing, so change both.
- After a change, render `examples/four-questions`, look at its sheet, and run `engine/check.py` and `engine/find_flashes.py`.
- Only add sounds, fonts or images that can be redistributed, and list them in `LICENSES.md`.
