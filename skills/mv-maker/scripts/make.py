"""mv make: one script in, one checked preview out. Run it again after an edit and only the changed parts are redone.

    check the script -> record -> storyboard -> preview + sheet + captions + sound check      mv make <project> <script>
    render the approved preview in full quality                                               mv make <project> --final
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import tempfile
import time
from types import SimpleNamespace

import yaml

import explain
import motion
import tech_night

DEFAULTS = {"voice", "lang", "aspect", "style", "react", "palette", "host", "captions", "music", "music_volume", "sfx",
            "bpm", "tts_gap"}
RECORD = "make.json"
CHECK_FPS = 8


def channel_defaults(folder):
    """channel.yaml: what every script of the channel shares. A script overrides it."""
    file = Path(folder) / "channel.yaml"
    if not file.is_file():
        return {}
    data = yaml.safe_load(file.read_text(encoding="utf-8-sig")) or {}
    if not isinstance(data, dict) or set(data) - DEFAULTS:
        raise ValueError(f"{file}: allowed fields are {', '.join(sorted(DEFAULTS))}")
    for key in ("host", "music"):
        if isinstance(data.get(key), str):
            data[key] = str((file.parent / data[key]).resolve())
    return data


def problems(config, defaults=None, aspect=None):
    """(errors, notes, estimated seconds). Nothing is recorded: words get the time they usually take."""
    files = {}
    try:
        sb, _, _, _ = explain.convert(config, speech=True, defaults=defaults, aspect=aspect, files=files)
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        return [f"invalid script ({exc})"], [], 0
    except ValueError as exc:
        return [str(exc)], [], 0
    errors, notes, jobs = [], [], []
    width, height = {"16:9": (960, 540), "9:16": (540, 960), "4:5": (540, 676), "1:1": (540, 540)}[sb["format"]]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        tech_night.copy_files(files, root)
        for n, shot in enumerate(sb["shots"], 1):
            opts, text = sb["sources"][shot["layers"][0]["src"]]["motion"], shot.get("tts", "")
            name = f"scene {n}" + (f" ({opts['title']})" if opts.get("title") else "")
            if not text.strip():
                errors.append((n, f"{name}: needs tts, the words to speak"))
                continue
            if opts["style"].startswith("explainer:"):
                continue
            start, end = shot["start"], shot["end"]
            stand_in = SimpleNamespace(root=root, sb={}, song0=0,
                                       lyric_lines=lambda s=start, e=end, t=text: [dict(text=t, start=s, end=e)])
            quiet = SimpleNamespace(at=lambda t, fps: dict(BEAT=0, BASS=0, BEATS=0))
            try:
                job = motion.job_for(stand_in, opts, width, height, CHECK_FPS, end - start, start, quiet)
            except ValueError as exc:
                errors.append((n, f"{name}: {exc}"))
                continue
            if opts["style"] == "tech-night" and opts.get("kind", "title") not in ("title", "number"):
                marks = [e["at"] for e in job["scene"].get("events", [])] + job["scene"].get("cues", [])
                gaps = [b - a for a, b in zip([0, *sorted(marks)], [*sorted(marks), end - start])]
                if max(gaps) > 7:
                    notes.append(f"{name}: about {max(gaps):.0f} s without anything new on screen, add an event")
            jobs.append((n, name, job))
        if jobs:
            for i, message in motion.check([job for *_, job in jobs]):
                errors.append((jobs[i][0], f"{jobs[i][1]}: {message}"))
    hosted = sum("host" in s["motion"] for s in sb["sources"].values())
    if hosted > 2 and hosted > len(sb["shots"]) / 2:
        notes.append(f"the character stands in {hosted} of {len(sb['shots'])} scenes, keep it for the ones that need a person")
    return [text for _, text in sorted(errors)], notes, sb["shots"][-1]["end"]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def record(root):
    file = root / RECORD
    return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}


def fingerprint(script, defaults):
    """The script, the channel's defaults and every picture they name."""
    files = {}
    explain.convert(script, speech=True, defaults=defaults, files=files)
    h = hashlib.sha256(Path(script).read_bytes() + json.dumps(defaults, sort_keys=True).encode())
    for target, source in sorted(files.items()):
        h.update(target.encode() + Path(source).read_bytes())
    return h.hexdigest()


def build(root, script, defaults, a):
    """Write the project, or bring an existing one up to date. Unchanged sentences keep their recording."""
    fresh = not root.exists() or not any(root.iterdir())
    old = {} if fresh else record(root)
    if not fresh and not old:
        raise ValueError(f"{root} was not made by mv make. Choose a new folder")
    board = root / "storyboard.yaml"
    if old and digest(board) != old["storyboard"]:
        if not a.replace:
            raise ValueError("storyboard.yaml was edited by hand after the last mv make. Go on with mv render, or add "
                             "--replace to rebuild it from the script (the edited file is kept in build/make-backups)")
        backup = root / "build" / "make-backups"
        backup.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(board, backup / (digest(board)[:16] + ".yaml"))
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        new = Path(tmp) / root.name
        explain.create(argparse.Namespace(
            project=new, config=script, timing=None, audio=None, audio_dir=None, beats=None, lyrics=None, style=None,
            format=a.format, tts=True, voice=a.voice, gap=None, tts_python=a.tts_python, defaults=defaults,
            reuse=None if fresh else root / "audio" / "vieneu" / "parts"))
        root.mkdir(exist_ok=True)
        for source in sorted(p for p in new.rglob("*") if p.is_file()):
            target = root / source.relative_to(new)
            target.parent.mkdir(parents=True, exist_ok=True)
            source.replace(target)
    for name in ("audio", "sources", "refs"):
        (root / name).mkdir(exist_ok=True)
    current = Path(yaml.safe_load(board.read_text(encoding="utf-8"))["audio"]).parent.name
    for folder in (root / "audio" / "vieneu").iterdir():       # earlier mixes of this narration
        if folder.is_dir() and re.fullmatch("[0-9a-f]{20}", folder.name) and folder.name != current:
            shutil.rmtree(folder)


def run(a, steps):
    """`steps` holds the commands of mv.py: review, render, proof, beats, srt, qa."""
    root = Path(a.project).resolve()
    known = record(root)
    script = Path(a.config or known.get("script") or "").resolve()
    if not script.is_file():
        raise ValueError("give the script: mv make <project> <script.yaml>")
    folder = getattr(a, "channel_folder", None) or known.get("channel")
    defaults = channel_defaults(folder) if folder else {}
    if a.format is None and known and not a.config:
        a.format = known.get("format")
    clock, times = time.monotonic(), []

    def lap(name):
        nonlocal clock
        now = time.monotonic()
        times.append(f"{name} {now - clock:.0f}s")
        clock = now

    if a.final:
        if known.get("preview") != fingerprint(script, defaults):
            raise ValueError("the script changed after the last preview, or there is none. Run mv make without --final "
                             "and look at it first")
        if digest(root / "storyboard.yaml") != known["storyboard"]:
            print("[mv] note: rendering storyboard.yaml with its edits made by hand")
        for name in ("render", "srt", "qa"):
            steps[name](root, "final")
            lap(name)
        print("[mv] FINAL ready in out/: " + ", ".join(times))
        return
    errors, notes, seconds = problems(script, defaults, a.format)
    lap("check")
    for text in notes:
        print(f"[mv] note: {text}")
    if errors:
        raise ValueError(f"{len(errors)} problem(s) in {script.name}, nothing was recorded:\n  - " + "\n  - ".join(errors))
    print(f"[mv] script OK, about {seconds:.0f} s of video")
    if a.check:
        return
    mark = fingerprint(script, defaults)
    build(root, script, defaults, a)
    known = dict(script=str(script), channel=str(folder) if folder else None, format=a.format,
                 storyboard=digest(root / "storyboard.yaml"))
    write_record(root, known)
    lap("voice")
    for name in ("review", "render", "proof", "beats", "srt", "qa"):
        steps[name](root, "proxy")
        lap(name)
    write_record(root, {**known, "preview": mark})
    print("[mv] PREVIEW ready: " + ", ".join(times))
    print(f"[mv] look at the preview and refs/beats.jpg (a frame per phrase). After approval: mv make \"{root}\" --final")


def write_record(root, data):
    (root / RECORD).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
