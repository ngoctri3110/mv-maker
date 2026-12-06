"""City-scale 3D block map of Ho Chi Minh City for a listing video section (kind "city3d").

mode "far":  the renter's current room far out, dashed routes to the centre / a famous place / the office, each with
             its road distance; on "price" the central districts rise like towers (rent "sky high").
mode "near": the listing's pin, the same trips in green with the shorter distances next to the old ones, then the
             camera dives to the pin (the next section is usually the area3d tour).

District outlines: assets/city/hcm_districts.json (scripts/fetch_city.py, OSM historic boundaries).
Road distances: OSRM demo server, cached in build/city_routes.json. Standard library only.
"""
import json
import math
import re
import shutil
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "city3d"
DISTRICTS = ROOT / "assets" / "city" / "hcm_districts.json"
UNIT = 1000.0                      # metres per scene unit
CARD_DX = 2.3                      # a place's distance card hangs this far to its side (side 0: above it)
SKIP = {"Huyện Bình Chánh", "Huyện Nhà Bè", "Huyện Hóc Môn"}   # huge outer districts: they only widen the map
HOT = {"Quận 1", "Quận 3", "Quận Bình Thạnh", "Quận Phú Nhuận", "Quận 10", "Quận 4", "Quận 5"}
COLORS = ["#9fc5e8", "#b6d7a8", "#f9cb9c", "#d5a6bd", "#b4a7d6", "#ffe599", "#a2d9ce", "#f4b6a6"]
LAT0, LON0 = 10.79, 106.68


def xy(lat, lon):
    return [round((lon - LON0) * 111320 * math.cos(math.radians(LAT0)) / UNIT, 3), round(-(lat - LAT0) * 110540 / UNIT, 3)]


def short(name):
    return re.sub(r"^(Quận|Huyện|Thành phố) ", "", name).replace("Quận ", "")


def road_km(a, b, cache):
    key = f"{a[0]:.5f},{a[1]:.5f};{b[0]:.5f},{b[1]:.5f}"
    if key not in cache:
        url = f"https://router.project-osrm.org/route/v1/driving/{a[1]},{a[0]};{b[1]},{b[0]}?overview=false"
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "listing-video/1.0"}), timeout=40))
            cache[key] = round(r["routes"][0]["distance"] / 1000, 1)
        except Exception as e:  # noqa: BLE001 - offline: straight line, said so
            print(f"city3d: OSRM failed ({e}); using straight-line distance")
            dx = (a[1] - b[1]) * 111.32 * math.cos(math.radians(a[0]))
            cache[key] = round(math.hypot(dx, (a[0] - b[0]) * 110.54), 1)
    return cache[key]


def km_text(v):
    return f"{v:.0f} km" if v >= 10 else f"{v:.1f} km".replace(".", ",")


def r3(v):
    return [round(c, 3) for c in v]


def prepare(lst, d, sec, beats, dur, out, errors):
    """Write the HyperFrames project for one city3d section into `out`. beats: name -> seconds from section start."""
    city = d.get("city") or {}
    data = json.loads(DISTRICTS.read_text(encoding="utf-8"))
    by_name = {x["name"]: x for x in data["districts"]}

    def where(spec, what):
        if spec.get("at"):
            return spec["at"]
        if spec.get("district") in by_name:
            return by_name[spec["district"]]["center"]
        errors.append(f"city.{what}: needs \"at\": [lat, lon] or a known \"district\"")
        return [LAT0, LON0]

    frm = city.get("from") or {}
    far_ll = where(frm, "from")
    near_ll = d["place"]["pin"]
    dests = city.get("dests") or []
    if not 1 <= len(dests) <= 3:
        errors.append("city.dests: give 1 to 3 places (title, sub, at or district, model: center|tower|office)")
    cache_f = lst.build / "city_routes.json"
    cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.exists() else {}
    show_dests = []
    for i, ds in enumerate(dests[:3]):
        ll = where(ds, f"dests[{i}]")
        kf, kn = road_km(far_ll, ll, cache), road_km(near_ll, ll, cache)
        show_dests.append({"title": ds.get("title", ""), "sub": ds.get("sub", ""), "model": ds.get("model", "center"),
                           "at": xy(*ll), "side": ds.get("side", 1 if i % 2 == 0 else -1),
                           "far": km_text(kf), "near": km_text(kn), "kmFar": kf, "kmNear": kn})
    cache_f.write_text(json.dumps(cache), encoding="utf-8")

    dist = []
    for i, x in enumerate(data["districts"]):
        if x["name"] in SKIP:
            continue
        ring = [xy(la, lo) for la, lo in x["ring"]]
        cx = sum(p[0] for p in ring) / len(ring)
        cz = sum(p[1] for p in ring) / len(ring)
        dist.append({"name": short(x["name"]), "ring": ring, "c": r3([cx, cz]), "color": COLORS[i % len(COLORS)],
                     "hot": x["name"] in HOT})
    xs = [p[0] for x in dist for p in x["ring"]]
    zs = [p[1] for x in dist for p in x["ring"]]
    ext = [math.floor(min(xs) - 1), math.ceil(max(xs) + 1), math.floor(min(zs) - 1), math.ceil(max(zs) + 1)]

    mode = sec.get("mode", "far")
    far, near = xy(*far_ll), xy(*near_ll)
    # everything that must be on screen: both pins, the places and their cards (cards hang CARD_DX to one side)
    focus = [far, near]
    for x in show_dests:
        focus += [x["at"], [x["at"][0] + x["side"] * CARD_DX + 2.2, x["at"][1]], [x["at"][0] + x["side"] * CARD_DX - 2.2, x["at"][1]]]
    fx0, fx1 = min(p[0] for p in focus), max(p[0] for p in focus)
    fz0, fz1 = min(p[1] for p in focus) - 1.5, max(p[1] for p in focus) + 1.0
    cx, cz = (fx0 + fx1) / 2, (fz0 + fz1) / 2
    dist_ = max(2.6 * (fx1 - fx0 + 1.0), 1.35 * (fz1 - fz0 + 2))   # 9:16, 45 deg vertical fov: width decides
    look = (0.82, 0.57)                                              # camera direction: about 55 deg down
    lift = dist_ * 0.07      # aim a little south of the middle: the map sits higher, clear of captions and chips
    over = ([cx, dist_ * look[0], cz + lift + dist_ * look[1]], [cx, 0, cz + lift])
    keys = []

    def key(t, pos, tgt, ease=True):
        keys.append({"t": round(t, 3), "pos": r3(pos), "tgt": r3(tgt), "ease": ease})

    b = dict(beats)
    if mode == "far":
        b.setdefault("pin", 0.4)
        price = b.get("price", dur - 2.5)
        key(0, [over[0][0], over[0][1] * 1.08, over[0][2] * 1.04], over[1], False)
        key(max(1.2, price - 0.4), [over[0][0] - 0.6, over[0][1] * 0.96, over[0][2]], over[1])
        # the rent rises: swing down to a lower angle on the centre so the towers read as towers
        hub = next((x["c"] for x in dist if x["name"] == "1"), [cx, cz])
        low = dist_ * 0.8
        key(min(dur, price + 1.3), [hub[0] - 1.5, low * 0.68, hub[1] + low * 0.75], [hub[0], 1.8, hub[1] - 1.0])
        key(dur, [hub[0] - 0.8, low * 0.7, hub[1] + low * 0.73], [hub[0], 2.0, hub[1] - 1.0], False)
    else:
        b.setdefault("pin", 0.35)
        b.setdefault("routes", 0.9)
        n = max(1, len(show_dests))
        b.setdefault("step", max(0.45, min(1.0, (dur - 1.6 - b["routes"]) / n)))
        dive = min(dur - 0.6, max(b["routes"] + b["step"] * n + 1.0, dur - 1.0))
        b["dive"] = dive
        key(0, over[0], over[1], False)
        key(dive, [over[0][0] + 0.4, over[0][1] * 0.94, over[0][2] * 0.97], over[1], False)
        key(dur, [near[0] - 0.4, 3.6, near[1] + 3.8], [near[0], 0.2, near[1] + 0.2])
    show = {"mode": mode, "dur": round(dur, 3), "keys": keys, "beats": {k: round(v, 3) for k, v in b.items()},
            "districts": dist, "ext": ext, "dests": show_dests,
            "far": {"label": frm.get("label", "Chỗ ở hiện tại"), "at": far},
            "near": {"label": city.get("nearLabel", d["place"].get("pinLabel", "")), "at": near},
            "title": city.get("title", "TP. HỒ CHÍ MINH")}

    out.mkdir(parents=True, exist_ok=True)
    (out / "assets").mkdir(exist_ok=True)
    for f in ("hyperframes.json", "package.json"):
        shutil.copy(ROOT / "area3d" / f, out / f)
    (out / "meta.json").write_text(json.dumps({"id": f"{lst.slug}-{out.name}", "name": f"{lst.slug}-{out.name}"}), encoding="utf-8")
    (out / "assets" / "show.js").write_text("window.SHOW = " + json.dumps(show, ensure_ascii=False, separators=(",", ":")) + ";\n",
                                            encoding="utf-8")
    html = (TEMPLATE / "template.html").read_text(encoding="utf-8").replace("{{DUR}}", str(round(dur, 3)))
    (out / "index.html").write_text(html, encoding="utf-8")
    trips = ", ".join(f"{x['title']} {x['far']} -> {x['near']}" for x in show_dests)
    print(f"city3d {mode}: {dur:.1f} s; {trips}; beats {show['beats']}")
    return out, show
