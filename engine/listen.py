"""Word by word transcript of a recording with faster-whisper, on this computer."""
import subprocess
import numpy as np
from config import CFG


def listen(clip, language=None):
    """Returns [{"w": word, "s": start, "e": end}]."""
    from faster_whisper import WhisperModel
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True)
    model = WhisperModel(CFG["whisper_model"], device="cpu", compute_type="int8")
    seg, _ = model.transcribe(np.frombuffer(r.stdout, np.float32), language=language or CFG["language"], word_timestamps=True, vad_filter=True)
    return [{"w": x.word.strip(), "s": round(x.start, 3), "e": round(x.end, 3)} for s in seg for x in s.words]
