"""Opt-in VieNeu narration. All timing derives from decoded samples, including scene pauses."""
from __future__ import annotations

import filecmp
import hashlib
import json
import math
import re
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import yaml

import runtime

WORKER = Path(__file__).with_name("vieneu_worker.py")
RATE = 48000
DEFAULT_GAP = .30
DEFAULT_VOICE = "H\u1ea3i \u0110\u0103ng"


def interpreter(explicit=None):
    cfg = runtime.RUNTIME_JSON
    selected = explicit or os.environ.get("VIENEU_PY")
    if not selected and cfg.exists():
        selected = json.loads(cfg.read_text(encoding="utf-8")).get("vieneu_python")
    if not selected:
        shared = runtime.shared_resources().get("vieneu_python")
        if shared and Path(shared).is_file():
            selected = shared
    # Keep the venv interpreter path intact, even on systems where python is a symlink.
    path = Path(selected or sys.executable).expanduser().absolute()
    if not path.is_file():
        raise ValueError(f"VieNeu Python not found: {path}. Set VIENEU_PY or --tts-python.")
    return path


def execute(python, jobs):
    with tempfile.TemporaryDirectory(prefix="mv-voice-") as folder:
        request = Path(folder) / "request.json"
        request.write_text(json.dumps({"jobs": jobs}, ensure_ascii=False), encoding="utf-8")
        proc = subprocess.run([str(python), "-I", "-X", "utf8", str(WORKER), str(request)],
                              cwd=folder, stderr=subprocess.PIPE, encoding="utf-8", errors="replace")
        if proc.returncode:
            raise RuntimeError(f"VieNeu failed in {python}: {proc.stderr[-1600:]}")


def voices(a):
    python = interpreter(a.tts_python)
    execute(python, [])
    if a.remember:
        cfg = runtime.RUNTIME_JSON
        values = json.loads(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
        values["vieneu_python"] = str(python)
        cfg.write_text(json.dumps(values, indent=1), encoding="utf-8")
        print(f"[mv] saved the VieNeu interpreter in {cfg.name} for this skill")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:24]


def wav_size(path):
    try:
        with wave.open(str(path), "rb") as f:
            if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1, 2, RATE):
                return 0
            n = f.getnframes()
            if n < RATE // 20:
                return 0
            f.setpos(n-1)
            return n if len(f.readframes(1)) == 2 else 0
    except (EOFError, OSError, wave.Error):
        return 0


def clips(folder, python, units, force):
    """One model load per batch of new text/voice pairs. Cache only complete, normalized WAVs."""
    folder.mkdir(parents=True, exist_ok=True)
    identity = (str(python), python.stat().st_mtime_ns, hashlib.sha256(WORKER.read_bytes()).hexdigest())
    paths = [folder / (digest([identity, u["voice"], u["text"]]) + ".wav") for u in units]
    pending = {path: unit for path, unit in zip(paths, units) if force or not wav_size(path)}
    print(f"[mv] VieNeu: {len(units)} scenes, {len(pending)} new recordings")
    if pending:
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            batch = [dict(voice=u["voice"], text=u["text"], out=str(Path(tmp) / dst.name))
                     for dst, u in pending.items()]
            execute(python, batch)
            for dst, job in zip(pending, batch):
                pcm = Path(tmp) / ("pcm-" + dst.name)
                proc = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "wav", "-i", job["out"],
                                       "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le", str(pcm)])
                if proc.returncode or not wav_size(pcm):
                    raise RuntimeError("VieNeu returned an empty or invalid recording")
                pcm.replace(dst)
    return paths


def caption_limit(sb):
    """Characters that fit one burnt-in subtitle line."""
    w, _, h = str(sb.get("format", "9:16")).partition(":")
    return 54 if float(w) > float(h or 1) else 30


def pieces(text, limit):
    """Caption-sized pieces: break after punctuation first, then in the middle of a phrase that is still too long."""
    out = []
    for phrase in re.findall(r"[^.,;:!?\u2026]+[.,;:!?\u2026]*[\"'\u201d\u2019)]*", " ".join(text.split())):
        words = phrase.split()
        if not words:
            continue
        rows = max(1, math.ceil(len(" ".join(words)) / limit))
        while True:  # equal rows read better than one full row and a leftover word
            size, chunk, chunks = len(" ".join(words)) / rows, [], []
            for word in words:
                if chunk and (len(" ".join([*chunk, word])) > limit or
                              len(chunks) < rows - 1 and len(" ".join(chunk)) + len(word) / 2 > size):
                    chunks.append(" ".join(chunk))
                    chunk = []
                chunk.append(word)
            chunks.append(" ".join(chunk))
            if len(chunks) <= rows or rows >= len(words):
                break
            rows += 1
        for piece in chunks:
            # short neighbours of one sentence share a line
            if out and out[-1][-1] not in ".!?\u2026" and len(out[-1]) + 1 + len(piece) <= limit:
                out[-1] += " " + piece
            else:
                out.append(piece)
    return out


def caption_lines(line, limit, recording=None):
    """One timed line per caption. With a recording the breaks follow the voice, otherwise the text length."""
    import cast
    rows, length = pieces(line["text"], limit), line["end"] - line["start"]
    counts = [len(cast._words(r)) for r in rows]
    if len(rows) < 2 or not all(counts):
        return [line]
    heard = cast.voice_track(recording, 0, length, 50, math.ceil(length * 50)) if recording else []
    times = cast.word_times([dict(text=line["text"], start=0, end=length)], 0, length, heard, 50)
    if len(times) != sum(counts):
        return [line]
    starts, n = [], 0
    for c in counts:
        starts.append(times[n][1])
        n += c
    starts[0] = 0
    if any(b - a < .2 for a, b in zip(starts, starts[1:])):
        return [line]
    marks = [round(line["start"] + s, 3) for s in starts] + [line["end"]]
    return [dict(text=r, start=a, end=b) for r, a, b in zip(rows, marks, marks[1:])]


def units_for(sb, voice):
    default = voice or sb.get("voice") or DEFAULT_VOICE
    units = []
    for i, shot in enumerate(sb.get("shots") or []):
        if not isinstance(shot, dict):
            raise ValueError(f"shot {i+1} must be a mapping")
        line = shot.get("tts")
        speaker = voice or shot.get("voice") or default
        if not isinstance(line, str) or not line.strip():
            raise ValueError(f"shot {i+1} needs nonempty tts text")
        if not isinstance(speaker, str) or not speaker.strip():
            raise ValueError(f"shot {i+1} needs a VieNeu voice name")
        units.append(dict(id=str(shot.get("tts_id") or shot.get("id") or f"S{i+1:02d}"),
                          voice=speaker.strip(), text=line.strip()))
    if not units or len({u["id"] for u in units}) != len(units):
        raise ValueError("narration needs scenes with unique IDs")
    return units


def synthesize(root, sb, *, voice=None, gap=None, python=None, force=False):
    """Write a self-contained mix and timing metadata, then update the in-memory storyboard."""
    gap = sb.get("tts_gap", DEFAULT_GAP) if gap is None else gap
    if not isinstance(gap, (int, float)) or isinstance(gap, bool):
        raise ValueError("tts_gap must be a number")
    gap = float(gap)
    if not math.isfinite(gap) or not 0 <= gap <= 10:
        raise ValueError("--gap must be between 0 and 10 seconds")
    fps = sb.get("fps", 30)
    if type(fps) is not int or not 1 <= fps <= 240:
        raise ValueError("invalid storyboard fps")
    units = units_for(sb, voice)
    folder = root / "audio" / "vieneu"
    paths = clips(folder / "parts", interpreter(python), units, force)
    # Snap each boundary up to a shared final/proxy frame. Avoid per-shot rounding drift.
    tick = RATE // math.gcd(fps, 24)
    clock, lines, scenes = 0, [], []
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        work = Path(tmp)
        with wave.open(str(work / "narration.wav"), "wb") as output:
            output.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            for unit, path, shot in zip(units, paths, sb["shots"]):
                with wave.open(str(path), "rb") as part:
                    n = part.getnframes()
                    while block := part.readframes(RATE):
                        output.writeframesraw(block)
                span = math.ceil((n + round(gap * RATE)) / tick) * tick
                output.writeframesraw(bytes(2 * (span - n)))
                start, end = round(clock / RATE, 6), round((clock + span) / RATE, 6)
                shot.update(start=start, end=end)
                line = dict(text=unit["text"], start=start, end=round((clock+n) / RATE, 6))
                lines += caption_lines(line, caption_limit(sb), path) if sb.get("caption_split") else [line]
                scenes.append(dict(**unit, audio=path.relative_to(root).as_posix(), start=start,
                                   seconds=round(end - start, 6), speech_seconds=round(n / RATE, 6)))
                clock += span
        timing = dict(voice=voice or sb.get("voice") or DEFAULT_VOICE, duration=round(clock / RATE, 6), scenes=scenes)
        (work / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
        (work / "lyrics.yaml").write_text(yaml.safe_dump({"lines": lines}, allow_unicode=True, sort_keys=False),
                                          encoding="utf-8")
        # Publish new files under a separate generation so a failed rerun cannot change the active track.
        h = hashlib.sha256()
        for file in sorted(work.iterdir()):
            with file.open("rb") as stream:
                while block := stream.read(1024 * 1024):
                    h.update(block)
        target = folder / h.hexdigest()[:20]
        target.mkdir(exist_ok=True)
        for file in work.iterdir():
            dest = target / file.name
            if not dest.is_file() or not filecmp.cmp(file, dest, shallow=False):
                file.replace(dest)
    sb.update(audio=(target / "narration.wav").relative_to(root).as_posix(),
              lyrics_file=(target / "lyrics.yaml").relative_to(root).as_posix(),
              voice=timing["voice"], tts_gap=gap)
    sb.setdefault("loudness", -14)
    if voice:
        for sh in sb["shots"]:
            sh.pop("voice", None)
    print(f"[mv] {timing['duration']:.3f}s, {sb['audio']} (timing.json and lyrics.yaml alongside)")


def regenerate(a):
    root = Path(a.project).resolve()
    file = root / "storyboard.yaml"
    original = file.read_bytes()
    sb = yaml.safe_load(original)
    if not isinstance(sb, dict):
        raise ValueError("invalid storyboard")
    if sb.get("audio") and not str(sb["audio"]).startswith("audio/vieneu/"):
        raise ValueError("project already uses another soundtrack; use mv explain --tts in a new project")
    if sb.get("song_start") or sb.get("cut_lead") or (root / "analysis.json").exists():
        raise ValueError("use an unshifted project without an existing beat analysis for speech retiming")
    synthesize(root, sb, voice=a.voice, gap=a.gap, python=a.tts_python, force=a.force)
    if sb == yaml.safe_load(original):
        return
    updated = yaml.safe_dump(sb, allow_unicode=True, sort_keys=False).encode("utf-8")
    if file.read_bytes() != original:
        raise RuntimeError("storyboard changed during synthesis; left it untouched")
    if updated != original:
        backup = root / "build" / "narration-backups"
        backup.mkdir(parents=True, exist_ok=True)
        saved = backup / (hashlib.sha256(original).hexdigest()[:20] + ".yaml")
        saved.write_bytes(original)
        with tempfile.TemporaryDirectory(dir=root) as folder:
            staged = Path(folder) / file.name
            staged.write_bytes(updated)
            staged.replace(file)
        print(f"[mv] updated storyboard; previous YAML: {saved}")
    print("[mv] review the retimed storyboard before rendering again")
