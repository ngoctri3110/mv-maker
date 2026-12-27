"""Listing video pipeline: listing.json + photos -> 9:16 map-explainer MP4.

Usage (any Python 3.10+, from this folder):
  python make.py new      <slug> [drama]    start listings/<slug>/ from the blank template (drama: three characters)
  python make.py photos   <slug> <files>    copy photos in as img/1.jpg... and print one sheet with a 0..1 grid (callout x, y)
  python make.py locate   <slug>            find place.address {number, street} in OSM, print the pin
  python make.py osm      <slug> [--force]  fetch OSM around the pin, print wards + POI candidates
  python make.py tts      <slug>            VieNeu voice for every line (keeps wavs whose text is unchanged)
  python make.py check    <slug>            Whisper large-v3 listens to every line, flags misreads
  python make.py retake   <slug> <line> [n] n new takes of one line (1-based), keeps the best-heard one
  python make.py act      <slug> [lines]    acted voices: several takes per line, keeps the liveliest of the clear ones;
                                            line numbers re-record only those lines
  python make.py build    <slug>            map + timing + validation -> build/props.json
  python make.py sheet    <slug>            one contact-sheet JPG of key frames (build/sheet.jpg)
  python make.py draft    <slug>            small MP4 for approval + build/draft.jpg strip -> out/<slug>_nhap.mp4
  python make.py render   <slug>            full MP4 + loudnorm + file check -> listings/<slug>/out/<slug>.mp4
  python make.py go       <slug>            tts + build + sheet (the usual loop)
  python make.py area3d   <slug> [--render] 3D diorama cut (real map, miniature models) -> build/area3d_sheet.jpg;
                                            --render also writes listings/<slug>/out/<slug>-3d.mp4 (needs only osm)
sheet and render always rebuild props first. Run from anywhere: python <path>/make.py ...
"""
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def voice_python():
    if os.environ.get("VIENEU_PY"):
        return Path(os.environ["VIENEU_PY"])
    shared = Path(os.environ.get("MV_MAKER_HOME", Path.home() / ".mv-maker"))
    for config in (ROOT.parent / "skills/mv-maker/runtime.json", shared / "resources.json"):
        if config.is_file():
            exe = json.loads(config.read_text(encoding="utf-8")).get("vieneu_python")
            if exe and Path(exe).is_file():
                return Path(exe)
    return Path(sys.executable)


WHISPER_PY = Path(os.environ.get("WHISPER_PY", sys.executable))
FFMPEG_DIR = Path(os.environ.get("FFMPEG_DIR", str(Path(shutil.which("ffmpeg") or "ffmpeg").parent)))
OVERPASS = "https://overpass-api.de/api/interpreter"
CITY_BBOX = "10.35,106.35,11.20,107.05"  # Ho Chi Minh City, used only by `locate`

FPS, LEAD, GAP, TAIL = 30, 8, 8, 30
KINDS = {"drama", "chat", "hook", "area", "photo", "location", "tiles", "costs", "end", "area3d", "city3d"}
CLIP_KINDS = ("area3d", "city3d")  # sections shown as a rendered 3D clip
TONES = {"accent", "accentDeep", "hot", "green", "blue", "purple", "pink", "ink"}
WARD_TINTS = ["#FFB300", "#2F7DE1", "#1FA37A", "#7A4FD6", "#D63F8C", "#E8453C", "#00A3B4", "#8D6E63"]
POI_KINDS = {
    "mall": lambda t: t.get("shop") in ("mall", "department_store"),
    "supermarket": lambda t: t.get("shop") == "supermarket",
    "market": lambda t: t.get("amenity") == "marketplace",
    "school": lambda t: t.get("amenity") in ("university", "college"),
    "hospital": lambda t: t.get("amenity") == "hospital",
    "court": lambda t: t.get("amenity") == "courthouse",
    "airport": lambda t: t.get("aeroway") == "aerodrome",
    "park": lambda t: t.get("leisure") == "park",
    "station": lambda t: t.get("railway") == "station" or t.get("station") == "subway",
}

errors: list[str] = []
for _st in (sys.stdout, sys.stderr):
    try:
        _st.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass


# duo style (src/Duo.tsx, src/Chibi.tsx)
CHARS = {"khach", "ban", "vy", "than"}
EMOTIONS = {"angry", "excited", "tease", "sad"}  # scripts/expressive.py
MOODS = {"smile", "happy", "worried", "wow", "angry", "smug", "sad"}
POSES = {"idle", "point", "wave", "think", "cheer", "open", "hip", "phone", "clipboard"}
FX = {"confetti": [["fx_tada", 0, 0.5]], "sparkle": [["fx_sparkle", 0, 0.3]], "hearts": [["pop", 0, 0.3]], "rays": [], "petals": [],
      "coins": [["ding", 0, 0.35]], "shake": [["fx_boom", 0, 0.4]], "flash": [["fx_riser", -26, 0.35], ["fx_sparkle", 0, 0.35]],
      "dun": [["fx_dun", 0, 0.4]]}
REVEALS = {"whip", "iris", "flip", "zoom", "door", "flash"}
EMOTES = {"!", "?", "!!", "?!", "heart", "star"}
DUO_KINDS = {"drama", "hook", "chat", "tiles", "photo", "area3d", "city3d", "end"}


def die(msg):
    print("ERROR:", msg)
    sys.exit(1)


# ---------------------------------------------------------------- files
class L:
    def __init__(self, slug):
        path = Path(slug)
        if not path.is_absolute() and (path.name != str(slug) or path.name in ("", "..")):
            die("use a single listing slug or an absolute episode directory")
        self.dir = ROOT / "listings" / path
        self.slug = self.dir.name
        self.audio_assets = ROOT / "assets" / "audio"
        if path.is_absolute() and self.dir.parent.name == "episodes":
            owner = self.dir.parent.parent
            channel = owner.parent.parent if owner.parent.name == "topics" else owner
            self.audio_assets = channel / "assets" / "audio"
        self.json = self.dir / "listing.json"
        self.img = self.dir / "img"
        self.build = self.dir / "build"
        self.public = self.build / "public"
        self.voice = self.public / "voice"
        self.osm = self.build / "osm_raw.json"
        self.props = self.build / "props.json"
        self.out = self.dir / "out"
        if not self.json.exists() and sys.argv[1] != "new":
            die(f"{self.json} not found (python make.py new {slug})")

    def data(self):
        return cast_voices(json.loads(self.json.read_text(encoding="utf-8")))

    def save(self, d):
        self.json.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cast_voices(d):
    """A cast entry may carry voice, tone, pitch, tempo and actedTempo: its lines inherit what they do not set themselves."""
    for ln in all_lines(d):
        c = (d.get("cast") or {}).get(ln.get("who")) or {}
        for key, name in (("voice", "voice"), ("tone", "whoTone"), ("pitch", "pitch")):
            if key in c:
                ln.setdefault(name, c[key])
        # an emotion changes the speed too, so acted lines start from a calmer tempo
        tempo = c.get("actedTempo", c.get("tempo")) if ln.get("emotion") else c.get("tempo")
        if tempo:
            ln.setdefault("tempo", tempo)
    return d


def all_lines(d):
    out = []
    for s in d.get("sections", []):
        for ln in s.get("lines", []):
            out.append(ln)
    return out


def voice_name(i, ln, voice):
    voice = ln.get("voice") or voice  # a line may have its own speaker
    fx = "".join(f"|{k}{ln[k]}" for k in ("emotion", "pitch", "tempo") if ln.get(k))
    h = hashlib.sha1(f"{voice}|{ln.get('tts') or ln['text']}{fx}".encode()).hexdigest()[:6]
    return f"l{i + 1:02d}_{h}.wav"


def seconds(p: Path) -> float:
    with wave.open(str(p), "rb") as w:
        return w.getnframes() / w.getframerate()


# ---------------------------------------------------------------- geo
def overpass(q: str) -> bytes:
    data = urllib.parse.urlencode({"data": q}).encode()
    req = urllib.request.Request(OVERPASS, data=data, headers={"User-Agent": "map-video-builder/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def center(e):
    if e["type"] == "node":
        return e["lat"], e["lon"]
    b = e["bounds"]
    return (b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2


class Proj:
    def __init__(self, pin):
        self.lat0, self.lon0 = pin
        self.kx = math.cos(math.radians(self.lat0)) * 111320
        self.ky = 110574

    def xy(self, lat, lon):
        return [round((lon - self.lon0) * self.kx, 1), round(-(lat - self.lat0) * self.ky, 1)]


def bbox(pin, km):
    dlat = km / 110.574
    dlon = km / (111.320 * math.cos(math.radians(pin[0])))
    return f"{pin[0] - dlat:.4f},{pin[1] - dlon:.4f},{pin[0] + dlat:.4f},{pin[1] + dlon:.4f}"


def dp(pts, eps):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1e-9
    best, idx = -1, 0
    for i in range(1, len(pts) - 1):
        p = pts[i]
        dd = abs(dy * (p[0] - a[0]) - dx * (p[1] - a[1])) / n
        if dd > best:
            best, idx = dd, i
    if best > eps:
        return dp(pts[: idx + 1], eps)[:-1] + dp(pts[idx:], eps)
    return [a, b]


def rings(rel):
    segs = [[(g["lat"], g["lon"]) for g in m["geometry"]]
            for m in rel.get("members", []) if m["type"] == "way" and m.get("role") in ("outer", "") and "geometry" in m]
    out = []
    while segs:
        ring = segs.pop(0)
        changed = True
        while changed and ring[0] != ring[-1]:
            changed = False
            for i, s in enumerate(segs):
                if s[0] == ring[-1]:
                    ring += s[1:]
                elif s[-1] == ring[-1]:
                    ring += s[::-1][1:]
                elif s[-1] == ring[0]:
                    ring = s[:-1] + ring
                elif s[0] == ring[0]:
                    ring = s[::-1][:-1] + ring
                else:
                    continue
                segs.pop(i)
                changed = True
                break
        out.append(ring)
    return out


def inside(pt, ring):
    x, y = pt
    c = False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def ward_name(t):
    return re.sub(r"^(Phường|Xã|Thị trấn|Đặc khu)\s+", "", t.get("name", ""))


def load_osm(lst: L):
    if not lst.osm.exists():
        die("no OSM data yet: python make.py osm " + lst.slug)
    return json.loads(lst.osm.read_text(encoding="utf-8"))["elements"]


def kind_of(t):
    for k, f in POI_KINDS.items():
        if f(t):
            return k
    return None


# ---------------------------------------------------------------- commands
def cmd_new(lst: L, template="listing"):
    if lst.json.exists():
        die(f"{lst.json} already exists")
    src = ROOT / f"{template}-template.json"
    if not src.is_file():
        die(f"no template {src.name}")
    lst.img.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, lst.json)
    print(f"created {lst.dir}\n- put photos in {lst.img}\n- fill every TODO in listing.json"
          " and drop sections you do not need")


def cmd_photos(lst: L, files):
    """Originals stay untouched: upright copies, 2000 px at most, plus one sheet with a grid to read callout x, y from."""
    ff = str(FFMPEG_DIR / "ffmpeg")
    lst.img.mkdir(parents=True, exist_ok=True)
    lst.build.mkdir(parents=True, exist_ok=True)
    n = max([int(p.stem) for p in lst.img.glob("*.jpg") if p.stem.isdigit()] or [0])
    for f in files:
        if not Path(f).is_file():
            die(f"photo not found: {f}")
    for i, f in enumerate(files, n + 1):
        subprocess.run([ff, "-v", "error", "-y", "-i", str(f), "-vf",
                        "scale='min(iw,2000)':'min(ih,2000)':force_original_aspect_ratio=decrease", "-frames:v", "1",
                        "-map_metadata", "-1", "-q:v", "2", str(lst.img / f"{i}.jpg")], check=True)
    shots = sorted((p for p in lst.img.glob("*.jpg") if p.stem.isdigit()), key=lambda p: int(p.stem))
    if not shots:
        die("no photos in img/")
    cols, cell = 4, 600
    lay = "|".join(f"{i % cols * cell}_{i // cols * cell}" for i in range(len(shots)))
    grid = ",".join(f"drawbox=x=iw*{k}/10:y=0:w={3 if k == 5 else 1}:h=ih:color=yellow@0.7:t=fill,"
                    f"drawbox=x=0:y=ih*{k}/10:w=iw:h={3 if k == 5 else 1}:color=yellow@0.7:t=fill" for k in range(1, 10))
    filt = "".join(f"[{i}:v]scale={cell}:{cell}:force_original_aspect_ratio=decrease,{grid},pad={cell}:{cell}:0:0,setsar=1,format=yuv420p[v{i}];"
                   for i in range(len(shots)))
    filt += "".join(f"[v{i}]" for i in range(len(shots))) + (f"xstack=inputs={len(shots)}:layout={lay}:fill=black[o]" if len(shots) > 1 else "copy[o]")
    out = lst.build / "photos.jpg"
    subprocess.run([ff, "-v", "error", "-y", *sum((["-i", str(p)] for p in shots), []), "-filter_complex", filt, "-map", "[o]",
                    "-frames:v", "1", "-q:v", "3", str(out)], check=True)
    print(f"{len(shots)} photo(s) in {lst.img}\ngrid: {out}  (4 per row, 1.jpg first; lines every 0.1, thick = 0.5)"
          "\nLook for people, faces, plates and reflections before using a photo.")


def cmd_locate(lst: L):
    d = lst.data()
    a = d["place"].get("address") or die("place.address {number, street} missing")
    q = f"""[out:json][timeout:60];
nwr["addr:street"~"{a['street']}"]["addr:housenumber"="{a['number']}"]({d['place'].get('cityBbox', CITY_BBOX)});
out center;"""
    els = json.loads(overpass(q))["elements"]
    if not els:
        die("no OSM address node found: put place.pin [lat, lon] by hand")
    for e in els:
        lat, lon = (e["lat"], e["lon"]) if e["type"] == "node" else (e["center"]["lat"], e["center"]["lon"])
        t = e.get("tags", {})
        print(f"{lat:.7f}, {lon:.7f}  {t.get('addr:housenumber')} {t.get('addr:street')}  {t.get('name', '')}")
    print('-> put the right one into place.pin, e.g. "pin": [latitude, longitude]')


def cmd_osm(lst: L, force=False):
    d = lst.data()
    pl = d["place"]
    pin = pl.get("pin") or die("place.pin missing (python make.py locate)")
    if force or not lst.osm.exists():
        bb = bbox(pin, pl.get("radiusKm", 4.5))
        st = pl.get("address", {}).get("street", "")
        street = f'way["highway"]["name"~"{st}"]({bb});\n  nwr["addr:street"~"{st}"]({bb});' if st else ""
        q = f"""[out:json][timeout:120];
(
  way["highway"~"^(trunk|primary|secondary|tertiary|motorway)$"]({bb});
  {street}
  relation["boundary"="administrative"]["admin_level"~"^(6|8)$"]({bb});
  way["waterway"~"river|canal"]({bb});
  nwr["amenity"~"^(university|college|marketplace|hospital|courthouse)$"]({bb});
  nwr["shop"~"^(mall|supermarket|department_store)$"]["name"]({bb});
  nwr["aeroway"="aerodrome"]({bb});
  nwr["leisure"="park"]["name"]({bb});
  nwr["railway"="station"]["name"]({bb});
);
out geom;"""
        lst.build.mkdir(parents=True, exist_ok=True)
        lst.osm.write_bytes(overpass(q))
    E = load_osm(lst)
    pr = Proj(pin)
    print(f"OSM elements: {len(E)}")
    # wards
    near = []
    for e in E:
        t = e.get("tags", {})
        if e["type"] == "relation" and t.get("admin_level") == "6":
            rs = [[pr.xy(*p) for p in r] for r in rings(e)]
            if not rs:
                continue
            has = any(inside((0, 0), r) for r in rs if len(r) > 3)
            cx = sum(p[0] for r in rs for p in r) / sum(len(r) for r in rs)
            cy = sum(p[1] for r in rs for p in r) / sum(len(r) for r in rs)
            near.append((math.hypot(cx, cy) / 1000, ward_name(t), has, t.get("old_name", "")))
    near.sort()
    print("\nWards (admin_level 6) by distance; * = contains the pin:")
    print("  " + ", ".join(f"{'*' if h else ''}{n} {k:.1f}km" for k, n, h, _ in near[:14]))
    # street
    st = pl.get("address", {}).get("street")
    if st:
        ways = [e for e in E if e["type"] == "way" and st in e.get("tags", {}).get("name", "")]
        print(f"\nStreet '{st}': {len(ways)} ways")
    # POIs
    cand = {}
    for e in E:
        t = e.get("tags", {})
        k, n = kind_of(t), t.get("name")
        if k and n:
            p = pr.xy(*center(e))
            cand.setdefault(k, {})
            km = math.hypot(*p) / 1000
            if n not in cand[k] or cand[k][n] > km:
                cand[k][n] = km
    print("\nPOI candidates (nearest 5 per kind):")
    for k, v in cand.items():
        print(f"  {k}: " + " | ".join(f"{n} {km:.1f}km" for n, km in sorted(v.items(), key=lambda x: x[1])[:5]))
    named = sorted({e["tags"]["name"] for e in E if e.get("tags", {}).get("name") and "addr:street" in e["tags"]
                    and math.hypot(*pr.xy(*center(e))) < 250})
    if named:
        print("\nNamed places within 250 m (for place.near): " + " | ".join(named[:12]))


def voice_fx(wav: Path, ln):
    """Line fields `pitch` (semitones, formants move too: a smaller, cuter voice) and `tempo` (1.1 = 10% faster)."""
    if ln.get("emotion"):
        if ln["emotion"] not in EMOTIONS:
            die(f"emotion is one of {sorted(EMOTIONS)}")
        job = wav.with_suffix(".emo.json")
        job.write_text(json.dumps([{"path": str(wav), "emotion": ln["emotion"]}]), encoding="utf-8")
        r = subprocess.run([str(voice_python()), str(ROOT / "scripts" / "expressive.py"), str(job)])
        job.unlink()
        if r.returncode:
            die("expressive voice failed")
    pitch, tempo = float(ln.get("pitch") or 0), float(ln.get("tempo") or 1)
    if not pitch and tempo == 1:
        return
    if not (-6 <= pitch <= 6 and 0.7 <= tempo <= 1.4):
        die(f"pitch must be -6..6 semitones and tempo 0.7..1.4 (got {pitch}, {tempo})")
    tmp = wav.with_suffix(".fx.wav")
    subprocess.run([str(FFMPEG_DIR / "ffmpeg"), "-v", "error", "-y", "-i", str(wav), "-af",
                    f"rubberband=pitch={2 ** (pitch / 12):.5f}:tempo={tempo}:formant=shifted:pitchq=quality",
                    "-c:a", "pcm_s16le", str(tmp)], check=True)
    tmp.replace(wav)


def cmd_tts(lst: L):
    d = lst.data()
    lst.voice.mkdir(parents=True, exist_ok=True)
    jobs, keep = [], set()
    for i, ln in enumerate(all_lines(d)):
        f = lst.voice / voice_name(i, ln, d["voice"])
        keep.add(f.name)
        if not f.exists():
            jobs.append({"text": ln.get("tts") or ln["text"], "voice": ln.get("voice") or d["voice"], "out": str(f), "fx": ln,
                         **({"temperature": 1.0} if ln.get("emotion") else {})})
    for f in lst.voice.glob("l*.wav"):
        if f.name not in keep:
            f.unlink()
    if jobs:
        print(f"VieNeu: {len(jobs)} line(s)...")
        job = lst.build / "tts_jobs.json"
        job.write_text(json.dumps([{k: v for k, v in j.items() if k != "fx"} for j in jobs], ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([str(voice_python()), str(ROOT / "scripts" / "tts_worker.py"), str(job)],
                           env={**os.environ, "PYTHONUTF8": "1"})
        if r.returncode:
            for j in jobs:  # a raw take must not pass for a finished one on the next run
                Path(j["out"]).unlink(missing_ok=True)
            die("TTS failed")
        for j in jobs:
            voice_fx(Path(j["out"]), j["fx"])
    total = sum(seconds(lst.voice / n) for n in keep)
    print(f"voice ok: {len(keep)} lines, {total:.1f}s")


def norm_words(s):
    s = re.sub(r"(\d)[.\s](?=\d{3})", r"\1", s.lower())
    s = re.sub(r"[^\w\s]", " ", s)
    return s.split()


def whisper(files):
    r = subprocess.run([str(WHISPER_PY), str(ROOT / "scripts" / "whisper_worker.py"), *map(str, files)],
                       capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1"})
    if r.returncode:
        print(r.stderr[-2000:])
        die("whisper failed")
    return [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]


def score(expected, heard):
    a, b = norm_words(expected), norm_words(heard)
    sm = difflib.SequenceMatcher(None, a, b)
    miss = [" ".join(a[i1:i2]) + " -> " + " ".join(b[j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
    return sm.ratio(), miss


def cmd_check(lst: L):
    d = lst.data()
    lines = all_lines(d)
    files = [lst.voice / voice_name(i, ln, d["voice"]) for i, ln in enumerate(lines)]
    cache_f = lst.build / "check.json"
    cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.exists() else {}
    todo = [f for f in files if f.name not in cache]
    if todo:
        print(f"Whisper large-v3 on {len(todo)} line(s) (CPU, ~10 s each)...")
        for res in whisper(todo):
            cache[Path(res["file"]).name] = res["text"]
        cache_f.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = 0
    for i, (ln, f) in enumerate(zip(lines, files)):
        # compare with both the spoken form (numbers in words) and the caption (digits); keep the better
        r, miss = max(score(ln.get("tts") or ln["text"], cache[f.name]), score(ln["text"], cache[f.name]))
        if r < 0.97:
            bad += 1
            print(f"line {i + 1}: {r:.2f}  " + "; ".join(miss[:4]))
    print(f"{len(lines) - bad}/{len(lines)} lines heard exactly."
          + (" Whisper also mishears the Southern voice (gi->d, tones): listen to the listed words before a retake;"
             " below 0.85 a retake is usually worth it." if bad else ""))


def cmd_retake(lst: L, n_line: int, tries: int):
    d = lst.data()
    lines = all_lines(d)
    ln = lines[n_line - 1]
    cur = lst.voice / voice_name(n_line - 1, ln, d["voice"])
    tmp = lst.build / "retake"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    jobs = [{"text": ln.get("tts") or ln["text"], "voice": ln.get("voice") or d["voice"], "out": str(tmp / f"t{k}.wav")} for k in range(tries)]
    (tmp / "jobs.json").write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    subprocess.run([str(voice_python()), str(ROOT / "scripts" / "tts_worker.py"), str(tmp / "jobs.json")], check=True)
    for j in jobs:
        voice_fx(Path(j["out"]), ln)
    files = ([cur] if cur.exists() else []) + [Path(j["out"]) for j in jobs]
    res = {Path(r["file"]).name if Path(r["file"]) != cur else "current": r["text"] for r in whisper(files)}
    best, best_r = "current", -1
    for name, heard in res.items():
        r, miss = score(ln.get("tts") or ln["text"], heard)
        print(f"{name}: {r:.2f}  {heard}")
        if r > best_r + 1e-9:
            best, best_r = name, r
    if best != "current":
        shutil.copy(tmp / best, cur)
        (lst.build / "check.json").unlink(missing_ok=True)
        print(f"-> kept {best}")
    else:
        print("-> current take is still the best")
    shutil.rmtree(tmp, ignore_errors=True)


def workers(cmds):
    """Run independent workers side by side; returns their stdout."""
    env = {**os.environ, "PYTHONUTF8": "1"}
    ps = [subprocess.Popen(list(map(str, c)), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                           errors="replace", env=env) for c in cmds]
    done = [p.communicate() for p in ps]
    for p, (_, err) in zip(ps, done):
        if p.returncode:
            print(err[-1500:])
            die("a worker failed")
    return [out for out, _ in done]


def pick_take(takes):
    """takes: [{score, spread}]. Clear first; among takes about as clear as the best one, the widest melody wins."""
    top = max(t["score"] for t in takes)
    clear = [i for i, t in enumerate(takes) if t["score"] >= top - 0.04]
    return max(clear, key=lambda i: takes[i]["spread"])


def cmd_act(lst: L, numbers=()):
    d = lst.data()
    lines = all_lines(d)
    for n in numbers:
        if not 1 <= n <= len(lines):
            die(f"line {n} does not exist (1..{len(lines)})")
    for x in lines:
        if x.get("emotion") and x["emotion"] not in EMOTIONS:
            die(f"emotion is one of {sorted(EMOTIONS)}")
    if "TODO" in json.dumps(lines):
        die("listing.json still has TODO lines")
    lst.voice.mkdir(parents=True, exist_ok=True)
    target = [lst.voice / voice_name(i, ln, d["voice"]) for i, ln in enumerate(lines)]
    todo = [n - 1 for n in numbers] or [i for i, f in enumerate(target) if not f.exists()]
    if todo:
        tmp = lst.build / "takes"
        tmp.mkdir(parents=True, exist_ok=True)
        jobs = [(i, tmp / f"l{i + 1:02d}_{k}.wav") for i in todo for k in range(3 if lines[i].get("emotion") else 2)]
        n = min(3, len(jobs), max(1, (os.cpu_count() or 4) // 4))
        print(f"recording {len(jobs)} takes of {len(todo)} line(s), {n} at a time...", flush=True)
        cmds = []
        for a in range(n):
            f = tmp / f"jobs{a}.json"
            f.write_text(json.dumps([{"text": lines[i].get("tts") or lines[i]["text"], "voice": lines[i].get("voice") or d["voice"],
                                      "out": str(w), **({"temperature": 1.0} if lines[i].get("emotion") else {})}
                                     for i, w in jobs[a::n]], ensure_ascii=False), encoding="utf-8")
            cmds.append([voice_python(), ROOT / "scripts" / "tts_worker.py", f])
        workers(cmds)
        for i, w in jobs:
            voice_fx(w, lines[i])
        wavs = [w for _, w in jobs]
        print("listening to the takes...", flush=True)
        m = min(2, len(wavs))
        outs = workers([[WHISPER_PY, ROOT / "scripts" / "whisper_worker.py", *wavs[a::m]] for a in range(m)]
                       + [[voice_python(), ROOT / "scripts" / "expressive.py", "--spread", *wavs]])
        heard = {Path(x["file"]).name: x["text"] for o in outs[:-1] for x in map(json.loads, filter(lambda t: t.startswith("{"), o.splitlines()))}
        spread = json.loads(outs[-1].splitlines()[-1])
        for i in todo:
            ln = lines[i]
            spoken = re.sub(r"\[[^\]]*\]", "", ln.get("tts") or ln["text"])
            mine = [w for k, w in jobs if k == i]
            takes = [{"score": max(score(spoken, heard[w.name])[0], score(ln["text"], heard[w.name])[0]), "spread": spread[w.name]} for w in mine]
            b = pick_take(takes)
            shutil.copy(mine[b], target[i])
            flag = "  <- LISTEN" if takes[b]["score"] < 0.9 else ""
            print(f"line {i + 1:2d} {ln.get('emotion', '-'):7s} take {b}  clear {takes[b]['score']:.2f}  melody {takes[b]['spread']:4.1f} st  {heard[mine[b].name]}{flag}")
        (lst.build / "check.json").unlink(missing_ok=True)
    cmd_tts(lst)  # all present now: drops stale wavs and prints the total


# ---------------------------------------------------------------- build
def icon_names():
    return set(re.findall(r"^  (\w+):", (ROOT / "src" / "Icons.tsx").read_text(encoding="utf-8"), re.M))


def photo_size(p: Path):
    try:
        from PIL import Image
        with Image.open(p) as im:
            return list(im.size)
    except ImportError:
        r = subprocess.run([str(FFMPEG_DIR / "ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(p)], capture_output=True, text=True)
        return [int(x) for x in r.stdout.strip().split(",")]


def build_map(lst: L, d):
    pl = d["place"]
    pr = Proj(pl["pin"])
    E = load_osm(lst)
    area = pl.get("areaWards", [])
    wards, pin_ward = [], None
    for e in E:
        t = e.get("tags", {})
        if e["type"] == "relation" and t.get("admin_level") == "6":
            rs = []
            for r in rings(e):
                pts = [pr.xy(*p) for p in r]
                h = len(pts) // 2  # a closed ring has equal ends: simplify each half
                rs.append(dp(pts[: h + 1], 8)[:-1] + dp(pts[h:], 8))
            rs = [r for r in rs if len(r) > 3]
            if not rs:
                continue
            name = ward_name(t)
            wards.append({"name": name, "gv": name in area, "rings": rs})
            if any(inside((0, 0), r) for r in rs):
                pin_ward = name
    for k, w in enumerate([w for w in wards if w["gv"]]):
        w["tint"] = WARD_TINTS[k % len(WARD_TINTS)]
    missing = [n for n in area if n not in {w["name"] for w in wards}]
    if missing:
        errors.append(f"place.areaWards not found in OSM: {missing} (see `osm` output for names)")
    if pin_ward and area and pin_ward not in area:
        errors.append(f"the pin is in ward '{pin_ward}', which is not in place.areaWards")
    cls = {"motorway": 0, "trunk": 0, "primary": 1, "secondary": 2, "tertiary": 3}
    roads = [{"c": cls[e["tags"]["highway"]], "p": dp([pr.xy(g["lat"], g["lon"]) for g in e["geometry"]], 4)}
             for e in E if e["type"] == "way" and e.get("tags", {}).get("highway") in cls]
    water = [dp([pr.xy(g["lat"], g["lon"]) for g in e["geometry"]], 6)
             for e in E if e["type"] == "way" and e.get("tags", {}).get("waterway") in ("river", "canal")]
    # the street of the address: same-named ways near the pin; prefer ways along the numbered address nodes
    st = pl.get("address", {}).get("street", "")
    street = []
    if st:
        cand = [[pr.xy(g["lat"], g["lon"]) for g in e["geometry"]] for e in E
                if e["type"] == "way" and e.get("tags", {}).get("name", "").endswith(st)
                and e["tags"].get("highway") not in ("service", "footway", "path", "steps", None)]
        cand = [c for c in cand if min(math.hypot(*p) for p in c) < 2500]
        addr = [pr.xy(*center(e)) for e in E if st in e.get("tags", {}).get("addr:street", "")
                and e["tags"].get("addr:housenumber", "").isdigit()]
        if len(addr) >= 10:
            near = lambda p: min(math.hypot(p[0] - a[0], p[1] - a[1]) for a in addr) < 45  # noqa: E731
            sel = [c for c in cand if sum(near(p) for p in c) >= 0.6 * len(c)]
            cand = sel or cand
        street = [dp(c, 2) for c in cand]
        if not street:
            errors.append(f"street '{st}' not found near the pin")
    # POIs
    named = []
    for e in E:
        t = e.get("tags", {})
        if t.get("name"):
            p = pr.xy(*center(e))
            named.append((t["name"], kind_of(t), p, math.hypot(*p) / 1000))
    pois = []

    def pick(spec, role):
        if "match" in spec:
            # a real POI (mall, market, ...) beats a road or bridge that only carries the name
            hits = sorted([x for x in named if spec["match"].lower() in x[0].lower()], key=lambda x: (x[1] is None, x[3]))
        else:
            hits = sorted([x for x in named if x[1] == spec.get("kind")], key=lambda x: x[3])
        if not hits:
            errors.append(f"{role} not found in OSM: {spec}")
            return None
        n, _, p, km = hits[0]
        return {"name": n, "label": spec.get("label", n), "chip": spec.get("chip", spec.get("label", n)),
                "icon": spec.get("icon", spec.get("kind", "pin")), "p": p, "km": round(km, 1)}

    for spec in pl.get("pois", []):
        x = pick(spec, "poi")
        if x:
            pois.append(x)
    near = pick(pl["near"], "place.near") if pl.get("near") else None
    return {"pinWard": pin_ward, "wards": wards, "roads": roads, "water": water, "street": street,
            "pois": pois, "near": near}


def fit(pts, region):
    """Camera {x,y,z} that fits points (metres) into a screen region (x0, y0, x1, y1)."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    w, h = max(xs) - min(xs) or 1, max(ys) - min(ys) or 1
    x0, y0, x1, y1 = region
    z = min((x1 - x0) / w, (y1 - y0) / h)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return {"x": round(cx - ((x0 + x1) / 2 - 540) / z, 1), "y": round(cy - ((y0 + y1) / 2 - 960) / z, 1), "z": round(z, 4)}


def pin_at(sx, sy, z):
    return {"x": round(-(sx - 540) / z, 1), "y": round(-(sy - 960) / z, 1), "z": z}


def mouth_track(p: Path, frames: int):
    """Loudness of a voice wav as one digit (0-9) per video frame: drives the mouth of the duo characters."""
    import array
    with wave.open(str(p)) as w:
        rate, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width != 2:
        return ""
    a = array.array("h", raw)[::ch]
    step = rate / FPS
    rms = []
    for k in range(frames):
        part = a[int(k * step):int((k + 1) * step)]
        rms.append(math.sqrt(sum(v * v for v in part) / len(part)) if len(part) else 0)
    top = sorted(rms)[int(len(rms) * 0.92)] or 1
    return "".join(str(min(9, int(9 * min(1, v / top)))) for v in rms)


def duo_backgrounds(lst: L, photos):
    """Small pre-blurred 9:16 copies of the photos: cheaper than a CSS blur on every frame."""
    out = lst.public / "bg"
    out.mkdir(parents=True, exist_ok=True)
    for name in sorted(set(photos)):
        src, dst = lst.img / name, out / (Path(name).stem + ".jpg")
        if src.exists() and (not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime):
            subprocess.run([str(FFMPEG_DIR / "ffmpeg"), "-v", "error", "-y", "-i", str(src), "-vf",
                            "scale=270:480:force_original_aspect_ratio=increase,crop=270:480,gblur=sigma=22",
                            "-frames:v", "1", "-q:v", "2", str(dst)], check=True)


def cmd_build(lst: L):
    d = lst.data()
    duo = d.get("style") == "duo"
    if d.get("style") not in (None, "duo"):
        errors.append(f"style '{d['style']}' unknown (leave it out, or \"duo\")")
    icons = icon_names()
    left = lst.json.read_text(encoding="utf-8").count('"TODO')
    if left:
        die(f"listing.json still has {left} TODO value(s): fill them first")
    # the duo look shows a map only in 3D clips and in a hook without photos and without a door
    needs_map = any(s.get("kind") in ("area", "location", *CLIP_KINDS) or (s.get("kind") == "end" and not duo)
                    or (duo and s.get("kind") == "hook" and s.get("photos") == [] and not s.get("door")) for s in d["sections"])
    if needs_map and not isinstance(d.get("place", {}).get("pin"), list):
        die("place.pin missing")
    # ---- timeline
    lines, li = [], 0
    for si, s in enumerate(d["sections"]):
        if s.get("kind") not in KINDS:
            errors.append(f"section {si + 1}: kind '{s.get('kind')}' is not one of {sorted(KINDS)}")
        if not s.get("lines"):
            errors.append(f"section {si + 1}: no lines")
        s["_lines"] = []
        for ln in s.get("lines", []):
            f = lst.voice / voice_name(li, ln, d["voice"])
            if not f.exists():
                errors.append(f"line {li + 1}: no voice yet (python make.py tts {lst.slug})")
                sec = max(1.0, len(ln["text"]) / 15)
            else:
                sec = seconds(f)
            lines.append({"id": f"l{li + 1:02d}", "audio": f"voice/{f.name}", "text": ln["text"], "seconds": sec,
                          **({"who": ln["who"], "whoTone": ln.get("whoTone")} if ln.get("who") else {})})
            s["_lines"].append(li)
            li += 1
    if duo:
        cast = d.get("cast") or {}
        for who, c in cast.items():
            if c.get("char") not in CHARS or c.get("side") not in ("left", "right", "center"):
                errors.append(f"cast '{who}': needs char {sorted(CHARS)} and side left/right/center")
        flat = [ln for s in d["sections"] for ln in s.get("lines", [])]
        for n, (x, ln) in enumerate(zip(lines, flat), 1):
            if ln.get("who") not in cast:
                errors.append(f"line {n}: who '{ln.get('who')}' is not in cast")
            for part in (ln, ln.get("other") or {}, *(ln.get("others") or {}).values()):
                if part.get("mood", "smile") not in MOODS or part.get("pose", "idle") not in POSES:
                    errors.append(f"line {n}: mood is one of {sorted(MOODS)}, pose one of {sorted(POSES)}")
            for part in (ln, ln.get("other") or {}, *(ln.get("others") or {}).values()):
                if part.get("emote") and part["emote"] not in EMOTES:
                    errors.append(f"line {n}: emote is one of {sorted(EMOTES)}")
            x.update({k: ln[k] for k in ("mood", "pose", "other", "others", "bubble", "emote", "pause", "count", "overlap") if k in ln})
            f = lst.voice / Path(x["audio"]).name
            if f.exists():
                x["mouth"] = mouth_track(f, math.ceil(x["seconds"] * FPS))
    cur = LEAD
    for x in lines:
        x["dur"] = math.ceil(x["seconds"] * FPS)
        x["from"] = cur
        # overlap: the next speaker cuts in this many frames before the line ends
        cur += x["dur"] + (-x["overlap"] if x.get("overlap") else GAP) + round(30 * x.get("pause", 0))
    total = cur - GAP + TAIL
    secs = d["sections"]
    for i, s in enumerate(secs):
        s["start"] = 0 if i == 0 else lines[s["_lines"][0]]["from"] - 6 if s["_lines"] else 0
    for i, s in enumerate(secs):
        s["end"] = secs[i + 1]["start"] if i < len(secs) - 1 else total

    def line_at(i, p):
        x = lines[i]
        return round(x["from"] + x["dur"] * p)

    def word_at(s, phrase):
        want = norm_words(phrase)
        for i in s["_lines"]:
            x = lines[i]
            toks = x["text"].split()
            ws = [len(re.sub(r"[.,!?]", "", t)) + 1 + (4 if re.search(r"[.!?]$", t) else 2 if t.endswith(",") else 0)
                  for t in toks]
            tot, span = sum(ws), x["dur"] * 0.96
            nt = [norm_words(t) for t in toks]
            flat = [(k, w) for k, ts in enumerate(nt) for w in ts]
            for j in range(len(flat) - len(want) + 1):
                if [w for _, w in flat[j:j + len(want)]] == want:
                    k = flat[j][0]
                    return round(x["from"] + sum(ws[:k]) / tot * span)
        return None

    def resolve(s, at, what):
        if isinstance(at, str):
            f = word_at(s, at)
            if f is None:
                errors.append(f"section '{s.get('title')}': {what} at \"{at}\" - phrase not in its lines")
                return s["start"] + 10
            return f
        if isinstance(at, list):
            return line_at(s["_lines"][at[0]], at[1])
        if isinstance(at, (int, float)):
            a, b = lines[s["_lines"][0]]["from"], lines[s["_lines"][-1]]["from"] + lines[s["_lines"][-1]]["dur"]
            return round(a + (b - a) * at)
        return s["start"] + 10

    def chk_icon(name, where):
        if name not in icons:
            errors.append(f"{where}: icon '{name}' unknown. Icons: {', '.join(sorted(icons))}")

    def chk_photo(name, where):
        if not (lst.img / name).exists():
            errors.append(f"{where}: photo {name} not in img/")

    def chk_tone(t, where):
        if t and t not in TONES:
            errors.append(f"{where}: tone '{t}' unknown ({', '.join(sorted(TONES))})")

    # ---- map + places
    m = build_map(lst, d) if needs_map and lst.osm.exists() else None
    if needs_map and m is None:
        errors.append(f"no OSM data (python make.py osm {lst.slug})")
    pl = d["place"] if needs_map else {}
    sfx, fx = [], []
    out_secs = []
    loc_ev = None
    by_kind = {}
    for i, s in enumerate(secs):
        k = s.get("kind")
        by_kind.setdefault(k, i)
        where = f"section {i + 1} ({k})"
        chk_tone(s.get("tone"), where)
        if len(s.get("title", "")) > 24:
            errors.append(f"{where}: title longer than 24 characters, it will wrap to 2 lines")
        o = {"kind": k, "kicker": s.get("kicker", ""), "title": s.get("title", ""), "tone": s.get("tone"),
             "start": s["start"], "end": s["end"], "lines": s["_lines"]}
        if i:
            sfx.append(["whoosh", s["start"], 0.3])
        for key in ("photo", "pos", "zoom", "card", "layout", "cta", "frame", "chat", "accent", "step"):
            if key in s:
                o[key] = s[key]
        if "photo" in s:
            chk_photo(s["photo"], where)
        if k == "hook":
            o["photos"] = [] if duo and s.get("photos") == [] else s.get("photos") or sorted(p.name for p in lst.img.glob("*.jpg"))[:5]
            for p in o["photos"]:
                chk_photo(p, where)
            sfx += [["pop", 6 + n * 7, 0.25] for n in range(len(o["photos"]))]
            if duo and s.get("door"):
                o["door"] = s["door"]
            elif duo and not o["photos"]:
                if m is None:
                    errors.append(f"{where}: \"photos\": [] opens on the map, which needs place.pin and OSM data")
                else:  # one cross per area ward, same times as MapHook in Duo.tsx
                    n_w = sum(w["gv"] for w in m["wards"])
                    hits = [round(4 + n * (s["end"] - s["start"]) * 0.62 / max(1, n_w)) for n in range(n_w)]
                    sfx += [["pop", h, 0.25] for h in hits] + [["fx_boom", h + 3, 0.22] for h in hits]
                    fx += [{"type": "shake", "at": h + 3} for h in hits]
        if s.get("stamp") and k in ("hook",) + CLIP_KINDS:
            o["stamp"] = {**s["stamp"], "at": resolve(s, s["stamp"].get("at", 0.5), "stamp")}
            sfx.append(["ding", o["stamp"]["at"], 0.35])
        if k in CLIP_KINDS:
            o["clip"] = f"clip{i + 1}.mp4"
            # word-anchored moments inside the clip, in seconds from the section start
            s["_beats"] = {name: round((resolve(s, at, f"beat '{name}'") - s["start"]) / FPS, 2)
                           for name, at in (s.get("beats") or {}).items()}
            for name, sec in s["_beats"].items():
                if name in ("work", "center", "play", "pin", "routes"):
                    sfx.append(["pop", s["start"] + round(sec * FPS), 0.25])
            if k == "city3d" and s.get("mode", "far") not in ("far", "near"):
                errors.append(f"{where}: mode must be far or near")
            if k == "city3d" and not d.get("city"):
                errors.append(f"{where}: listing needs a \"city\" block (from, dests)")
        if k == "chat":
            # one bubble per line (its who/side/photo), shown when the line starts
            o["bubbles"] = []
            for ln, li in zip(s.get("lines", []), s["_lines"]):
                if ln.get("photo"):
                    chk_photo(ln["photo"], where)
                chk_tone(ln.get("whoTone"), where)
                at = lines[li]["from"]
                o["bubbles"].append({"text": ln["text"], "who": ln.get("who", ""), "tone": ln.get("whoTone"),
                                     "side": ln.get("side", "left"), "photo": ln.get("photo"),
                                     **({"locked": ln["locked"]} if ln.get("locked") else {}), "at": at})
                sfx.append(["pop", at, 0.3])
        if s.get("moves"):
            # camera pushes inside the photo: z = scale, x, y = 0..1 point of the whole photo brought to the centre
            o["moves"] = [{**mv, "at": resolve(s, mv.get("at"), "move")} for mv in s["moves"]]
        for key in ("stamps", "callouts", "items", "rows"):
            if key in s:
                o[key] = []
                for n, it in enumerate(s[key]):
                    f = resolve(s, it.get("at", 0.2 + 0.2 * n), key)
                    o[key].append({**it, "at": f})
                    if "icon" in it:
                        chk_icon(it["icon"], where)
                    chk_tone(it.get("tone"), where)
                    if key == "stamps":
                        chk_tone(it.get("color"), where)
                    sfx.append({"stamps": ["ding", f, 0.3], "callouts": ["pop", f, 0.25],
                                "items": ["click", f, 0.3], "rows": ["pop", f, 0.25]}[key])
        if "badge" in s:
            o["badge"] = {**s["badge"], "at": resolve(s, s["badge"].get("at", 0.8), "badge")}
            chk_icon(s["badge"].get("icon", "check"), where)
            sfx.append(["ding", o["badge"]["at"], 0.5])
        if ("callouts" in s or "moves" in s) and "photo" in s and (lst.img / s["photo"]).exists():
            o["photoSize"] = photo_size(lst.img / s["photo"])
        if "callouts" in s and "photo" in s and (lst.img / s["photo"]).exists():
            iw, ih = photo_size(lst.img / s["photo"])
            px, py = [float(v.rstrip("%")) / 100 for v in s.get("pos", "50% 50%").split()]
            fw, fh = s.get("frame", [900, 850])
            sc = max(fw / iw, fh / ih)
            for c in s["callouts"]:
                x = c["x"] * iw * sc - (iw * sc - fw) * px
                y = c["y"] * ih * sc - (ih * sc - fh) * py
                if not (20 <= x <= fw - 20 and 20 <= y <= fh - 20):
                    errors.append(f"{where}: callout '{c['text']}' falls outside the visible crop of {s['photo']}"
                                  f" (x,y are 0..1 of the whole photo; change them or `pos`)")
        if k == "location":
            ls = s["_lines"]

            def la(part, p, ls=ls):
                if len(ls) >= 2:
                    return line_at(ls[part], p)
                x = lines[ls[0]]
                q = 0.55 * p if part == 0 else 0.55 + 0.45 * p
                return round(x["from"] + x["dur"] * q)

            loc_ev = {"draw": [la(0, 0.05), la(0, 0.5)], "ward": la(0, 0.2), "label": [la(0, 0.3), la(0, 0.45)],
                      "pin": la(0, 0.4), "near": la(0, 0.75), "close": [la(1, 0.05), la(1, 0.25)],
                      "poi": la(1, 0.3), "foot": [la(1, 0.3), la(1, 0.45)], "hiFrom": [la(0, 0.15), la(0, 0.35)],
                      "hiTo": la(1, 0.9), "tintTo": la(0, 0.4), "closeCam": la(0, 0.35), "poiCam": [la(1, 0), la(1, 0.35)]}
            sfx.append(["pop", loc_ev["pin"] + 8, 0.4])
            if m:
                sfx += [["pop", loc_ev["poi"] + n * 10 + 12, 0.25] for n in range(len(m["pois"]))]
            if not s.get("chips") and m:
                km = lambda v: f"{v:.1f}".replace(".", ",")  # noqa: E731
                s["chips"] = ([{"icon": "pin", "text": pl.get("wardLabel", m["pinWard"] or ""), "at": la(0, 0.5)}]
                              + [{"icon": p["icon"], "text": f"{p['chip']} {km(p['km'])} km", "at": loc_ev["poi"] + 12 + n * 10}
                                 for n, p in enumerate(m["pois"])])
        if s.get("chips"):
            o["chips"] = []
            for n, c in enumerate(s["chips"]):
                chk_icon(c["icon"], where)
                f = c["at"] if isinstance(c.get("at"), int) and c["at"] > 1 else resolve(s, c.get("at", 0.2 + 0.15 * n), "chip")
                o["chips"].append({**c, "at": f})
            if len(o["chips"]) > 6:
                errors.append(f"{where}: more than 6 chips do not fit the card")
        if k == "end":
            o["lastLine"] = lines[s["_lines"][-1]]["from"]
            chk_icon((s.get("cta") or {}).get("icon", "chat"), where)
        if k == "drama":
            if not duo or s.get("look", "duel") not in ("duel", "sad"):
                errors.append(f"{where}: drama belongs to the duo style, look is duel or sad")
            o["look"] = s.get("look", "duel")
            if "warm" in s:
                o["warm"] = resolve(s, s["warm"], "warm")
        if duo and s.get("reveal"):
            rv = s["reveal"] if isinstance(s["reveal"], dict) else {"type": s["reveal"]}
            if rv.get("type") not in REVEALS or k != "photo":
                errors.append(f"{where}: reveal is for photo sections, one of {sorted(REVEALS)}")
            o["reveal"] = {"type": rv.get("type"), "at": resolve(s, rv["at"], "reveal") if "at" in rv else s["start"]}
            if s.get("door"):
                o["door"] = s["door"]
            if rv.get("type") == "door":
                at = o["reveal"]["at"]
                sfx += [["fx_riser", max(0, at - 27), 0.45], ["fx_boom", at, 0.4], ["fx_sparkle", at + 8, 0.4]]
                fx.append({"type": "shake", "at": at})
        for e in s.get("fx", []) if duo else []:
            if e.get("type") not in FX:
                errors.append(f"{where}: fx is one of {sorted(FX)}")
                continue
            f = resolve(s, e["at"], "fx") if "at" in e else s["start"]
            fx.append({**e, "at": f})
            sfx += [[name, max(0, f + dt), v] for name, dt, v in FX[e["type"]]]
        if duo and s.get("accent") and s["accent"] not in s.get("title", ""):
            errors.append(f"{where}: accent '{s['accent']}' is not part of the title")
        if duo and k not in DUO_KINDS:
            errors.append(f"{where}: kind not available in the duo style ({', '.join(sorted(DUO_KINDS))})")
        out_secs.append(o)
    for c in pl.get("pois", []):
        chk_icon(c.get("icon", "pin"), "place.pois")

    for x in lines:
        if x.get("count"):
            sfx.append(["fx_buzz", x["from"] + 4, 0.16])
        if x.get("pause"):
            end = x["from"] + x["dur"]
            sfx += [["fx_scratch", end, 0.4], ["fx_heart", end + 18, 0.6]] + ([["fx_heart", end + 38, 0.6]] if x["pause"] > 1.6 else [])

    # ---- cameras: auto fit, overridable per key in listing "camera"
    cams = {}
    if m:
        area_pts = [p for w in m["wards"] if w["gv"] for r in w["rings"] for p in r] or [[-2500, -2500], [2500, 2500]]
        cams["area"] = fit(area_pts, (60, 430, 1020, 1260))
        cams["close"] = pin_at(474, 883, 0.55)
        cams["poi"] = fit([[0, 0]] + [p["p"] for p in m["pois"]], (150, 520, 930, 1180)) if m["pois"] else cams["close"]
        cams["cta"] = pin_at(515, 851, 0.42)
        cams.update(d.get("camera", {}))
    ia, il, ie = by_kind.get("area"), by_kind.get("location"), by_kind.get("end")
    keys = []
    if cams:
        A, Cl, P, T = cams["area"], cams["close"], cams["poi"], cams["cta"]
        zz = lambda c, k: {**c, "z": round(c["z"] * k, 4)}  # noqa: E731
        a0 = lines[secs[ia]["_lines"][0]]["from"] if ia is not None else (secs[il]["start"] if il is not None else 0)
        keys = [[0, zz(A, 0.86)], [a0, A]]
        if ia is not None and ia + 1 < len(secs):
            keys.append([secs[ia + 1]["start"], zz(A, 1.17)])
        if loc_ev:
            keys += [[lines[secs[il]["_lines"][0]]["from"], zz(A, 1.25)], [loc_ev["closeCam"], Cl],
                     [loc_ev["poiCam"][0], zz(Cl, 1.127)], [loc_ev["poiCam"][1], P]]
            if il + 1 < len(secs):
                keys.append([secs[il + 1]["start"], P])
        if ie is not None:
            keys += [[lines[secs[ie]["_lines"][0]]["from"], zz(Cl, 0.545)], [out_secs[ie]["lastLine"], T]]
        keys.append([total, zz(T, 1.095)])
        keys.sort(key=lambda x: x[0])
    # tint / district highlight
    tint = None
    if loc_ev:
        t0 = lines[secs[ia]["_lines"][0]]["from"] if ia is not None else secs[il]["start"]
        tint = {"from": t0, "to": loc_ev["tintTo"]}
        if il + 1 < len(secs):
            loc_ev["hiEnd"] = secs[il + 1]["start"]
        else:
            loc_ev["hiEnd"] = total

    # ---- public dir (img, voice, audio) and photo sizes
    required = {"music.wav", *(name + ".wav" for name, _, _ in sfx if not name.startswith("fx_"))}
    missing_audio = sorted(f for f in required if not (lst.audio_assets / f).is_file())
    if missing_audio:
        die(f"missing audio in {lst.audio_assets}: {', '.join(missing_audio)}")
    lst.public.mkdir(parents=True, exist_ok=True)
    for src, dst in ((lst.audio_assets, lst.public / "audio"), (lst.img, lst.public / "img")):
        dst.mkdir(exist_ok=True)
        for f in src.iterdir():
            if src == lst.audio_assets and f.name not in required:
                continue
            t = dst / f.name
            if f.is_file() and (not t.exists() or t.stat().st_mtime < f.stat().st_mtime):
                shutil.copy2(f, t)

    synth = sorted({name for name, _, _ in sfx if name.startswith("fx_")})
    if synth:
        sys.path.insert(0, str(ROOT / "scripts"))
        import sfx as synth_sfx
        for name in synth:
            if not (lst.public / "audio" / f"{name}.wav").exists():
                synth_sfx.write(name, lst.public / "audio" / f"{name}.wav")
    if duo:
        duo_backgrounds(lst, [n for s in out_secs for n in [s.get("photo"), *s.get("photos", [])] if n])
    props = {"totalFrames": total, "lines": lines, "sections": out_secs, "map": m, "cams": keys, "loc": loc_ev,
             "tint": tint, "sfx": sorted(sfx, key=lambda x: x[1]),
             "place": {"pinLabel": pl.get("pinLabel", ""), "wardLabel": pl.get("wardLabel", ""),
                       "street": pl.get("address", {}).get("street", ""), "nearLabel": (pl.get("near") or {}).get("label", ""),
                       "nearIcon": (pl.get("near") or {}).get("icon", "pin"), "areaName": pl.get("areaName", "")}}
    if duo:
        props.update(style="duo", cast=cast, fx=sorted(fx, key=lambda e: e["at"]), **({"counter": d["counter"]} if d.get("counter") else {}))
    lst.props.write_text(json.dumps(props, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"props: {len(lines)} lines, {len(out_secs)} sections, {total} frames ({total / FPS:.1f}s)")
    if m:
        print(f"map: pin ward {m['pinWard']}, {sum(w['gv'] for w in m['wards'])} area wards")
        for p in m["pois"] + ([m["near"]] if m["near"] else []):
            print(f"  poi '{p['label']}' = OSM '{p['name']}' {p['km']} km  <- check the label matches this place")
        print("cams: " + json.dumps(cams, ensure_ascii=False))
    if errors:
        print("\n".join("PROBLEM: " + e for e in errors))
        sys.exit(2)
    for i, s in enumerate(secs):
        if s.get("kind") in CLIP_KINDS and m:
            clip3d(lst, d, m, i, s, (s["end"] - s["start"]) / FPS + 0.2)
    print("validation ok")


def clip3d(lst: L, d, m, i, s, dur):
    """The 3D clip shown by an area3d / city3d section: rendered into build/public/clip<n>.mp4 (silent), and again
    only when its scene or length changes. area3d = quick tour of the places near the room (scripts/area3d.py),
    city3d = city block map with trips and distances (scripts/city3d.py)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import area3d
    import city3d
    errs = []
    out = lst.build / f"clip{i + 1}"
    if s["kind"] == "area3d":
        area3d.prepare(lst, d, m, errs, inline=round(dur, 2), out=out)
    else:
        city3d.prepare(lst, d, s, s.get("_beats", {}), round(dur, 2), out, errs)
    if errs:
        die(f"section {i + 1} ({s['kind']}): " + "; ".join(errs))
    files = [f for f in ("index.html", "assets/show.js", "assets/area.js") if (out / f).exists()]
    motion = ROOT.parent / "skills" / "mv-maker" / "motion"
    inline = ROOT / "scripts" / "inline.mjs"
    local = all((motion / "node_modules" / name / "package.json").is_file()
                for name in ("three", "playwright-core"))
    renderer = inline.read_bytes() + (motion / "package-lock.json").read_bytes() if local else area3d.HF.encode()
    h = hashlib.sha256(renderer + b"".join((out / f).read_bytes() for f in files)).hexdigest()
    mp4, stamp = lst.public / f"clip{i + 1}.mp4", out / ".rendered"
    if mp4.exists() and stamp.exists() and stamp.read_text() == h:
        print(f"clip{i + 1} ({s['kind']}): unchanged")
        return
    print(f"clip{i + 1} ({s['kind']}): rendering {dur:.1f} s (1 worker, a few minutes)...")
    tmp = lst.build / f"clip{i + 1}_render.mp4"
    if local:
        ffmpeg = str(FFMPEG_DIR / "ffmpeg")
        subprocess.run(["node", str(inline), s["kind"], str(out),
                        str(tmp), ffmpeg], check=True)
        spikes, count = area3d.frame_spikes(tmp, ffmpeg)
        if spikes or abs(count - round(dur * FPS)) > 1:
            die(f"check clip {i + 1}: {count} frames, brightness spikes at {spikes[:8]}")
        print(f"{count} frames checked")
    else:
        area3d.render(out, tmp, str(FFMPEG_DIR / "ffmpeg"), strict=True)
    shutil.copy(tmp, mp4)
    stamp.write_text(h)


def key_frames(props):
    fr = []
    for s in props["sections"]:
        ats = [c["at"] for k in ("chips", "stamps", "callouts", "items", "rows") for c in s.get(k, [])]
        for k in ("badge", "stamp"):
            if s.get(k):
                ats.append(s[k]["at"])
        last = max(ats) + 14 if ats else (s["start"] + s["end"]) // 2
        fr.append(min(last, s["end"] - 4))
        if s["kind"] in ("location", "end"):
            fr.append((s["start"] + fr[-1]) // 2)
    return sorted(set(max(0, f) for f in fr))


def npx():
    return "npx.cmd" if os.name == "nt" else "npx"


def cmd_sheet(lst: L, frames=None):
    cmd_build(lst)
    props = json.loads(lst.props.read_text(encoding="utf-8"))
    frames = frames or key_frames(props)
    sd = lst.build / "stills"
    shutil.rmtree(sd, ignore_errors=True)
    sd.mkdir(parents=True)
    r = subprocess.run(["node", str(ROOT / "scripts" / "stills.mjs"), str(lst.props), str(lst.public), str(sd),
                        *map(str, frames)], cwd=ROOT)
    if r.returncode:
        die("still render failed")
    files = sorted(sd.glob("f*.jpg"), key=lambda p: int(p.stem[1:]))
    cols = 4
    rows = math.ceil(len(files) / cols)
    ff = FFMPEG_DIR / "ffmpeg"
    inputs = sum((["-i", str(f)] for f in files), [])
    pads = len(files)
    font = ""
    filt = "".join(f"[{i}:v]scale=360:640,drawtext=text='{files[i].stem[1:]}'{font}:x=8:y=8:fontsize=26:fontcolor=red:box=1:boxcolor=white[v{i}];"
                   for i in range(pads))
    filt += "".join(f"[v{i}]" for i in range(pads)) + f"xstack=inputs={pads}:layout=" + "|".join(
        f"{(i % cols) * 360}_{(i // cols) * 640}" for i in range(pads)) + ":fill=black[o]"
    out = lst.build / "sheet.jpg"
    subprocess.run([str(ff), "-hide_banner", "-loglevel", "error", "-y", *inputs, "-filter_complex", filt,
                    "-map", "[o]", "-q:v", "3", str(out)], check=True, capture_output=True)
    print(f"sheet: {out}  ({len(files)} frames, {cols}x{rows}; numbers = frame)")


def loudnorm(mp4: Path):
    """Two-pass loudnorm to -14 LUFS / -1.5 dBTP, video stream copied."""
    ff = str(FFMPEG_DIR / "ffmpeg")
    af = "loudnorm=I=-14:TP=-1.5:LRA=11"
    r = subprocess.run([ff, "-hide_banner", "-i", str(mp4), "-af", af + ":print_format=json", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    j = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    tmp = mp4.with_suffix(".tmp.mp4")
    meas = (f":measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
            f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", str(mp4), "-c:v", "copy", "-af",
                    af + meas + ",aresample=48000", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(mp4)
    print(f"loudnorm: {j['input_i']} LUFS -> -14")


def strip(mp4: Path, out: Path, n=32, cols=8):
    dur = probe(mp4)["seconds"]
    subprocess.run([str(FFMPEG_DIR / "ffmpeg"), "-v", "error", "-y", "-i", str(mp4), "-vf",
                    f"fps={n / dur:.6f},scale=230:-2,tile={cols}x{n // cols}", "-frames:v", "1", "-q:v", "3", str(out)], check=True)


def probe(mp4: Path):
    r = subprocess.run([str(FFMPEG_DIR / "ffprobe"), "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                        "-of", "json", str(mp4)], capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    v = next((x for x in j["streams"] if x["codec_type"] == "video"), {})
    return {"seconds": float(j["format"]["duration"]), "size": (v.get("width"), v.get("height")),
            "audio": any(x["codec_type"] == "audio" for x in j["streams"])}


def verify(mp4: Path, seconds_expected, size):
    """Length, size, sound level and black stretches of the finished file."""
    ff = str(FFMPEG_DIR / "ffmpeg")
    p, bad = probe(mp4), []
    if abs(p["seconds"] - seconds_expected) > 0.5:
        bad.append(f"length {p['seconds']:.1f}s, expected {seconds_expected:.1f}s")
    if p["size"] != size:
        bad.append(f"size {p['size']}, expected {size}")
    if not p["audio"]:
        bad.append("no sound")
    a = subprocess.Popen([ff, "-hide_banner", "-i", str(mp4), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"],
                         stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    v = subprocess.run([ff, "-hide_banner", "-i", str(mp4), "-vf", "scale=270:-2,blackdetect=d=0.1:pix_th=0.05", "-an", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    log = a.communicate()[1]
    lufs, peak = (re.findall(k + r":\s+(-?[\d.]+|-inf)", log) for k in ("I", "Peak"))
    if p["audio"] and (not lufs or abs(float(lufs[-1]) + 14) > 1):
        bad.append(f"loudness {lufs[-1] if lufs else '?'} LUFS, expected -14")
    if peak and float(peak[-1]) > -0.9:
        bad.append(f"peak {peak[-1]} dBFS")
    bad += [f"black picture at {t}s" for t in re.findall(r"black_start:([\d.]+)", v)]
    for b in bad:
        print("PROBLEM:", b)
    print(f"file check: {'ok' if not bad else str(len(bad)) + ' problem(s)'}  {p['size'][0]}x{p['size'][1]}  {p['seconds']:.1f}s  "
          f"{lufs[-1] if lufs else '?'} LUFS")
    return not bad


def cmd_render(lst: L, draft=False):
    cmd_build(lst)
    lst.out.mkdir(exist_ok=True)
    mp4 = lst.out / f"{lst.slug}{'_nhap' if draft else ''}.mp4"
    r = subprocess.run([npx(), "remotion", "render", "src/index.ts", "Listing", str(mp4), f"--props={lst.props}",
                        f"--public-dir={lst.public}", "--log=error", *(["--scale=0.75"] if draft else [])], cwd=ROOT)
    if r.returncode:
        die("render failed")
    loudnorm(mp4)
    if draft:
        strip(mp4, lst.build / "draft.jpg")
        print(f"strip: {lst.build / 'draft.jpg'}  (32 frames, 8 per row)")
    total = json.loads(lst.props.read_text(encoding="utf-8"))["totalFrames"] / FPS
    if not verify(mp4, total, (810, 1440) if draft else (1080, 1920)):
        sys.exit(1)
    print(f"done: {mp4}")


def cmd_area3d(lst: L, do_render=False):
    sys.path.insert(0, str(ROOT / "scripts"))
    import area3d
    d = lst.data()
    if not d["place"].get("pin"):
        die("place.pin missing (python make.py locate)")
    if not lst.osm.exists():
        cmd_osm(lst)
    m = build_map(lst, d)
    out, show = area3d.prepare(lst, d, m, errors)
    if errors:
        for e in errors:
            print("PROBLEM:", e)
        die(f"{len(errors)} problem(s), fix listing.json")
    area3d.sheet(out, show, lst.build / "area3d_sheet.jpg")
    if do_render:
        lst.out.mkdir(exist_ok=True)
        mp4 = lst.out / f"{lst.slug}-3d.mp4"
        area3d.render(out, mp4, str(FFMPEG_DIR / "ffmpeg"))
        loudnorm(mp4)
        print(f"done: {mp4}")


def main():
    if sys.argv[1:] and sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__)
        return
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    cmd, lst = sys.argv[1], L(sys.argv[2])
    rest = sys.argv[3:]
    if cmd == "new":
        cmd_new(lst, rest[0] if rest else "listing")
    elif cmd == "photos":
        cmd_photos(lst, rest)
    elif cmd == "act":
        cmd_act(lst, [int(x) for x in rest])
    elif cmd == "draft":
        cmd_render(lst, draft=True)
    elif cmd == "locate":
        cmd_locate(lst)
    elif cmd == "osm":
        cmd_osm(lst, force="--force" in rest)
    elif cmd == "tts":
        cmd_tts(lst)
    elif cmd == "check":
        cmd_check(lst)
    elif cmd == "retake":
        cmd_retake(lst, int(rest[0]), int(rest[1]) if len(rest) > 1 else 4)
    elif cmd == "build":
        cmd_build(lst)
    elif cmd == "sheet":
        cmd_sheet(lst, [int(x) for x in rest] or None)
    elif cmd == "render":
        cmd_render(lst)
    elif cmd == "area3d":
        cmd_area3d(lst, do_render="--render" in rest)
    elif cmd == "go":
        cmd_tts(lst)
        cmd_sheet(lst)
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
