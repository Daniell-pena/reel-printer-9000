"""Optional second opinion: Gemini watches the whole video, picture and sound, and returns JSON.

    python engine/review_gemini.py ref video.mp4                          shot by shot breakdown of a reel you want to study
    python engine/review_gemini.py rev out/my-reel.mp4 --script my-reel/script.json     problems in your render
    python engine/review_gemini.py models                                 which model it will use

It needs `pip install google-genai` and a key of your own in GEMINI_API_KEY (environment variable or .env).
The video is uploaded to Google and deleted when the answer arrives. Google may charge for use of your key.
Use it next to engine/check.py, not in its place.
"""
import argparse, json, os, pathlib, sys, time

import config

MODELS = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-2.5-flash"]   # first one that answers

REF = """You are a video editor. Watch this WHOLE reel, picture and sound, frame by frame.
Break it down shot by shot so another editor can learn how it is edited (the editing, not the content).
Return ONLY JSON:
{
 "duration_s": number,
 "summary": "what it is about, one sentence",
 "hook": {"t_end": number, "on_screen": str, "spoken": str, "text_on_screen": str},
 "layout": "how the screen is divided (person, window, background, borders, colours)",
 "music": {"present": bool, "style": str, "level_vs_voice": "very low|low|medium", "changes": [{"t": number, "what": str}]},
 "shots": [
   {"n": int, "t_start": number, "t_end": number,
    "cut_word": "the exact word spoken when this shot enters",
    "spoken": str,
    "person": "visible or not, position, size, whether it moves or zooms",
    "screen": "what is shown: app, website, image, logo, icon, text, in detail",
    "movement": "what moves inside the shot",
    "transition_in": {"type": "hard cut|dissolve|slide|zoom|pop|mask|other", "frames": int, "detail": str},
    "text_on_screen": str,
    "sounds": [{"t": number, "type": "whoosh|click|pop|ding|typing|riser|impact|notification|other", "cause": str}]}
 ],
 "counts": {"shots": int, "transitions": int, "sounds": int, "cuts_per_second": number},
 "ending": {"t_start": number, "call_to_action": str, "on_screen": str},
 "patterns": ["rules the editor repeats"]
}
Times in seconds with 2 decimals. If you are not sure of something, say so in the field. Do not invent."""

REV = """You do quality control for a reels editor. Watch this WHOLE video, picture and sound, frame by frame.
If a person speaks on camera, they must stay STILL, at the same height, with no zoom, and nothing may cover them.
Find ALL the problems, with their exact time:
- flash: one or two frames that light up, go dark or change background
- black_frame / white_frame
- frozen_face: the face stops while the voice goes on
- take_jump: the head or body jumps between frames
- person_moves_or_zooms
- covered: something on top of the face, eyes or hair
- sound_over_voice: an effect or the music hides the voice
- cut_word: a word starts or ends cut off
- silence: a silent gap over 0.35 s
- subtitle_without_voice, or subtitle_different from the voice
- ghost_text: two texts mixed in a dissolve
- unreadable_text, empty_screen, spelling
- glitch: anything that looks broken
- ending: it goes on after the last word, or cuts the last letter
Return ONLY JSON:
{"duration_s": number,
 "verdict": "CLEAN|FIX",
 "problems": [{"t": number, "t_end": number, "type": str, "severity": "high|medium|low", "detail": str, "fix": str}],
 "transcript": [{"t": number, "text": str}],
 "good": ["what works well"]}
Times in seconds with 2 decimals. Report only what you really see or hear. Do not invent."""

NO_CREDIT = "Gemini says this key has no credit left. Use another key or check billing in Google AI Studio."


def key():
    for env in (pathlib.Path.cwd() / ".env", config.ROOT / ".env"):
        if env.exists():
            for l in env.read_text(encoding="utf-8").splitlines():
                if "=" in l and not l.lstrip().startswith("#"):
                    k, v = l.split("=", 1)
                    if v.strip():
                        os.environ.setdefault(k.strip(), v.strip())
    return os.environ.get("GEMINI_API_KEY") or sys.exit("GEMINI_API_KEY is missing. Set it as an environment variable or in .env")


def no_credit(s):
    return "402" in s or "prepayment" in s.lower() or "credits are depleted" in s.lower()


def stop(e):
    sys.exit(NO_CREDIT if no_credit(str(e)) else f"Gemini failed: {str(e)[:400]}")


def upload(c, path):
    try:
        f = c.files.upload(file=str(path))
        t0 = time.time()
        while f.state and f.state.name == "PROCESSING":
            if time.time() - t0 > 600:
                sys.exit("Gemini took too long to process the video")
            time.sleep(3)
            f = c.files.get(name=f.name)
    except Exception as e:
        stop(e)
    if f.state and f.state.name == "FAILED":
        sys.exit("Gemini could not process the video")
    return f


def ask(c, f, prompt, fps, model):
    from google.genai import types
    video = types.Part(file_data=types.FileData(file_uri=f.uri, mime_type=f.mime_type), video_metadata=types.VideoMetadata(fps=fps))
    cfg = types.GenerateContentConfig(response_mime_type="application/json", temperature=.2)
    last = None
    for m in [model] if model else MODELS:
        for attempt in range(3):
            try:
                r = c.models.generate_content(model=m, contents=[video, prompt], config=cfg)
                txt = r.text or ""
                data = json.loads(txt[txt.find("{"):txt.rfind("}") + 1])
                data["_gemini"] = {"model": m, "fps": fps, "tokens_in": getattr(r.usage_metadata, "prompt_token_count", None)}
                return data
            except Exception as e:
                last, s = e, str(e)
                if no_credit(s):
                    stop(e)
                limit = "429" in s or "RESOURCE_EXHAUSTED" in s
                if attempt < 2 and (limit or isinstance(e, json.JSONDecodeError) or "500" in s or "503" in s or "UNAVAILABLE" in s):
                    time.sleep(20 * (attempt + 1) if limit else 5)
                    continue
                break
    stop(last)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["ref", "rev", "models"])
    ap.add_argument("video", nargs="?")
    ap.add_argument("--fps", type=float, help="frames per second Gemini looks at (ref 5, rev 8)")
    ap.add_argument("--script", help="script.json, to compare what is said (rev)")
    ap.add_argument("--model")
    ap.add_argument("--out")
    a = ap.parse_args()
    v = pathlib.Path(a.video or "")
    if a.mode != "models" and not v.is_file():
        sys.exit(f"Video not found: {a.video}")
    k = key()
    try:
        from google import genai
    except ImportError:
        sys.exit("Install it first: pip install google-genai")
    c = genai.Client(api_key=k)
    if a.mode == "models":
        try:
            names = {m.name.split("/")[-1] for m in c.models.list()}
        except Exception as e:
            stop(e)
        return print("uses:", next((m for m in MODELS if m in names), "none of the known models, pass --model"))
    prompt = REF if a.mode == "ref" else REV
    if a.mode == "rev" and a.script:
        g = json.loads(pathlib.Path(a.script).read_text(encoding="utf-8"))
        prompt += "\nWhat must be said, in order (compare word by word):\n" + "\n".join(s["say"] for s in g["scenes"])
    print(f"Uploading {v.name} to Gemini...", file=sys.stderr)
    f = upload(c, v)
    try:
        data = ask(c, f, prompt, a.fps or (5 if a.mode == "ref" else 8), a.model)
    finally:
        try:
            c.files.delete(name=f.name)
        except Exception:
            print("Could not delete the uploaded video. Google removes it on its own after a while.", file=sys.stderr)
    out = pathlib.Path(a.out) if a.out else v.with_name(f"{v.stem}.gemini-{a.mode}.json")
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"READY {out}  model {data['_gemini']['model']}")
    if a.mode == "rev":
        print(f"verdict: {data.get('verdict')}")
        for p in data.get("problems", []):
            print(f"  {p.get('t')} s [{p.get('severity')}] {p.get('type')}: {p.get('detail')}")
    else:
        print("counts:", json.dumps(data.get("counts", {})))


if __name__ == "__main__":
    main()
