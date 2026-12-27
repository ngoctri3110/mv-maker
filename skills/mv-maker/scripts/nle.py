"""mv nle: the edit as a project for a video editor - FCP7 XML (Premiere Pro, DaVinci Resolve), CMX3600 EDL, and a
CapCut desktop draft - so cuts can be fine-tuned by hand instead of only shipping a rendered MP4.

One timeline (IR) is built from the storyboard exactly as mv render times it (cut_lead applied, `in` points minus the
downloaded section's offset, every boundary rounded to a frame - never each duration, so nothing drifts), then each
writer only formats it:
- V1: per shot, the source clip at its in-point when an editor can play it as is (one layer, plain video or still,
  speed 1, no ramp / freeze / parallax / camera move, the window inside the file). Anything else - generated, shader
  or 3D backgrounds, split layouts, speed ramps, Ken Burns - uses the built shot file (build/<mode>/shots, effects
  baked, no lyrics), and with no shot file the slot stays empty with a marker. Shot files carry an xfade tail: they
  are trimmed to the shot.
- A1: the song, from song_start + the first shot.
- Markers: lyric lines, transitions other than a cut (the clips are cut; the editor adds the dissolve), empty slots.
- Lyrics also as SRT next to the project.

Not carried over: fx, grades, lyric styling, mirror / flip, beat pulses, layouts - baked only where a shot file
stands in. Standard library only. CapCut's draft format is not public: the skeleton in reference/capcut_template.json
was taken from CapCut 8.5 and a CapCut update may change it.
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote
from xml.etree import ElementTree as ET

TEMPLATE = Path(__file__).resolve().parents[1] / "reference" / "capcut_template.json"
SIMPLE_LAYOUTS = (None, "", "full", "fit_blur")


@dataclass
class Media:
    path: Path
    kind: str                 # video | image | audio
    seconds: float | None     # None for a still
    width: int = 0
    height: int = 0
    fps: float = 0.0
    audio: bool = False


@dataclass
class Clip:
    start: int                # timeline frames
    end: int
    media: Media
    src_in: int               # frames into the file, at the timeline fps
    shot: str = ""
    rendered: bool = False    # a built shot file stands in for the edit
    reframed: bool = False    # mv crops / blurs it to the format; an editor shows it fitted

    @property
    def frames(self) -> int:
        return self.end - self.start


@dataclass
class Timeline:
    name: str
    fps: int
    width: int
    height: int
    frames: int
    clips: list[Clip] = field(default_factory=list)
    audio: Clip | None = None
    markers: list[tuple[int, str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


# ------------------------------------------------------------------------------------------------- media
_PROBED: dict = {}


def probe(path: Path, image_ext) -> Media:
    path = Path(path).resolve()
    if path in _PROBED:
        return _PROBED[path]
    if path.suffix.lower() in image_ext:
        m = Media(path, "image", None)
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", str(path)], capture_output=True, text=True)
        wh = r.stdout.strip().split(",")
        if len(wh) >= 2 and wh[0].isdigit():
            m.width, m.height = int(wh[0]), int(wh[1])
    else:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,"
                            "r_frame_rate", "-of", "json", str(path)], capture_output=True, text=True)
        d = json.loads(r.stdout or "{}")
        st = d.get("streams") or []
        v = next((s for s in st if s.get("codec_type") == "video"), None)
        m = Media(path, "video" if v else "audio", float((d.get("format") or {}).get("duration") or 0),
                  audio=any(s.get("codec_type") == "audio" for s in st))
        if v:
            m.width, m.height = int(v.get("width") or 0), int(v.get("height") or 0)
            num, _, den = str(v.get("r_frame_rate") or "0/1").partition("/")
            m.fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    _PROBED[path] = m
    return m


# ------------------------------------------------------------------------------------------------- timeline
def build(p, fps: int, width: int, height: int, tsec, parse_transition, image_ext, name: str) -> Timeline:
    """p: a Project with cut_lead already applied. -> Timeline on V1 + song on A1."""
    shots = p.shots
    s0 = tsec(shots[0]["start"])
    fr = lambda t: int(round((tsec(t) - s0) * fps))  # noqa: E731 - boundaries, never durations
    tl = Timeline(name, fps, width, height, fr(shots[-1]["end"]))
    for i, sh in enumerate(shots):
        a, b = fr(sh["start"]), fr(sh["end"])
        if b <= a:
            continue
        clip = _source_clip(p, sh, a, b, fps, width, height, tsec, image_ext)
        if clip is None:
            clip = _shot_file_clip(p, i, sh, a, b, fps, width, height, image_ext)
        if clip is None:
            tl.markers.append((a, f"{sh['id']}: empty - no source an editor can play and no built shot file "
                                  f"(mv render first)"))
            tl.notes.append(f"{sh['id']} left empty")
        else:
            tl.clips.append(clip)
        if i < len(shots) - 1:
            kind, nm, d = parse_transition(sh.get("transition", "cut"))
            if kind != "cut":
                tl.markers.append((b, f"transition {sh.get('transition')} ({nm}, {d:g} s) into {shots[i + 1]['id']}"))
    audio = p.root / str(p.sb.get("audio") or "")
    if p.sb.get("audio") and audio.is_file():
        if p.sb.get("soundtrack"):
            import soundtrack
            audio = soundtrack.build(p)
        m = probe(audio, image_ext)
        tl.audio = Clip(0, tl.frames, m, int(round((tsec(p.sb.get("song_start", 0)) + s0) * fps)), "song")
    for ln in p.lyric_lines():
        t = int(round((float(ln["start"]) - s0) * fps))
        if 0 <= t < tl.frames:
            tl.markers.append((t, str(ln["text"])))
    tl.markers.sort(key=lambda x: x[0])
    px = [c.shot for c in tl.clips if c.rendered and c.media.path.parent.parent.name == "proxy"]
    if px:
        tl.notes.append(f"{len(px)} rendered shot(s) from the proxy (half size, 24 fps): {', '.join(px[:8])} - "
                        f"mv render --mode final, then mv nle again")
    rf = [c.shot for c in tl.clips if c.reframed]
    if rf:
        tl.notes.append(f"{len(rf)} source clip(s) of another shape or fit_blur - the editor fits them; set the "
                        f"framing there (mv's crop / blur is not carried over)")
    return tl


def _source_clip(p, sh, a, b, fps, width, height, tsec, image_ext) -> Clip | None:
    if sh.get("layout") not in SIMPLE_LAYOUTS:
        return None
    base = [ly for ly in (sh.get("layers") or []) if isinstance(ly, dict) and not ly.get("blend")]
    if len(base) != 1 or len([ly for ly in sh.get("layers") or [] if isinstance(ly, dict)]) != 1:
        return None
    ly = base[0]
    sid = ly.get("src")
    if not sid or p.gen_spec(sid) or p.blender_opts(sid) or p.motion_opts(sid) or p.is_shader(sid):
        return None
    if float(ly.get("speed", 1) or 1) != 1.0 or any(ly.get(k) for k in ("ramp", "freeze", "parallax", "camera",
                                                                        "zoom", "smooth", "upscale")):
        return None
    if sh.get("camera"):
        return None
    f = p.source_file(sid)
    if f is None:
        return None
    m = probe(f, image_ext)
    reframed = sh.get("layout") == "fit_blur" or bool(m.height and abs(m.width / m.height - width / height) > 0.02)
    if m.kind == "image":
        return Clip(a, b, m, 0, str(sh["id"]), reframed=reframed)
    if m.kind != "video":
        return None
    src_in = int(round((tsec(ly.get("in", 0)) - p.source_offset(sid)) * fps))
    if src_in < 0 or (m.seconds and (src_in + (b - a)) / fps > m.seconds + 0.5 / fps):
        return None                                      # the render loops past the end: an editor cannot
    return Clip(a, b, m, src_in, str(sh["id"]), reframed=reframed)


def _shot_file_clip(p, i, sh, a, b, fps, width, height, image_ext) -> Clip | None:
    for mode in ("final", "proxy"):
        f = p.build / mode / "shots" / f"{i:03d}_{sh['id']}.mp4"
        if not f.exists():
            continue
        m = probe(f, image_ext)
        if m.height and abs(m.width / m.height - width / height) > 0.02:
            continue                                     # shots of another format
        return Clip(a, b, m, 0, str(sh["id"]), rendered=True)
    return None


# ------------------------------------------------------------------------------------------------- FCP7 XML
def _url(path: Path) -> str:
    return "file://localhost/" + quote(Path(path).resolve().as_posix().lstrip("/"), safe="/:")


def _rate(parent, fps: float):
    """<rate>: 23.976 / 29.97 / 59.94 are timebase 24 / 30 / 60 with ntsc TRUE."""
    base = int(round(fps))
    ntsc = abs(fps - base) > 0.001 and abs(fps - base * 1000 / 1001) < 0.01
    r = ET.SubElement(parent, "rate")
    ET.SubElement(r, "timebase").text = str(base)
    ET.SubElement(r, "ntsc").text = "TRUE" if ntsc else "FALSE"


def _txt(parent, tag, text):
    e = ET.SubElement(parent, tag)
    e.text = str(text)
    return e


def fcp7_xml(tl: Timeline) -> str:
    """xmeml v4 (Final Cut Pro 7 XML): File > Import in Premiere Pro, File > Import > Timeline in DaVinci Resolve."""
    root = ET.Element("xmeml", version="4")
    seq = ET.SubElement(root, "sequence", id="sequence-1")
    _txt(seq, "name", tl.name)
    _txt(seq, "duration", tl.frames)
    _rate(seq, tl.fps)
    media = ET.SubElement(seq, "media")
    video = ET.SubElement(media, "video")
    fmt = ET.SubElement(ET.SubElement(video, "format"), "samplecharacteristics")
    _rate(fmt, tl.fps)
    _txt(fmt, "width", tl.width)
    _txt(fmt, "height", tl.height)
    _txt(fmt, "pixelaspectratio", "square")
    ids: dict = {}

    def file_el(parent, m: Media):
        key = str(m.path)
        if key in ids:
            ET.SubElement(parent, "file", id=ids[key])
            return
        ids[key] = f"file-{len(ids) + 1}"
        fe = ET.SubElement(parent, "file", id=ids[key])
        _txt(fe, "name", m.path.name)
        _txt(fe, "pathurl", _url(m.path))
        rate = m.fps if m.kind == "video" and m.fps > 1 else tl.fps    # the media's own rate, in its own frames
        _rate(fe, rate)
        if m.seconds:
            _txt(fe, "duration", int(round(m.seconds * rate)))
        fm = ET.SubElement(fe, "media")
        if m.kind in ("video", "image"):
            sc = ET.SubElement(ET.SubElement(fm, "video"), "samplecharacteristics")
            _txt(sc, "width", m.width)
            _txt(sc, "height", m.height)
        if m.audio or m.kind == "audio":
            ac = ET.SubElement(ET.SubElement(fm, "audio"), "channelcount")
            ac.text = "2"

    track = ET.SubElement(video, "track")
    for n, c in enumerate(tl.clips, 1):
        ci = ET.SubElement(track, "clipitem", id=f"clipitem-{n}")
        _txt(ci, "name", f"{c.shot} - {c.media.path.name}" + (" (rendered shot)" if c.rendered else ""))
        _txt(ci, "enabled", "TRUE")
        _txt(ci, "duration", int(round(c.media.seconds * tl.fps)) if c.media.seconds else c.frames)
        _rate(ci, tl.fps)
        _txt(ci, "start", c.start)
        _txt(ci, "end", c.end)
        _txt(ci, "in", c.src_in)
        _txt(ci, "out", c.src_in + c.frames)
        if c.media.kind == "image":
            _txt(ci, "stillframe", "TRUE")
        file_el(ci, c.media)
    if tl.audio:
        atr = ET.SubElement(ET.SubElement(media, "audio"), "track")
        c = tl.audio
        ci = ET.SubElement(atr, "clipitem", id="clipitem-song")
        _txt(ci, "name", c.media.path.name)
        _txt(ci, "enabled", "TRUE")
        _txt(ci, "duration", int(round((c.media.seconds or 0) * tl.fps)))
        _rate(ci, tl.fps)
        _txt(ci, "start", c.start)
        _txt(ci, "end", c.end)
        _txt(ci, "in", c.src_in)
        _txt(ci, "out", c.src_in + c.frames)
        file_el(ci, c.media)
        st = ET.SubElement(ci, "sourcetrack")
        _txt(st, "mediatype", "audio")
        _txt(st, "trackindex", 1)
    for t, text in tl.markers:
        mk = ET.SubElement(seq, "marker")
        _txt(mk, "name", text[:120])
        _txt(mk, "comment", text)
        _txt(mk, "in", t)
        _txt(mk, "out", -1)
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n' + ET.tostring(root, encoding="unicode") + "\n"


# ------------------------------------------------------------------------------------------------- EDL
def _tc(frames: int, fps: int) -> str:
    s, f = divmod(int(frames), fps)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"


def edl(tl: Timeline) -> str:
    """CMX3600, V1 cuts + the song on A1. Reels are AX (source by file); clip names and paths in comments."""
    out = [f"TITLE: {tl.name[:60]}", "FCM: NON-DROP FRAME", ""]
    n = 0
    events = [("V", c) for c in tl.clips] + ([("A", tl.audio)] if tl.audio else [])
    for track, c in events:
        n += 1
        out.append(f"{n:03d}  AX       {track:<5}C        {_tc(c.src_in, tl.fps)} {_tc(c.src_in + c.frames, tl.fps)} "
                   f"{_tc(c.start, tl.fps)} {_tc(c.end, tl.fps)}")
        out.append(f"* FROM CLIP NAME: {c.media.path.name}")
        out.append(f"* SOURCE FILE: {c.media.path}")
        if c.rendered:
            out.append(f"* COMMENT: {c.shot} rendered shot (effects baked)")
        out.append("")
    for t, text in tl.markers:
        if text.startswith("transition") or ": empty - " in text:
            out.append(f"* {_tc(t, tl.fps)} {text}")
    return "\n".join(out).rstrip() + "\n"


# ------------------------------------------------------------------------------------------------- CapCut
def _uid() -> str:
    return str(uuid.uuid4()).upper()


def capcut(tl: Timeline, draft_dir: Path, template: Path = TEMPLATE) -> tuple[dict, dict]:
    """-> (draft_content, draft_meta_info) for a CapCut desktop draft living in draft_dir. Microsecond times."""
    T = json.loads(template.read_text(encoding="utf-8"))
    us = lambda f: int(round(f * 1_000_000 / tl.fps))  # noqa: E731
    d = copy.deepcopy(T["draft"])
    d.update(id=_uid(), name="", fps=float(tl.fps), duration=us(tl.frames))
    d["canvas_config"] = {**d.get("canvas_config", {}), "ratio": "original", "width": tl.width, "height": tl.height}
    mats = d["materials"]

    def add(kind: str, tpl_key: str, **kw) -> str:
        m = copy.deepcopy(T[tpl_key])
        m.update(id=_uid(), **kw)
        mats.setdefault(kind, []).append(m)
        return m["id"]

    def refs(audio: bool) -> list[str]:
        r = [add("speeds", "speed", speed=1.0), add("placeholder_infos", "placeholder_info")]
        if audio:
            r.append(add("beats", "beats"))
        else:
            r += [add("canvases", "canvas"), add("material_animations", "material_animation")]
        r.append(add("sound_channel_mappings", "sound_channel_mapping"))
        if not audio:
            r.append(add("material_colors", "material_color"))
        r += [add("loudnesses", "loudness"), add("vocal_separations", "vocal_separation")]
        return r

    vids: dict = {}
    segs = []
    for c in tl.clips:
        key = str(c.media.path)
        if key not in vids:
            vids[key] = add("videos", "video", type="photo" if c.media.kind == "image" else "video",
                            path=c.media.path.as_posix(), material_name=c.media.path.name,
                            duration=us(10_800 * tl.fps) if c.media.kind == "image" else int(round((c.media.seconds or 0) * 1e6)),
                            width=c.media.width, height=c.media.height, has_audio=bool(c.media.audio))
        s = copy.deepcopy(T["segment"])
        s.update(id=_uid(), material_id=vids[key], extra_material_refs=refs(False),
                 source_timerange={"start": us(c.src_in), "duration": us(c.frames)},
                 target_timerange={"start": us(c.start), "duration": us(c.frames)},
                 render_timerange={"start": 0, "duration": 0}, speed=1.0, volume=0.0, last_nonzero_volume=1.0)
        segs.append(s)
    track = copy.deepcopy(T["track"])
    track.update(id=_uid(), type="video", segments=segs)
    d["tracks"] = [track]
    if tl.audio:
        c = tl.audio
        aid = add("audios", "audio", type="music", name=c.media.path.name, path=c.media.path.as_posix(),
                  duration=int(round((c.media.seconds or 0) * 1e6)))
        s = copy.deepcopy(T["audio_segment"])
        s.update(id=_uid(), material_id=aid, extra_material_refs=refs(True),
                 source_timerange={"start": us(c.src_in), "duration": us(c.frames)},
                 target_timerange={"start": 0, "duration": us(c.frames)},
                 render_timerange={"start": 0, "duration": 0}, speed=1.0, volume=1.0, last_nonzero_volume=1.0)
        at = copy.deepcopy(T["track"])
        at.update(id=_uid(), type="audio", segments=[s])
        d["tracks"].append(at)
    now = int(time.time() * 1_000_000)
    m = copy.deepcopy(T["meta"])
    m.update(draft_id=_uid(), draft_name=draft_dir.name, draft_fold_path=draft_dir.as_posix(),
             draft_root_path=draft_dir.parent.as_posix(), tm_draft_create=now, tm_draft_modified=now,
             tm_duration=us(tl.frames), draft_cover=(draft_dir / "draft_cover.jpg").as_posix())
    return d, m


def write_capcut(tl: Timeline, draft_dir: Path) -> Path:
    draft_dir.mkdir(parents=True, exist_ok=True)
    if tl.clips:                                         # the cover CapCut's project list shows
        c = tl.clips[0]
        pre = [] if c.media.kind == "image" else ["-ss", f"{c.src_in / tl.fps + min(0.5, c.frames / tl.fps / 2):.3f}"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *pre, "-i", str(c.media.path), "-frames:v", "1", "-vf",
                        "scale=480:-2", str(draft_dir / "draft_cover.jpg")], capture_output=True)
    d, m = capcut(tl, draft_dir)
    (draft_dir / "draft_content.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    (draft_dir / "draft_meta_info.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
    return draft_dir


def capcut_root() -> Path | None:
    """CapCut desktop's draft folder on this machine (Windows / macOS), or None."""
    cands = []
    if os.environ.get("LOCALAPPDATA"):
        cands.append(Path(os.environ["LOCALAPPDATA"]) / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft")
    cands.append(Path.home() / "Movies" / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft")
    return next((c for c in cands if c.is_dir()), None)


def capcut_running() -> bool:
    try:
        if os.name == "nt":
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq CapCut.exe", "/NH"], capture_output=True, text=True)
            return "CapCut.exe" in r.stdout
        r = subprocess.run(["pgrep", "-x", "CapCut"], capture_output=True, text=True)
        return bool(r.stdout.strip())
    except OSError:
        return False


def _blank(v):
    """The empty value of v's type: an index entry copied for its shape keeps no cloud link or flag of the original."""
    return type(v)() if isinstance(v, (bool, int, float, str, list, dict)) else None


def install_capcut(src: Path, root: Path) -> Path:
    """Copy a written draft into CapCut's draft folder under a new, unused name and list it in root_meta_info.json
    (a backup of that index is kept next to it). Existing drafts are never touched."""
    import shutil
    name, k = src.name, 1
    while (root / name).exists():
        k += 1
        name = f"{src.name} ({k})"
    dst = root / name
    shutil.copytree(src, dst)
    content = json.loads((dst / "draft_content.json").read_text(encoding="utf-8"))
    meta = json.loads((dst / "draft_meta_info.json").read_text(encoding="utf-8"))
    meta.update(draft_name=name, draft_fold_path=dst.as_posix(), draft_root_path=root.as_posix(),
                draft_cover=(dst / "draft_cover.jpg").as_posix())
    (dst / "draft_meta_info.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    idx = root / "root_meta_info.json"
    if idx.exists():
        raw = idx.read_text(encoding="utf-8")
        bak = root / "root_meta_info.json.mv-maker.bak"
        if not bak.exists():
            bak.write_text(raw, encoding="utf-8")
        r = json.loads(raw)
        store = r.setdefault("all_draft_store", [])
        entry = {k: _blank(v) if ("cloud" in k or k.startswith(("draft_is_", "draft_web_"))) else copy.deepcopy(v)
                 for k, v in (store[0] if store else {}).items()}   # the shape of an entry, never another draft's
        entry.update(draft_type="", draft_cover=(dst / "draft_cover.jpg").as_posix(), draft_fold_path=dst.as_posix(),
                     draft_id=meta["draft_id"], draft_json_file=(dst / "draft_content.json").as_posix(),
                     draft_name=name, draft_root_path=root.as_posix(), draft_timeline_materials_size=0,
                     tm_draft_create=meta["tm_draft_create"], tm_draft_modified=meta["tm_draft_modified"],
                     tm_draft_removed=0, tm_duration=content["duration"])
        store.insert(0, entry)
        if isinstance(r.get("draft_ids"), int):
            r["draft_ids"] += 1
        idx.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    return dst
