"""3D diorama cut of a listing: a watercolour paper map of the real area with miniature models.

make.py builds the OSM map (metres around the pin) and calls `prepare()`, which lays the scene out, writes a
HyperFrames project into build/area3d/ and returns it; `render()` renders it and checks every frame.
Standard library only. The page itself is area3d/template.html (Three.js + GSAP, run by HyperFrames).
"""
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "area3d"
HF = "hyperframes@0.10.15"

UNIT = 200.0            # metres per scene unit
KNEE, FAR = 1500.0, 0.45  # beyond KNEE metres, distances shrink to FAR
MAX_STOPS = 5
# listing icons / OSM kinds -> 3D model in the template
MODEL = {"mall": "mall", "supermarket": "supermarket", "market": "market", "school": "school",
         "plane": "airport", "airport": "airport", "hospital": "hospital", "park": "park",
         "station": "station", "court": "court"}
# building-level feature icons -> short tag text, in order of priority (room furniture is not a building tag)
FEATURE_TEXT = {"elevator": "Thang máy", "finger": "Vân tay", "sun": "Nước nóng NLMT", "solar": "Nước nóng NLMT",
                "scooter": "Chỗ để xe", "washer": "Máy giặt chung", "clock": "Giờ giấc tự do", "line": "Sân phơi"}


def warp(p):
    x, y = p
    r = math.hypot(x, y)
    if r > KNEE:
        s = (KNEE + (r - KNEE) * FAR) / r
        x, y = x * s, y * s
    return [x / UNIT, y / UNIT]


def r3(v):
    return [round(c, 3) for c in v]


def model_of(icon):
    return MODEL.get(icon, "generic")


# ---------------------------------------------------------------- layout
def place_stops(stops):
    """Nudge models apart: each model keeps clear of the home building, the other models and every label
    (labels lie 1.05 units in front of their model). Returns the list of moves in units."""
    def push(a, b, need):
        dx, dz = a[0] - b[0], a[1] - b[1]
        d = math.hypot(dx, dz) or 1e-6
        if d >= need:
            return False
        k = (need - d) / d
        a[0] += dx * k
        a[1] += dz * k
        return True

    for _ in range(80):
        moved = False
        for s in stops:
            p = s["at"]
            moved |= push(p, [0.0, 0.0], 2.4)          # the building and its court
            moved |= push(p, [0.0, 1.05], 1.7)         # the home label
            for o in stops:
                if o is s:
                    continue
                moved |= push(p, o["at"], 1.55)
                moved |= push(p, [o["at"][0], o["at"][1] + 1.05], 1.25)
        if not moved:
            break


def order_stops(stops):
    """Nearest-next tour from home, the farthest place last (a long flight makes a good finale)."""
    if not stops:
        return stops
    far = max(stops, key=lambda s: math.hypot(*s["at"]))
    rest = [s for s in stops if s is not far]
    tour, cur = [], [0.0, 0.0]
    while rest:
        nxt = min(rest, key=lambda s: math.hypot(s["at"][0] - cur[0], s["at"][1] - cur[1]))
        tour.append(nxt)
        rest.remove(nxt)
        cur = nxt["at"]
    return tour + [far]


def schedule(stops):
    """Camera keys {t, pos, tgt, ease} and every timed event, all in seconds."""
    keys = []

    def key(t, pos, tgt, ease=True):
        keys.append({"t": round(t, 3), "pos": r3(pos), "tgt": r3(tgt), "ease": ease})

    home_arrive, home_hold = 3.6, 1.9
    key(0, [-1.8, 16, 12.5], [-1.8, 0, -1.2], False)
    key(1.6, [-1.6, 14.8, 11.6], [-1.5, 0, -1.2], False)
    hp, ht = [-0.55, 2.7, 4.6], [0.05, 0.7, 0.4]
    key(home_arrive, hp, ht)
    key(home_arrive + home_hold, [hp[0] + 0.45, hp[1], hp[2] - 0.2], ht, False)
    t, cur = home_arrive + home_hold, [0.0, 0.0]
    whoosh, dips = [], []
    for s in stops:
        x, z = s["at"]
        d = math.hypot(x - cur[0], z - cur[1])
        fly = min(3.8, max(2.2, 1.5 + 0.22 * d))
        arrive = t + fly
        far = d > 6
        if far:
            mx, mz = (cur[0] + x) / 2, (cur[1] + z) / 2
            key(arrive - 1.6, [mx + 1.0, 6.5, mz + 6.5], [mx - 1.0, 0, mz + 0.5])
            whoosh.append(round(t + 0.2, 2))
            dips.append([round(t + 0.2, 2), round(arrive - 0.5, 2)])
            pos, tgt = [x - 0.6, 2.9, z + 4.0], [x + 0.1, 0.3, z + 0.5]
        else:
            pos, tgt = [x - 0.3, 2.6, z + 3.6], [x, 0.25, z + 0.55]
        hold = 2.1 if s["model"] == "airport" else 1.3
        key(arrive, pos, tgt)
        key(arrive + hold, [pos[0] + 0.35, pos[1] - 0.05, pos[2] - 0.2], tgt, False)
        s["arrive"] = round(arrive, 3)
        s["route"] = [round(max(t, arrive - 2.4), 3), round(arrive - 0.6, 3)]
        t, cur = arrive + hold, s["at"]
    # back home over the map, then a slow turn around the building
    d = math.hypot(*cur)
    back = min(3.0, max(2.2, 1.4 + 0.2 * d))
    if d > 4:
        key(t + back * 0.55, [cur[0] / 2 - 2.5, 7, cur[1] / 2 + 5], [cur[0] / 4, 0, cur[1] / 4])
        whoosh.append(round(t + 0.2, 2))
        dips.append([round(t + 0.2, 2), round(t + back - 0.4, 2)])
    orbit0 = t + back + 0.6
    orbit1 = orbit0 + 3.8
    key(orbit0, [-1.5, 4.1, 3.7], [0, 0.45, 0.15])
    key(orbit1, [1.3, 4.1, 3.7], [0, 0.45, 0.15], False)
    end = orbit1
    dur = end + 4.6
    key(dur, [2.4, 4.8, 5.8], [0, 0.4, 0])
    return {"keys": keys, "home": {"arrive": home_arrive}, "orbit": [round(orbit0, 3), round(orbit1, 3)],
            "end": round(end, 3), "dur": round(dur, 2), "whoosh": whoosh, "dips": dips}


def schedule_inline(stops, dur, opening_orbit=False):
    """Dive to the room or orbit it first, then visit nearby places and show all routes.
    No hook, tags or end card.
    Drops the stops that do not fit and returns (schedule, kept stops)."""
    keys = []

    def key(t, pos, tgt, ease=True):
        keys.append({"t": round(t, 3), "pos": r3(pos), "tgt": r3(tgt), "ease": ease})

    home_arrive, home_hold, final = min(1.7, 0.2 * dur), min(0.7, 0.08 * dur), min(1.9, 0.2 * dur)
    if opening_orbit:
        home_arrive, home_hold = 0, min(3.8, 0.36 * dur)
    n = max(1, min(len(stops), int((dur - home_arrive - home_hold - final) // 1.1)))
    stops = order_stops(sorted(stops, key=lambda s: math.hypot(*s["at"]))[:n])
    per = (dur - home_arrive - home_hold - final) / n
    fly, hold = per * 0.62, per * 0.38
    if opening_orbit:
        for i in range(5):
            angle = (i - 2) * math.pi / 8
            key(home_hold * i / 4, [4.6 * math.sin(angle), 3.2, 4.6 * math.cos(angle)],
                [0, 0.7, 0], False)
    else:
        key(0, [-1.8, 16, 12.5], [-1.8, 0, -1.2], False)
        hp, ht = [-0.55, 2.7, 4.6], [0.05, 0.7, 0.4]
        key(home_arrive, hp, ht)
        key(home_arrive + home_hold, [hp[0] + 0.3, hp[1], hp[2] - 0.15], ht, False)
    t, cur = home_arrive + home_hold, [0.0, 0.0]
    for s in stops:
        x, z = s["at"]
        d = math.hypot(x - cur[0], z - cur[1])
        arrive = t + fly
        if d > 6:
            mx, mz = (cur[0] + x) / 2, (cur[1] + z) / 2
            key(t + fly * 0.5, [mx + 1.0, 6.0, mz + 6.0], [mx - 0.5, 0, mz + 0.5])
            pos, tgt = [x - 0.6, 3.0, z + 4.6], [x + 0.1, 0.3, z + 1.25]
        else:
            pos, tgt = [x - 0.3, 2.7, z + 4.2], [x, 0.25, z + 1.2]
        key(arrive, pos, tgt)
        key(arrive + hold, [pos[0] + 0.25, pos[1] - 0.05, pos[2] - 0.15], tgt, False)
        s["arrive"] = round(arrive, 3)
        s["route"] = [round(t, 3), round(arrive - 0.15, 3)]
        t, cur = arrive + hold, s["at"]
    xs = [0.0] + [s["at"][0] for s in stops]
    zs = [0.0] + [s["at"][1] for s in stops]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    span = max(max(xs) - min(xs), (max(zs) - min(zs)) * 0.75, 4)
    key(t + final * 0.75, [cx - 0.5, 1.15 * span + 3, cz + 0.85 * span + 4], [cx, 0, cz - 0.3])
    key(dur, [cx - 0.3, 1.2 * span + 3.2, cz + 0.9 * span + 4.2], [cx, 0, cz - 0.3], False)
    return ({"keys": keys, "home": {"arrive": home_arrive}, "end": round(dur + 99, 3), "dur": round(dur, 3),
             "whoosh": [], "dips": []}, stops)


# ---------------------------------------------------------------- content
def listing_text(d):
    return " ".join(ln.get("text", "") for s in d["sections"] for ln in s.get("lines", [])).lower()


def feature_tags(d, cfg):
    if cfg.get("features") is not None:
        return list(cfg["features"])[:3]
    icons = {it.get("icon", "") for s in d["sections"] for k in ("items", "chips", "callouts", "rows") for it in s.get(k, [])}
    for s in d["sections"]:
        if s.get("badge"):
            icons.add(s["badge"].get("icon", ""))
    out = []
    for ic, txt in FEATURE_TEXT.items():
        if ic in icons and txt not in out:
            out.append(txt)
    return out[:3]


def end_card(d):
    costs = next((s for s in d["sections"] if s["kind"] == "costs"), None)
    endsec = next((s for s in d["sections"] if s["kind"] == "end"), None)
    rows = [{"name": r["name"], "price": r["price"], "unit": r.get("unit", "")} for r in (costs or {}).get("rows", [])]
    badge = (costs or {}).get("badge", {}).get("text", "")
    cta = (endsec or {}).get("cta") or {}
    return {"title": (costs or {}).get("title", "Chi phí rõ ràng") if rows else "Xem phòng ngay",
            "rows": rows, "free": badge[:1].upper() + badge[1:].lower() if badge else "",
            "cta": cta.get("title", "Inbox xem phòng"), "addr": cta.get("address", "")}


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def km_text(km, approx=False):
    return f"{'khoảng' if approx else 'cách'} {str(km).replace('.', ',')} km"


# ---------------------------------------------------------------- project
def prepare(lst, d, m, errors, inline=None, out=None):
    """Lay the scene out from listing.json + the OSM map and write build/area3d/. Returns (dir, show).
    inline=<seconds>: the quick tour used as a section of the listing video (build/area3d_inline/, no sound)."""
    pl = d["place"]
    cfg = d.get("area3d", {})
    approx = bool(pl.get("approx"))
    stops = []
    for p in m["pois"][:MAX_STOPS]:
        stops.append({"model": model_of(p["icon"]), "title": p["label"], "sub": km_text(p["km"], approx), "tag": cfg.get("distanceFrom", "từ phòng trọ"),
                      "at": warp(p["p"]), "real": warp(p["p"]), "km": p["km"]})
    if not stops:
        errors.append("area3d: place.pois is empty - nothing to fly to")
    place_stops(stops)
    for s in stops:
        mv = math.hypot(s["at"][0] - s["real"][0], s["at"][1] - s["real"][1]) * UNIT
        if mv > 400:
            print(f"area3d: '{s['title']}' moved {mv:.0f} m on the map to make room (its label keeps the real {s['km']} km)")
    if inline:
        orbit = cfg.get("openingOrbit", False)
        if not isinstance(orbit, bool):
            errors.append("area3d.openingOrbit must be true or false")
        sch, stops = schedule_inline(stops, inline, orbit is True)
    else:
        stops = order_stops(stops)
        sch = schedule(stops)
    text = listing_text(d)
    feats = [] if inline else feature_tags(d, cfg)
    lift = any("Thang" in f for f in feats) or "thang máy" in text
    solar = any("NLMT" in f for f in feats) or "mặt trời" in text
    near = m.get("near")
    slots = [[-0.72, 0.5], [0.6, 0.6], [-0.72, -0.3]]
    o0 = sch.get("orbit", [0])[0]
    features = [{"text": f, "at": slots[i], "t": round(o0 + 0.2 + 0.65 * i, 3)} for i, f in enumerate(feats)]
    xs = [0.0] + [s["at"][0] for s in stops]
    zs = [0.0] + [s["at"][1] for s in stops]
    ext = [math.floor(min(xs) - 4), math.ceil(max(xs) + 4.5), math.floor(min(zs) - 7), math.ceil(max(zs) + 5)]
    district = [[r3(warp(p)) for p in ring] for w in m["wards"] if w["gv"] for ring in w["rings"]]
    num = pl.get("address", {}).get("number", "")
    show = {
        "dur": sch["dur"], "keys": sch["keys"], "dips": sch["dips"], "end": sch["end"],
        "home": {"title": cfg.get("homeTitle", f"Phòng trọ {num}".strip()), "sub": pl.get("pinLabel", ""),
                 "tag": cfg.get("homeTag", (near or {}).get("label", pl.get("wardLabel", ""))), "arrive": sch["home"]["arrive"]},
        "building": {"floors": int(cfg.get("floors", 5)), "lift": lift, "solar": solar, "number": num},
        "near": {"model": model_of(near["icon"]), "at": [1.15, -0.35]} if near else None,
        "stops": [{k: (r3(v) if k == "at" else v) for k, v in s.items() if k not in ("real", "km")} for s in stops],
        "features": features,
        "areaName": pl.get("areaName", ""),
        "ext": ext,
    }
    area = {
        "roads": [], "water": [], "street": [], "district": district,
    }
    inside = lambda q: ext[0] - 1 <= q[0] <= ext[1] + 1 and ext[2] - 1 <= q[1] <= ext[3] + 1  # noqa: E731
    for r in m["roads"]:
        pts = [r3(warp(q)) for q in r["p"]]
        if len(pts) > 1 and any(inside(q) for q in pts):
            area["roads"].append({"c": r["c"], "p": pts})
    for key in ("water", "street"):
        for ln in m[key]:
            pts = [r3(warp(q)) for q in ln]
            if any(inside(q) for q in pts):
                area[key].append(pts)

    hook = {"kicker": cfg.get("kicker", f"phòng trọ {pl.get('areaName', '')}".strip()),
            "title": cfg.get("title", "Đi đâu cũng gần"), "sub": pl.get("pinLabel", "")}
    endc = end_card(d)
    for label, val, lim in () if inline else (("area3d.title", hook["title"], 15), ("place.pinLabel", hook["sub"], 30)):
        if len(val) > lim:
            errors.append(f"{label} '{val}' is longer than {lim} characters - it will not fit the hook card")

    out = out or lst.build / ("area3d_inline" if inline else "area3d")
    (out / "assets").mkdir(parents=True, exist_ok=True)
    for f in ("hyperframes.json", "package.json"):
        shutil.copy(TEMPLATE / f, out / f)
    (out / "meta.json").write_text(json.dumps({"id": f"{lst.slug}-3d", "name": f"{lst.slug}-3d"}, indent=2), encoding="utf-8")
    if not inline:
        for f in ("music.wav", "whoosh.wav"):
            shutil.copy2(lst.audio_assets / f, out / "assets" / f)
    (out / "assets" / "area.js").write_text("window.AREA = " + json.dumps(area, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    (out / "assets" / "show.js").write_text("window.SHOW = " + json.dumps(show, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

    rows = "\n".join(f'          <div class="row"><span>{esc(r["name"])}</span><span>{esc(r["price"])} <small>{esc(r["unit"])}</small></span></div>'
                     for r in endc["rows"])
    sfx = "\n".join(f'      <audio id="sfx-{i}" class="clip" src="assets/whoosh.wav" data-start="{t}" data-duration="0.45" '
                    f'data-track-index="{3 + i}" data-volume="0.55"></audio>' for i, t in enumerate(sch["whoosh"]))
    html = (TEMPLATE / "template.html").read_text(encoding="utf-8")
    subs = {"DUR": sch["dur"], "END_START": sch["end"], "END_DUR": round(sch["dur"] - sch["end"], 2),
            "HOOK_KICKER": esc(hook["kicker"]), "HOOK_TITLE": esc(hook["title"]), "HOOK_SUB": esc(hook["sub"]),
            "END_TITLE": esc(endc["title"]), "END_ROWS": rows,
            "END_FREE": esc(endc["free"]), "END_CTA": esc(endc["cta"]), "END_ADDR": esc(endc["addr"]), "SFX": sfx}
    for k, v in subs.items():
        html = html.replace("{{" + k + "}}", str(v))
    if inline:  # no hook, end card or sound: the listing video draws its own on top
        html = re.sub(r"\s*<!--FULL-->.*?<!--/FULL-->", "", html, flags=re.S)
        html = re.sub(r"\s*/\*FULL\*/.*?/\*/FULL\*/", "", html, flags=re.S)
    left = re.findall(r"\{\{[A-Z_]+\}\}", html)
    if left:
        errors.append(f"area3d template placeholders not filled: {left}")
    (out / "index.html").write_text(html, encoding="utf-8")
    tour = " -> ".join(f"{s['title']} ({s['arrive']:.1f}s)" for s in show["stops"])
    print(f"area3d{' inline' if inline else ''}: {sch['dur']:.1f} s  home -> {tour} -> home; tags: {', '.join(feats) or '-'}")
    return out, show


def hf(out, *args):
    npx = "npx.cmd" if shutil.which("npx.cmd") else "npx"
    return subprocess.run([npx, "--yes", HF, *args], cwd=out, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def sheet(out, show, dest):
    """Contact sheet of the moments worth checking: overview, home, every stop, the tags, the end card."""
    ts = [0.5, show["home"]["arrive"] + 0.9] + [s["arrive"] + 0.7 for s in show["stops"]]
    if show["features"]:
        ts.append(show["features"][-1]["t"] + 0.8)
    ts.append(show["dur"] - 0.5)
    snaps = out / ".hyperframes" / "artifacts" / "snapshots"
    before = set(snaps.glob("*")) if snaps.exists() else set()
    r = hf(out, "snapshot", "--at", ",".join(f"{t:.2f}" for t in ts), "--no-end", "--json")
    new = sorted(set(snaps.glob("*")) - before, key=lambda p: p.stat().st_mtime) if snaps.exists() else []
    if r.returncode or not new:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit("ERROR: area3d snapshot failed")
    shutil.copy(new[-1] / "contact-sheet.jpg", dest)
    print(f"sheet: {dest}  (t = {', '.join(f'{t:.1f}' for t in ts)} s)")


def frame_spikes(mp4, ffmpeg):
    """Frames whose brightness jumps away from both neighbours: a WebGL frame captured before it was drawn."""
    r = subprocess.run([ffmpeg, "-v", "error", "-i", str(mp4), "-vf",
                        "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"],
                       capture_output=True, text=True)
    v = [float(x.split("=")[1]) for x in r.stdout.splitlines() if "YAVG" in x]
    # A lost WebGL context can leave a whole clip black, including both endpoints.
    bad = [i for i, y in enumerate(v) if y <= 17 or y >= 234 or
           (0 < i < len(v) - 1 and abs(y - (v[i - 1] + v[i + 1]) / 2) > 25)]
    return bad, len(v)


def render(out, mp4, ffmpeg, strict=False):
    # one worker: with several, some Chrome workers capture a frame before WebGL has drawn it
    r = hf(out, "render", "--workers", "1", "-o", str(mp4))
    if r.returncode or not mp4.exists():
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit("ERROR: area3d render failed")
    bad, n = frame_spikes(mp4, ffmpeg)
    if strict and (not n or bad):
        raise SystemExit(f"Invalid 3D clip: {n} frames, blank or flashing frames at {bad[:8]}")
    if bad:
        print(f"PROBLEM: {len(bad)} of {n} frames look blank (first: {bad[:8]}) - render again")
    else:
        print(f"frames: {n} checked, none blank")
