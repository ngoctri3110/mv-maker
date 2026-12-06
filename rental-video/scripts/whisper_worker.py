"""Run with a python that has faster-whisper. Args: wav files. Prints one JSON line per file."""
import json
import sys

from faster_whisper import WhisperModel

m = WhisperModel("large-v3", device="cpu", compute_type="int8")
for f in sys.argv[1:]:
    segs, _ = m.transcribe(f, language="vi", beam_size=3)
    print(json.dumps({"file": f, "text": " ".join(s.text.strip() for s in segs)}, ensure_ascii=False), flush=True)
