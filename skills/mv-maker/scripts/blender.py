"""Blender 3D scenes as sources: a dancer on a concert stage, 3D lyrics, a spinning record, a night-city flight.

A source `blender: {scene: stage|text3d|vinyl|city, ...}` renders per shot in Blender (headless) from the song's
beat clock and energy (the same drivers as the GPU shaders), cached in build/<mode>/blender by everything that
changes the pixels. The scene builder runs inside Blender: ../blender/scenes.py.

Blender is optional and found via MV_BLENDER / BLENDER, the skill's tools/blender (mv doctor --install blender: the
official portable LTS build), PATH, or the usual install folders. Without it the shot shows a labelled placeholder.
`transparent: true` renders with alpha (lossless FFV1 .mkv) for `blend: alpha` layers over footage.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

VERSION = "1"
LTS = "4.5.17"                                    # pinned portable build for `mv doctor --install blender`
VRM_ADDON = ("4.10.5", "f305700eac4d48340c2845cdcad18964335760e4df4171a8f734daa4502a9479")  # VRM Add-on (MIT)
VRM_URL = "https://github.com/saturday06/VRM-Addon-for-Blender/releases/download/v{v}/VRM_Addon_for_Blender-{u}.zip"
SCENES = {"stage", "text3d", "vinyl", "city"}
BUILTIN_CHARACTERS = ("mannequin", "chibi", "none")
SCRIPT = Path(__file__).resolve().parent.parent / "blender" / "scenes.py"
QUALITY = {   # proxy renders always use draft
    "draft": dict(engine="eevee", samples=8, volumes=True, glare=True, motion_blur=False, raytrace=False, dof=False),
    "normal": dict(engine="eevee", samples=32, volumes=True, glare=True, motion_blur=False, raytrace=False, dof=True),
    "high": dict(engine="eevee", samples=64, volumes=True, glare=True, motion_blur=True, raytrace=True, dof=True),
    "ultra": dict(engine="cycles", samples=256, volumes=True, glare=True, motion_blur=True, raytrace=True, dof=True),
}
_LOCK = threading.Lock()   # one Blender at a time: it already uses every core / the whole GPU
OS = platform.system()


# ------------------------------------------------------------------------------------------------ finding Blender
def find(skill_dir: Path) -> Path | None:
    exe = "blender.exe" if OS == "Windows" else "blender"
    cands = [Path(os.environ[k]) for k in ("MV_BLENDER", "BLENDER") if os.environ.get(k)]
    tools = skill_dir / "tools" / "blender"
    if tools.exists():
        cands += sorted(tools.glob(f"*/{exe}"), reverse=True) + [tools / exe]
        cands += sorted(tools.glob("*/Blender.app/Contents/MacOS/Blender"), reverse=True)
    w = shutil.which("blender")
    if w:
        cands.append(Path(w))
    if OS == "Windows":
        for root in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", "")):
            if root:
                cands += sorted(Path(root, "Blender Foundation").glob("Blender*/blender.exe"), reverse=True)
        steam = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Steam/steamapps/common/Blender/blender.exe")
        cands.append(steam)
    elif OS == "Darwin":
        cands += [Path("/Applications/Blender.app/Contents/MacOS/Blender"),
                  Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"]
    else:
        cands += [Path("/usr/bin/blender"), Path("/snap/bin/blender"), Path("/usr/local/bin/blender")]
    return next((c for c in cands if c.is_file()), None)


def version(binary: Path) -> str | None:
    try:
        r = subprocess.run([str(binary), "--factory-startup", "--version"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"Blender (\d+\.\d+(?:\.\d+)?)", r.stdout or "")
    return m.group(1) if m else None


def install(skill_dir: Path) -> Path:
    """Official portable Blender LTS (download.blender.org, checksum verified) -> skill_dir/tools/blender."""
    import tarfile
    import urllib.request
    import zipfile
    mm = ".".join(LTS.split(".")[:2])
    name = {"Windows": f"blender-{LTS}-windows-x64.zip", "Linux": f"blender-{LTS}-linux-x64.tar.xz"}.get(OS)
    if name is None:
        raise RuntimeError("macOS: install Blender from https://www.blender.org/download/ (or brew install --cask blender)")
    base = f"https://download.blender.org/release/Blender{mm}/"
    dst = skill_dir / "tools" / "blender"
    dst.mkdir(parents=True, exist_ok=True)
    arc = dst / name
    hdr = {"User-Agent": "mv-maker"}
    with urllib.request.urlopen(urllib.request.Request(base + f"blender-{LTS}.sha256", headers=hdr), timeout=60) as r:
        sums = r.read().decode()
    want = next((ln.split()[0] for ln in sums.splitlines() if ln.strip().endswith(name)), None)
    print(f"[mv] downloading Blender {LTS} ({name}, ~350 MB) ...")
    h = hashlib.sha256()
    with urllib.request.urlopen(urllib.request.Request(base + name, headers=hdr), timeout=120) as r, open(arc, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
            f.write(chunk)
    if want and h.hexdigest() != want:
        arc.unlink()
        raise RuntimeError("Blender download checksum mismatch - deleted; try again")
    print("[mv] extracting ...")
    if name.endswith(".zip"):
        with zipfile.ZipFile(arc) as z:
            z.extractall(dst)
    else:
        with tarfile.open(arc) as t:
            t.extractall(dst, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(dst)
    arc.unlink()
    b = find(skill_dir)
    if b is None:
        raise RuntimeError(f"Blender extracted to {dst} but no binary found")
    print(f"[mv] Blender {version(b)} in {b.parent}")
    return b


def addons_dir(skill_dir: Path) -> Path:
    return skill_dir / "tools" / "blender-addons"


def has_vrm(skill_dir: Path) -> bool:
    return (addons_dir(skill_dir) / "io_scene_vrm" / "__init__.py").is_file()


def install_vrm(skill_dir: Path) -> Path:
    """VRM Add-on for Blender (MIT, github.com/saturday06/VRM-Addon-for-Blender), pinned + sha256-checked ->
    tools/blender-addons/io_scene_vrm. Loaded by the scene builder only for .vrm characters."""
    import io
    import urllib.request
    import zipfile
    v, digest = VRM_ADDON
    url = VRM_URL.format(v=v, u=v.replace(".", "_"))
    print(f"[mv] downloading VRM Add-on {v} (~2 MB) ...")
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "mv-maker"}), timeout=120) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError("VRM Add-on checksum mismatch - not installed")
    dst = addons_dir(skill_dir)
    if (dst / "io_scene_vrm").exists():
        shutil.rmtree(dst / "io_scene_vrm")
    dst.mkdir(parents=True, exist_ok=True)
    tmp = dst / "_vrm_tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    zipfile.ZipFile(io.BytesIO(data)).extractall(tmp)
    top = next((d for d in tmp.iterdir() if (d / "__init__.py").is_file()), tmp)   # "VRM_Addon_for_Blender-release"
    top.rename(dst / "io_scene_vrm")      # a module name Blender can import
    shutil.rmtree(tmp, ignore_errors=True)
    if not has_vrm(skill_dir):
        raise RuntimeError(f"unexpected archive layout in {url}")
    print(f"[mv] VRM Add-on in {dst / 'io_scene_vrm'}")
    return dst


# ------------------------------------------------------------------------------------------------ render
def frame_drivers(music, t0_audio: float, t0_video: float, frames: int, fps: int, lyrics: list[dict] | None) -> list[dict]:
    """Per output frame: the music drivers + SING (1 while a lyric word is sung; 1 throughout without lyrics) and
    WORD (index of the current word, the beat index without lyrics) for lip-sync."""
    import bisect
    keep = ("BEAT", "BAR", "BEATS", "DIST", "BASS", "MID", "HIGH", "LEVEL", "VOX")
    words = sorted((float(s), float(e)) for ln in lyrics or [] for _, s, e in ln["_words"])
    starts = [w[0] for w in words]
    out = []
    for i in range(frames):
        d = music.at(t0_audio + i / fps, fps, 1.0)
        row = {k: round(float(d[k]), 5) for k in keep}
        tv = t0_video + i / fps
        k = bisect.bisect_right(starts, tv + 0.06)        # the mouth opens a hair before the word
        row["WORD"] = k if words else int(d["BEATS"])
        row["SING"] = (1.0 if k and tv <= words[k - 1][1] + 0.05 else 0.0) if words else 1.0
        out.append(row)
    return out



def validate(opts: dict) -> str | None:
    sc = (opts or {}).get("scene")
    if sc not in SCENES:
        return f"blender scene '{sc}' - one of {sorted(SCENES)}"
    ch = str(opts.get("character") or "")
    if ch and ch not in BUILTIN_CHARACTERS and ch.rsplit(".", 1)[-1].lower() not in ("glb", "gltf", "fbx", "blend", "vrm"):
        if "." in ch:
            return f"character '{ch}': use .glb .gltf .fbx .blend or .vrm (or mannequin / chibi)"
    if sc == "text3d" and not (opts.get("text") or opts.get("lyrics")):
        return "text3d needs text: \"...\" or lyrics: true"
    return None


def _sha(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()[:12] if p.is_file() else "-"


def render(binary: Path, opts: dict, w: int, h: int, fps: int, need: float, t0_audio: float, t0_video: float,
           music, cache: Path, *, colors: list[str], lyrics: list[dict] | None = None, font: Path | None = None,
           title: str | None = None, upper: bool = False, quality: str = "normal", engine: str | None = None,
           addons: Path | None = None, log=print) -> tuple[Path, bool]:
    """Render `need` seconds of the scene for a shot -> (clip, has_alpha). Cached."""
    o = dict(opts)
    q = dict(QUALITY.get(quality, QUALITY["normal"]))
    if engine in ("eevee", "cycles"):
        q["engine"] = engine
        if engine == "cycles" and quality != "ultra":
            q["samples"] = {"draft": 16, "normal": 64, "high": 128}.get(quality, 64)
    if o.get("samples"):
        q["samples"] = int(o["samples"])
    transparent = bool(o.get("transparent"))
    frames = int(math.ceil(need * fps)) + 1
    react = float(o.get("react", 1.0))
    drivers = frame_drivers(music, t0_audio, t0_video, frames, fps, lyrics)
    near = [b for b in music.beats if t0_audio - 30 <= b <= t0_audio + need + 30]
    gaps = sorted(b - a for a, b in zip(near, near[1:]) if b > a)
    beat_interval = gaps[len(gaps) // 2] if gaps else 0.5
    lines = []
    for ln in (lyrics or []) if o.get("lyrics") else []:
        if float(ln["end"]) < t0_video - 0.2 or float(ln["start"]) > t0_video + need:
            continue
        lines.append({"start": float(ln["start"]) - t0_video, "end": float(ln["end"]) - t0_video, "text": ln["text"],
                      "words": [{"s": float(s) - t0_video} for _, s, _ in ln["_words"]]})
    assets = [Path(o[k]) for k in ("character", "cover") if o.get(k) and o[k] not in BUILTIN_CHARACTERS]
    job = {"scene": o["scene"], "w": w, "h": h, "fps": fps, "transparent": transparent, "quality": q, "opts": o,
           "colors": colors, "drivers": drivers, "beat_interval": beat_interval, "lyrics": lines,
           "font": str(font) if font else None, "title": title, "upper": upper,
           "addons": str(addons) if addons else None}
    blob = json.dumps([VERSION, {k: v for k, v in job.items() if k != "addons"}, _sha(SCRIPT),
                       [(str(a), _sha(a)) for a in assets], str(binary)], sort_keys=True)
    key = hashlib.sha1(blob.encode()).hexdigest()[:16]
    out = cache / f"{o['scene']}_{key}{'.mkv' if transparent else '.mp4'}"
    if out.exists():
        return out, transparent
    with _LOCK:
        if out.exists():
            return out, transparent
        work = cache / f"{o['scene']}_{key}_frames"
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        job["out"] = str(work)
        jf = work / "job.json"
        jf.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        t_start = time.time()
        log(f"[mv] blender {o['scene']}: {frames} frames {w}x{h} {q['engine']} {q['samples']} spp ...")
        cmd = [str(binary), "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "-P", str(SCRIPT), "--", str(jf)]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                             errors="replace")
        tail, done, last = [], 0, time.time()
        for line in p.stdout:
            tail = (tail + [line.rstrip()])[-40:]
            if line.startswith("[mv3d]"):
                log("    " + line.rstrip())
            if "Saved:" in line:
                done += 1
                if time.time() - last > 20:
                    last = time.time()
                    el = last - t_start
                    log(f"    {done}/{frames} frames, ~{el / done * (frames - done) / 60:.1f} min left")
        if p.wait() != 0 or done == 0:
            raise RuntimeError("Blender failed:\n" + "\n".join(tail[-25:]))
        enc = (["-c:v", "ffv1", "-pix_fmt", "bgra"] if transparent else
               ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv444p"])
        tmp = out.with_name(out.stem + ".tmp" + out.suffix)
        r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps), "-start_number",
                            "1", "-i", str(work / "f_%04d.png"), *enc, str(tmp)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"encoding the Blender frames failed: {r.stderr[-400:]}")
        tmp.replace(out)
        shutil.rmtree(work, ignore_errors=True)
        dt = time.time() - t_start
        log(f"[mv] blender {o['scene']}: done in {dt:.0f}s ({dt / frames:.2f} s/frame)")
    return out, transparent
