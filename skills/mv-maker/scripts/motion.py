"""Optional browser scenes. Only built-in modules run, storyboard content is JSON data."""
from __future__ import annotations

import base64
import hashlib
import html
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import threading

import yaml

import workspace
import cast
import tech_night
import explainer_catalog as EC

ROOT = Path(__file__).resolve().parents[1] / "motion"
BROWSERS = threading.BoundedSemaphore(2)
STYLES = {
    "kinetic-stomp": ("Music", "Into the beat", "Drop on the downbeat", "F5F035 171925 FF5442 2F57FF"),
    "swiss-grid": ("Typography", "Negative space", "A study in scale", "F2F0E8 17202A EF4129 254CF3"),
    "paper-story": ("2D", "Beyond the ridge", "An illustrated journey", "FFF0D8 172D41 E46743 599E93"),
    "vintage-collage": ("Memories", "Summer journal", "Three frames from home", "F3E3C3 362C38 C35240 527877"),
    "system-flow": ("Technical", "Request lifecycle", "Follow the highlighted stage", "102032 EBF3FB FFAC56 71DCCA"),
    "neural-3d": ("AI", "Inside a network", "A simplified model", "10162A EEF5FF 53DDFF FF906C"),
    "city-route": ("Location", "Across the district", "Schematic route", "F8F2E9 183149 D64530 79AA9C"),
    "metric-poster": ("Data", "Weekly totals", "Example data", "F5F2EA 12293E FA673F 16867B"),
    "story-diorama": ("3D story", "How a light is built", "Each idea lands on the last one", "232452 FFF6E4 FFAE4A 2F9C93"),
    "story-cast": ("Dialogue", "", "", "2E2850 FFF6E4 FFB14E 2F9088"),
    "tech-night": ("Technology", "Where does a request go?", "", "0A1220 FCFAF3 FFCF71 76EBC5"),
}
SAMPLES = {"system-flow": ["Client", "API", "Database"], "neural-3d": ["Input", "Hidden", "Output"],
           "city-route": ["Home", "Station"], "metric-poster": ["Mon", "Tue", "Wed"],
           "story-diorama": ["Stone", "Timber", "Gallery", "Light"]}
ALIASES = {"kinetic-stomp-drums": "kinetic-stomp", "swiss-kinetic": "swiss-grid",
           "teded-editorial-cutout": "paper-story", "schooloflife-vintage-collage": "vintage-collage",
           "kinetic-data-poster": "metric-poster", "llm-transformer-3d": "neural-3d",
           "geopolitics-chokepoint": "city-route"}


def normalize(opts):
    if not isinstance(opts, dict):
        raise ValueError("motion must be a mapping")
    ext = str(opts.get("style", "")).startswith(EC.PREFIX)
    unknown = set(opts) - {"style", "title", "kicker", "detail", "react", "palette", "items", "values", "lyrics", "cues"} - (cast.FIELDS if opts.get("style") == "story-cast" else set()) - (tech_night.FIELDS if opts.get("style") == "tech-night" else set())
    if ext:
        unknown -= EC.CONTROLS
    if unknown:
        raise ValueError(f"unknown motion fields: {unknown}")
    key = str(opts.get("style", ""))
    key = ALIASES.get(key, key)
    if not ext and key not in STYLES:
        raise ValueError(f"unknown motion style {key!r} (mv styles list)")
    cfg = {**opts, "style": key}
    if not all(isinstance(cfg.get(k, ""), str) for k in ("title", "detail", "kicker")):
        raise ValueError("motion title, kicker and detail must be strings")
    if key == "story-cast":
        cast.validate(cfg)
    elif not ext and not cfg.get("title", "").strip() and not cfg.get("lyrics"):
        raise ValueError("supply a motion title or lyrics: true")
    if not isinstance(cfg.get("lyrics", False), bool) or cfg.get("react", "beat") not in ("beat", "bass", "none"):
        raise ValueError("lyrics must be boolean and react must be beat, bass or none")
    items = cfg.get("items", [])
    if not isinstance(items, list) or len(items) > 6 or not all(isinstance(i, str) and i.strip() for i in items):
        raise ValueError("items must be a list of up to six nonempty labels")
    if key in ("system-flow", "metric-poster") and not items:
        raise ValueError(f"{key} needs items")
    if key == "metric-poster" or (key == "tech-night" or ext) and "values" in cfg:
        vals = cfg.get("values")
        if not items or not isinstance(vals, list) or len(vals) != len(items) or not all(
                type(x) in (int, float) and math.isfinite(x) and x >= 0 for x in vals):
            raise ValueError("supply one nonnegative value per item")
    elif "values" in cfg:
        raise ValueError("only metric-poster and tech-night bars accept values")
    if "cues" in cfg:
        cues = cfg["cues"]
        times = [x for x in cues if not isinstance(x, str)] if isinstance(cues, list) else []
        if key not in ("story-diorama", "story-cast", "tech-night") or not items or not isinstance(cues, list) or len(cues) != len(
                items) or not all(cast.is_cue(x) for x in cues) or times != sorted(set(times)):
            raise ValueError('cues: story-diorama, story-cast and tech-night only, one per item in order: seconds into the scene '
                             'or "@words" spoken in it')
    if ext:
        return EC.validate(cfg)
    if key == "tech-night":
        tech_night.validate(cfg)
    palette = cfg.setdefault("palette", ["#" + c for c in STYLES[key][3].split()])
    if not isinstance(palette, list) or len(palette) != 4 or not all(
            isinstance(c, str) and re.fullmatch("#[a-fA-F0-9]{6}", c) for c in palette):
        raise ValueError("motion palette needs four #RRGGBB colors")
    return cfg


def fingerprint():
    files = [ROOT / p for p in ("scenes.js", "stage.js", "diorama.js", "cast.js", "character.js", "tech-night.js", "render.mjs", "explainer.mjs", "vendor/motion.js", "package-lock.json")]
    if EC.INDEX.is_file():
        files.append(EC.INDEX)
    font = ROOT.parent / "fonts" / "BeVietnamPro-ExtraBold.ttf"
    return hashlib.sha256(b"".join(f.read_bytes() for f in files) +
                          (font.read_bytes() if font.is_file() else b"")).hexdigest()


def run(jobs):
    if not shutil.which("node") or not all((ROOT / "node_modules" / dep / "package.json").exists()
                                            for dep in ("three", "playwright-core")):
        raise RuntimeError(f'Install Node 20+ and Chrome/Edge, then npm ci --ignore-scripts --prefix "{ROOT}"')
    with BROWSERS, tempfile.TemporaryDirectory(prefix="mv-motion-") as folder:
        spec = Path(folder) / "frames.json"
        spec.write_text(json.dumps(jobs, ensure_ascii=False, allow_nan=False), encoding="utf-8")
        proc = subprocess.run(["node", str(ROOT / "render.mjs"), str(spec)], capture_output=True,
                              encoding="utf-8", errors="replace")
        if proc.returncode:
            raise RuntimeError(proc.stderr[-2000:])


def key_uses_cast(cfg):
    """Scenes that need the narration: characters, or cues given as spoken words."""
    return cfg["style"] == "story-cast" or tech_night.uses_words(cfg) or any(isinstance(c, str) for c in cfg.get("cues", []))


def resolved(project, opts, full, length, fps):
    """(config with every cue in seconds, mouth track). `full` is where the whole scene starts."""
    cfg = normalize(opts)
    voice, words = [], []
    if key_uses_cast(cfg):
        spoken = [ln for ln in project.lyric_lines() if ln["start"] < full + length and ln["end"] > full]
        stem, mix = project.root / "audio" / "stems" / "vocals.wav", project.sb.get("audio")
        track = stem if stem.is_file() else (project.root / mix).resolve() if mix else None
        cfg, voice = cast.prepare(cfg, spoken, track, project.song0, full, length, fps)
        if tech_night.uses_words(cfg):
            words = cast.spoken_times(spoken, track, project.song0, full, length, fps)
    if cfg["style"] == "tech-night":
        cfg = tech_night.timed(cfg, words, length)
    return cfg, voice


def job_for(project, opts, width, height, fps, duration, start, music, window=None):
    """Everything the browser needs to draw a scene."""
    length = window[1] - window[0] if window else duration
    frames = max(1, math.ceil(duration * fps))
    full = window[0] if window else start
    cfg, voice = resolved(project, opts, full, length, fps)
    first, night = round((start - full) * fps), cfg["style"] == "tech-night"
    voice = voice[first:first + frames]
    if night:       # sound only: changing them must not redraw the picture
        cfg = {k: v for k, v in cfg.items() if k not in ("mood", "reveal")}
    late = [a["at"] for a in cfg.get("acting", []) if a["at"] >= length]
    if late:
        raise ValueError(f"acting: {late[0]}s is after the {length:.2f}s scene ends")
    if cfg.get("cues") and cfg["cues"][-1] >= length:
        raise ValueError(f"cues: {cfg['cues'][-1]}s is after the {length:.2f}s scene ends (retime cues after mv tts)")
    lines = [line for line in project.lyric_lines()
             if line["start"] < start + duration and line["end"] > start] if cfg.get("lyrics") else []
    features = []
    for i in range(frames):
        f = music.at(project.song0 + start + i / fps, fps)
        features.append([round(f[k], 5) for k in ("BEAT", "BASS", "BEATS")])
    job = dict(scene=cfg, lines=lines, start=start, features=features, width=width, height=height, fps=fps, frames=frames)
    if voice:
        job["voice"] = voice
    if night:
        job["images"] = tech_night.pictures(cfg, project.root)
    if window:
        job.update(offset=start-window[0], span=window[1]-window[0])
    return job


def check(jobs):
    """Draw every frame of the jobs without keeping any: [(job number, what is wrong)]."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp).resolve() / "check.json"
        run([{**job, "check": True, "number": i, "out": str(out)} for i, job in enumerate(jobs)])
        return [(e["number"], e["message"]) for e in json.loads(out.read_text(encoding="utf-8"))]


def render(project, opts, directory, width, height, fps, duration, start, music, force, window=None):
    job = job_for(project, opts, width, height, fps, duration, start, music, window)
    key = hashlib.sha256((fingerprint() + json.dumps(job, sort_keys=True)).encode()).hexdigest()[:24]
    directory.mkdir(exist_ok=True, parents=True)
    dest = directory / (key + ".mp4")
    if force or not dest.is_file():
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            out = Path(tmp).resolve() / "scene.mp4"
            run([{**job, "out": str(out)}])
            out.replace(dest)
    return dest


def sample(style):
    kind, title, detail, _ = STYLES[style]
    opts = dict(style=style, title=title, kicker=kind.upper(), detail=detail, items=SAMPLES.get(style, []))
    if style == "metric-poster":
        opts["values"] = [12, 32, 21]
    if style == "story-cast":
        opts.update(kicker="", cast=[dict(name="Linh", look="linh"), dict(name="Robot", look="robot")],
                    acting=[dict(at=.6, who="Linh", mood="thinking", do="think"),
                            dict(at=1.5, who="Robot", mood="happy", do="wave"),
                            dict(at=2.5, who="Linh", mood="laugh", do="cheer")])
    if style == "tech-night":
        opts.update(kind="flow", nodes=[dict(icon="phone", label="App"), dict(icon="cache", label="Cache", color="red"),
                                        dict(icon="database", label="Database")],
                    events=[dict(at=.7, send=[0, 1]), dict(at=1.6, node=1, tag="Not found", tone="gold"),
                            dict(at=1.8, send=[1, 2]), dict(at=2.8, node=2, tag="Found", tone="mint")])
    return normalize(opts)


def recommend(root):
    sb = yaml.safe_load((root / "storyboard.yaml").read_text(encoding="utf-8")) if (root / "storyboard.yaml").exists() else {}
    data = json.loads((root / "analysis.json").read_text(encoding="utf-8")) if (root / "analysis.json").exists() else {}
    if not sb and not data:
        raise ValueError("recommend needs a storyboard or analysis.json")
    style = data.get("style") or {}
    genre = str(sb.get("genre") or next((g["genre"] for g in style.get("genres", [])), "")).lower()
    bpm = float(data.get("tempo_bpm") or 0)
    if genre in ("edm", "hip-hop", "rap", "hiphop") or bpm >= 125:
        return ["kinetic-stomp", "swiss-grid"]
    if genre in ("ballad", "bolero", "acoustic") or 0 < bpm < 95:
        return ["vintage-collage", "paper-story"]
    return ["swiss-grid", "paper-story"] if sb.get("lyrics_file") else ["system-flow", "neural-3d"]


def styles(a):
    external = (getattr(a, "provider", None) == "explainer" or getattr(a, "collection", None)
                or a.action == "inspect" or str(a.target or "").startswith(EC.PREFIX))
    if external:
        import explainer_ui
        return explainer_ui.styles(a)
    if a.action == "list":
        for name, (kind, title, _, _) in STYLES.items():
            print(f"{name:19} {kind:12} {title}")
        return
    if a.action == "recommend":
        if not a.target:
            raise ValueError("mv styles recommend <project>")
        print(", ".join(recommend(Path(a.target))))
        return
    gallery = a.action == "gallery"
    if not gallery and a.target not in STYLES:
        raise ValueError("mv styles preview <style> (mv styles list)")
    default = "index.html" if gallery else f"{a.target}-{a.format.replace(':', 'x')}.mp4"
    out = Path(a.out) if a.out else workspace.location()[0] / "previews" / "local" / default
    if out.suffix.lower() != (".html" if gallery else ".mp4") or out.exists() and not a.force:
        raise ValueError("choose a new output (.html for gallery, .mp4 for preview) or use --force")
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        jobs = []
        for name in STYLES if gallery else [a.target]:
            for aspect in (["16:9", "9:16"] if gallery else [a.format]):
                w, h = (960, 540) if aspect == "16:9" else (540, 960)
                frames = 1 if gallery else 96
                path = Path(tmp).resolve() / (str(len(jobs)) + (".jpg" if gallery else ".mp4"))
                jobs.append(dict(scene=sample(name), start=0, lines=[], fps=24, width=w, height=h, frames=frames,
                                 poster=gallery, features=[[math.exp(-7*(i % 12)/24), 0, i/12] for i in range(frames)],
                                 out=str(path)))
        run(jobs)
        if gallery:
            cards = []
            for i, name in enumerate(STYLES):
                imgs = "".join('<img alt="' + aspect + '" src="data:image/jpeg;base64,' +
                               base64.b64encode(Path(job["out"]).read_bytes()).decode() + '">'
                               for aspect, job in zip(("16:9", "9:16"), jobs[2*i:2*i+2]))
                cards.append(f'<article><div>{imgs}</div><h2>{name}</h2><code>mv styles preview {html.escape(name)}</code></article>')
            out.write_text("""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>MV Maker · Motion gallery</title><style>body{background:#101214;color:#fafafa;margin:5%;font:16px system-ui}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,410px),1fr));gap:48px 32px}
div{display:grid;grid-template-columns:3.16fr 1fr;gap:6px}img{width:100%}code{color:#97dfce}h2{margin:12px 0 4px}
</style><h1>Motion gallery</h1><main>""" + "".join(cards) + "</main>", encoding="utf-8")
        else:
            path.replace(out)
    print(f"[mv] wrote {out.resolve()}")
