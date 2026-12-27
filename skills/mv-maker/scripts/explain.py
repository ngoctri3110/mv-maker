"""Normalize declarative explainer scripts and ytbclaude timelines into regular MV Maker projects."""
from __future__ import annotations

import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

import yaml

import cast
import motion
import soundtrack
import tech_night
import explainer_catalog as catalog


def read(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    if Path(path).suffix.lower() == ".txt":
        return {"title": Path(path).stem, "scenes": [
            {"tts": row.strip()} for row in text.splitlines() if row.strip() and not row.lstrip().startswith("#")]}
    obj = json.loads(text) if Path(path).suffix.lower() == ".json" else yaml.safe_load(text)
    if not isinstance(obj, dict):
        raise ValueError(f"{path}: expected a mapping")
    return obj


def seconds(value):
    if isinstance(value, bool) or not isinstance(value, (str, float, int)):
        raise ValueError(f"expected seconds, got {value!r}")
    n = float(value)
    if not math.isfinite(n) or n < 0:
        raise ValueError(f"invalid time {value!r}")
    return round(n, 6)


def cue(row):
    start, end = seconds(row.get("start", row.get("t0"))), seconds(row.get("end", row.get("t1")))
    if end <= start:
        raise ValueError("caption end must follow start")
    line = dict(text=str(row["text"]), start=start, end=end)
    words = row.get("words") or []
    spans = []
    for i, w in enumerate(words):
        if isinstance(w, dict):
            a = seconds(w.get("t0", w.get("t")))
            b = seconds(w.get("t1", words[i+1].get("t", end) if i+1 < len(words) else end))
            word = w["w"]
        else:
            word, a, b = w
            a, b = seconds(a), seconds(b)
        if min(b, end) > max(a, start):
            spans.append([str(word), max(a, start), min(b, end)])
    if spans:
        line["words"] = spans
    return line


def timed_story(data, timing):
    """Story s=[i] or [first,last] references zero-based narration sentences, inclusive."""
    sentences = timing["sentences"]
    lines = [cue(s) for s in sentences]
    shots = data.get("shots") or [{"s": [i]} for i in range(len(lines))]
    rows = []
    heading = ""
    for shot in shots:
        if shot.get("kind") == "title" and "s" not in shot:
            heading = str(shot["text"])
            continue
        indexes = shot["s"]
        if not isinstance(indexes, list) or not indexes or not all(type(i) is int and 0 <= i < len(lines) for i in indexes):
            raise ValueError("shot.s must reference valid sentence indexes")
        first, last = indexes[0], indexes[-1]
        if first > last:
            raise ValueError("reversed shot.s range")
        labels = [str(v.get("label") or v.get("text")) for k in ("labels", "icons") for v in shot.get(k, [])
                  if isinstance(v, dict) and (v.get("label") or v.get("text"))]
        title = shot.get("tag") or (labels[0] if labels else lines[first]["text"])
        opts = {"title": str(title), "style": "paper-story" if data.get("shots") else "swiss-grid",
                "kicker": heading}
        heading = ""
        if len(labels) >= 2:
            opts.update(style="system-flow", items=labels[:6], title=shot.get("tag") or lines[first]["text"])
        rows.append(dict(**opts, start=lines[first]["start"] if rows else 0,
                         intent=" ".join(l["text"] for l in lines[first:last+1])))
    if heading:
        raise ValueError("untimed title must be followed by a timed shot")
    duration = seconds(timing.get("duration", lines[-1]["end"]))
    for i, row in enumerate(rows):
        row["seconds"] = (rows[i+1]["start"] if i+1 < len(rows) else duration) - row["start"]
    return rows, lines


def film(data, beats):
    duration = seconds(data["duration"])
    times = beats.get("beats") or []
    sections = beats.get("sections") or [{"name": data.get("title", "Film"), "beat": 0}]
    rows = []
    for i, s in enumerate(sections):
        at = int(s["beat"])
        if at < 0 or (i and at >= len(times)):
            raise ValueError("film section outside beat grid")
        start = 0 if not i else seconds(times[at])
        if start >= duration:
            break
        if rows:
            rows[-1]["seconds"] = start - rows[-1]["start"]
        rows.append(dict(start=start, seconds=duration-start, title=str(data.get("title") or s["name"]),
                         kicker=s["name"], style="neural-3d"))
    return rows


def listing(data):
    """A schematic sequence only. Never infer geography, durations of trips or prices."""
    place = data["place"]
    stops = [p.get("chip") or p.get("label") for p in place.get("pois", [])]
    rows = []
    for section in data["sections"]:
        narration = " ".join(str(l.get("tts") or l.get("text", "")) for l in section.get("lines", []))
        row = dict(style="swiss-grid", title=section.get("title") or place.get("pinLabel"),
                   kicker=section.get("kicker", ""), tts=narration)
        if section["kind"] in ("area", "city", "map", "location"):
            row.update(style="city-route", items=[p for p in stops if p][:4], detail=place.get("areaName", ""))
        rows.append(row)
    return rows


def sound(data, base, files):
    """music: true (made to follow the scenes) or a file, sfx: true, music_volume in dB, bpm."""
    cfg = dict(music=data.get("music", False), sfx=data.get("sfx", False))
    if isinstance(cfg["music"], str):
        file = base / cfg["music"]
        if not file.is_file():
            raise ValueError(f"music file not found: {file}")
        cfg["music"] = "audio/music" + file.suffix.lower()
        files[cfg["music"]] = file
    if "music_volume" in data:
        cfg["volume"] = data["music_volume"]
    if "bpm" in data:
        cfg["bpm"] = data["bpm"]
    return soundtrack.validate(cfg)


def key_of(row):
    return row.get("kind", "tech-night")


def narration_lines(line, sb):
    import narration
    return narration.caption_lines(line, narration.caption_limit(sb))


def convert(config, *, timing=None, beats=None, lyrics=None, style=None, aspect=None, speech=False, collection=None, files=None,
            defaults=None):
    data = {**(defaults or {}), **read(config)}
    files = {} if files is None else files  # pictures to copy into the project
    def companion(path, name, detect):
        file = Path(path) if path else Path(config).with_name(name)
        return read(file) if path or (detect and file.is_file()) else {}

    is_film = "duration" in data and "formats" in data and "scenes" not in data
    if speech and is_film:
        raise ValueError("use a spoken script for --tts; film.json describes a music reel")
    beats = companion(beats, "beats.json", is_film)
    lyrics = companion(lyrics, "lyrics.json", is_film)
    timing = companion(timing, "timing.json", "shots" in data or (not speech and Path(config).name == "script.json"))
    fmt = aspect or (data["formats"][0].replace("x", ":") if is_film else data.get("aspect", "16:9"))
    if fmt not in ("16:9", "9:16", "4:5", "1:1"):
        raise ValueError("unsupported aspect")
    lines, estimated = [], False
    if "shots" in data or "sentences" in data:
        if "sentences" not in (timing or data):
            raise ValueError("story.json requires timing.json with sentences")
        rows, lines = timed_story(data, timing or data)
    elif is_film:
        rows = film(data, beats)
    elif "place" in data and "sections" in data:
        rows = listing(data)
    else:
        rows = data.get("scenes")
        if timing:
            durations = {s["id"]: s["seconds"] for s in timing.get("scenes", [])}
            if (not durations or len(durations) != len(rows) or len(durations) != len(timing["scenes"])
                    or set(durations) != {s["id"] for s in rows}):
                raise ValueError("script and timing scene IDs must match uniquely")
            rows = [{**s, "seconds": durations[s["id"]]} for s in rows]
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected scenes, timed sentences, a 2D story, a listing or a film")
    title = str(data.get("title") or data.get("place", {}).get("pinLabel") or Path(config).stem)
    sb = dict(title=title, format=fmt, fps=30, fade_out=0.25, lyric_style="none", sources={}, shots=[])
    if data.get("lang"):
        sb["lang"] = str(data["lang"])
    if data.get("captions"):
        sb.update(caption_split=True, lyric_style="subtitle")
    if data.get("voice"):
        sb["voice"] = data["voice"]
    if "tts_gap" in data:
        sb["tts_gap"] = data["tts_gap"]
    if data.get("music") or data.get("sfx"):
        sb["soundtrack"] = sound(data, Path(config).parent, files)
    clock = 0.
    previous, memory = None, {}
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError("scene must be a mapping")
        text = str(row.get("display") or row.get("text") or row.get("tts") or "")
        narration = str(row.get("tts") or row.get("intent") or text)
        dur = row.get("seconds", row.get("duration"))
        if dur is None:
            estimated = True
            dur = max(2, len(narration.split()) / 3)
        end = round(clock + seconds(dur), 6)
        if end-clock < .05:
            raise ValueError(f"scene {i+1}: duration must be at least 0.05s")
        opts = {k: row[k] for k in ("items", "palette", "values", "react", "lyrics", "detail", "kicker", "cues") if k in row}
        opts["title"] = str(row.get("title") or text or title)
        named = style or row.get("style") or data.get("style")
        if named == "story-cast":
            # Dialogue: the cast and set may be shared by the whole script, and each speaker brings a voice.
            opts["title"] = str(row.get("title") or "")
            opts.update({k: row.get(k, data.get(k)) for k in cast.FIELDS if k in row or k in data})
            speaker = next((c for c in opts.get("cast") or [] if isinstance(c, dict) and c.get("name") == row.get("speaker")), {})
            if speaker.get("voice"):
                row = {"voice": speaker["voice"], **row}
        if named == "tech-night":
            try:
                opts.update(tech_night.import_scene(row, data, Path(config).parent, files, memory))
            except ValueError as exc:
                raise ValueError(f"scene {i+1} ({row.get('title', key_of(row))}): {exc}") from exc
        native = row.get("mode") == "original" or any(k in row for k in ("prediction", "replace", "payload"))
        if not native and named not in ("story-cast", "tech-night") and not row.get("title") and len(text) > 85:
            # Distribute long display copy across both text bands, keeping the full narration in SRT.
            words = text.split()
            if len(words) > 1 and not opts.get("detail"):
                n = max(1, round(len(words) * .6))
                opts["title"], opts["detail"] = " ".join(words[:n]), " ".join(words[n:])
        group = collection or row.get("collection") or data.get("collection")
        default = "explainer:auto" if group else ("system-flow" if opts.get("items") else "swiss-grid")
        key = style or row.get("style") or data.get("style") or default
        if isinstance(key, str) and key in motion.ALIASES:
            print(f"[mv] WARN scene {i+1}: {key} selects local {motion.ALIASES[key]}. "
                  f"Use explainer:{key} for the original template.")
        if key == "explainer:auto":
            topic = " ".join([opts["title"], narration, str(row.get("detail", "")), str(row.get("topic", ""))])
            key = catalog.rank(topic, group, previous)[0]
            previous = key
        opts["style"] = key
        if str(key).startswith(catalog.PREFIX):
            opts.update({k: row[k] for k in catalog.CONTROLS if k in row})
        elif catalog.CONTROLS.intersection(row):
            raise ValueError(f"scene {i+1}: {key} is local. Use an explainer:<id> for "
                             + ", ".join(sorted(catalog.CONTROLS.intersection(row))))
        elif style and style not in ("metric-poster", "tech-night"):
            opts.pop("values", None)
        if key not in ("story-diorama", "story-cast", "tech-night") and style:
            opts.pop("cues", None)
        if lyrics and is_film:
            opts.setdefault("lyrics", True)
        if "palette" in data:
            opts.setdefault("palette", data["palette"])
        if "react" in data:
            opts.setdefault("react", data["react"])
        sid = f"M{i+1:03d}"
        try:
            sb["sources"][sid] = {"motion": motion.normalize(opts)}
        except ValueError as exc:
            raise ValueError(f"scene {i+1} ({key}): {exc}") from exc
        shot = dict(id=sid, start=clock, end=end, layers=[dict(src=sid)])
        if narration or row.get("title"):
            shot["tts"] = narration or str(row["title"])
        if row.get("voice"):
            shot["voice"] = row["voice"]
        if "id" in row:
            shot["tts_id"] = str(row["id"])
        if row.get("transition"):
            shot["transition"] = row["transition"]
        if narration:
            shot["intent"] = narration
            if "shots" not in data and "sentences" not in data:
                line = dict(text=narration, start=clock, end=end)
                lines += narration_lines(line, sb) if sb.get("caption_split") else [line]
        if named in ("story-cast", "tech-night") and not sb["shots"]:
            shot["fade_in"] = False  # open on the picture, not on black
        sb["shots"].append(shot)
        clock = end
    if lyrics:
        lines = [cue(l) for l in lyrics["lines"]]
    if lines:
        sb["lyrics_file"] = "lyrics.yaml"
    elif not speech and any(s["motion"].get("lyrics") for s in sb["sources"].values()):
        raise ValueError("lyrics: true needs timed text")
    analysis = {}
    if beats:
        grid = [round(float(b), 6) for b in beats["beats"]]
        down = [round(float(b), 6) for b in beats.get("downbeats", [])]
        for seq in (grid, down):
            if any(not math.isfinite(t) for t in seq) or any(x >= y for x, y in zip(seq, seq[1:])):
                raise ValueError("beat times must be finite and increasing")
        analysis = dict(duration=clock, tempo_bpm=seconds(beats.get("bpm", 0)), beats=grid, downbeats_guess=down)
    return sb, lines, analysis, estimated


def assemble_voice(config, timing, directory, shots, destination):
    """Concatenate explicitly enabled local narration, padding/trimming to each scene's own clock."""
    base = Path(directory).resolve(strict=True)
    rows = read(config)["scenes"]
    track = read(timing) if timing else read(config)
    by_id = {s["id"]: s for s in track["scenes"]}
    if len(by_id) != len(rows) or len(rows) != len(shots):
        raise ValueError("each scene needs a unique ID and a corresponding audio entry")
    rate = 48000
    with wave.open(str(destination), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        for row, shot in zip(rows, shots):
            rel = Path(by_id[row["id"]]["audio"])
            path = (base / rel).resolve()
            if rel.is_absolute() or not path.is_relative_to(base) or path.suffix.lower() != ".wav" or not path.is_file():
                raise ValueError(f"expected a relative WAV inside --audio-dir for scene {row['id']}")
            size = 2 * (round(shot["end"] * rate) - round(shot["start"] * rate))
            # Restrict decoding to WAV. Never let a pasted playlist trigger network or file reads.
            decoded = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "wav", "-i", str(path),
                                      "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                                     stdout=subprocess.PIPE)
            if decoded.returncode or not decoded.stdout:
                raise ValueError(f"could not decode narration for scene {row['id']}")
            if len(decoded.stdout) > size + rate // 5:
                print(f"[mv] WARN: trimming narration for {row['id']} to fit the timeline")
            output.writeframes(decoded.stdout[:size].ljust(size, b"\0"))


def create(a):
    root = Path(a.project).resolve()
    use_tts = getattr(a, "tts", False)
    if not use_tts and any(getattr(a, key, None) is not None for key in ("voice", "gap", "tts_python")):
        raise ValueError("use --tts to enable VieNeu speech options")
    if use_tts and (a.lyrics or a.beats):
        raise ValueError("VieNeu sets a new timeline; omit --lyrics and --beats")
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise ValueError(f"choose an empty project directory: {root}")
    files = {}
    try:
        sb, lines, analysis, estimated = convert(a.config, timing=a.timing, beats=a.beats, lyrics=a.lyrics,
                                                  style=a.style, aspect=a.format, speech=use_tts,
                                                  collection=getattr(a, "collection", None), files=files,
                                                  defaults=getattr(a, "defaults", None))
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise ValueError(f"invalid explainer input ({exc}); see reference/motion.md") from exc
    if getattr(a, "check", False):
        print(f"[mv] {sb['format']} | {len(sb['shots'])} scenes | {sb['shots'][-1]['end']:.2f}s"
              + (" (estimated)" if estimated or use_tts else ""))
        for sid, src in list(sb["sources"].items())[:12]:
            opts = src["motion"]
            print(f"{sid} {opts['style']} {opts.get('mode', 'local')} "
                  f"source={opts.get('source_range', 'full')}")
        if len(sb["shots"]) > 12:
            print(f"... {len(sb['shots']) - 12} more scenes validated")
        print("[mv] Plan only. Audio, browser and rendered frames have not been checked.")
        return
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        stage = Path(tmp)
        for name in ("audio", "sources", "refs"):
            (stage / name).mkdir()
        tech_night.copy_files(files, stage)
        if use_tts:
            import narration
            reuse = getattr(a, "reuse", None)
            if reuse and Path(reuse).is_dir():
                shutil.copytree(reuse, stage / "audio" / "vieneu" / "parts")
            narration.synthesize(stage, sb, voice=a.voice, gap=a.gap, python=a.tts_python)
            lines = []
            estimated = False
        elif a.audio:
            src = Path(a.audio)
            if not src.is_file() or src.suffix.lower() not in (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus"):
                raise ValueError("pass a local audio file with --audio")
            sb["audio"] = "audio/track" + src.suffix.lower()
            shutil.copyfile(src, stage / sb["audio"])
        elif a.audio_dir:
            if estimated:
                raise ValueError("--audio-dir needs explicit scene seconds or --timing")
            sb["audio"] = "audio/narration.wav"
            try:
                timing = a.timing
                sibling = Path(a.config).with_name("timing.json")
                if not timing and Path(a.config).name == "script.json" and sibling.is_file():
                    timing = sibling
                assemble_voice(a.config, timing, a.audio_dir, sb["shots"], stage / sb["audio"])
            except (KeyError, TypeError) as exc:
                raise ValueError("--audio-dir requires scenes with id and audio in the timing file") from exc
        if lines:
            (stage / "lyrics.yaml").write_text(yaml.safe_dump({"lines": lines}, allow_unicode=True, sort_keys=False),
                                                encoding="utf-8")
        if analysis:
            (stage / "analysis.json").write_text(json.dumps(analysis, indent=2), encoding="utf-8")
        (stage / "storyboard.yaml").write_text(yaml.safe_dump(sb, allow_unicode=True, sort_keys=False), encoding="utf-8")
        root.mkdir(exist_ok=True)
        for entry in stage.iterdir():
            entry.rename(root / entry.name)
    print(f"[mv] wrote {root / 'storyboard.yaml'} ({len(sb['shots'])} scenes, {sb['shots'][-1]['end']:.2f}s)")
    for sid, src in sb["sources"].items():
        key = src["motion"]["style"]
        if key.startswith(catalog.PREFIX):
            print(f"[mv] {sid} {key} ({src['motion']['mode']})")
    if estimated:
        print("[mv] timings estimated from narration length; check against the voice track")
    if not sb.get("audio"):
        print("[mv] silent project; supply --audio to import a soundtrack or narration")
    print("[mv] review timing, visuals and text before rendering; external scripts, actors and effects are not imported")
