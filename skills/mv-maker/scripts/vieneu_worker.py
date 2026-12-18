"""Private worker run by the selected VieNeu interpreter, once per synthesis batch."""
import json
from pathlib import Path
import sys


def main():
    try:
        from vieneu import Vieneu
    except ImportError as exc:
        raise SystemExit(f"Cannot load VieNeu in {sys.executable}: {exc}. Set VIENEU_PY to the TTS Python.")
    request = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    engine = Vieneu(mode="v3turbo")
    names = [voice_id for _, voice_id in engine.list_preset_voices()]
    jobs = request["jobs"]
    if not jobs:
        print("\n".join(names))
        return
    for job in jobs:
        if job["voice"] not in names:
            raise SystemExit(f"Unknown preset {job['voice']!r}. Run mv voices for valid names.")
    for i, job in enumerate(jobs):
        print(f"[mv] VieNeu {i+1}/{len(jobs)} - {job['voice']}", flush=True)
        engine.save(engine.infer(job["text"], voice=job["voice"]), job["out"])


if __name__ == "__main__":
    main()
