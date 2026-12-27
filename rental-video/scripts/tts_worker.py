"""Run with the VieNeu venv python. Arg: a JSON file [{text, voice, out}]."""
import json
import sys

jobs = json.load(open(sys.argv[1], encoding="utf-8"))
from vieneu import Vieneu  # noqa: E402

tts = Vieneu()
for j in jobs:
    tts.save(tts.infer(j["text"], voice=j["voice"], temperature=j.get("temperature", 0.8)), j["out"])
    print("ok", j["out"], flush=True)
