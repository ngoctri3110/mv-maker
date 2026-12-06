"""One-off: fetch the old (pre-2025) district outlines of Ho Chi Minh City from Nominatim into
assets/city/hcm_districts.json, used by the city3d scene. OSM keeps them as historic boundaries.
Nominatim policy: 1 request per second, a plain user agent.  Run: python scripts/fetch_city.py"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "city" / "hcm_districts.json"
NAMES = ["Quận 1", "Quận 3", "Quận 4", "Quận 5", "Quận 6", "Quận 7", "Quận 8", "Quận 10", "Quận 11", "Quận 12",
         "Quận Bình Thạnh", "Quận Phú Nhuận", "Quận Gò Vấp", "Quận Tân Bình", "Quận Tân Phú", "Quận Bình Tân",
         "Thành phố Thủ Đức", "Huyện Nhà Bè", "Huyện Bình Chánh", "Huyện Hóc Môn"]
LANDMARKS = {"Chợ Bến Thành": "Chợ Bến Thành, Hồ Chí Minh"}


def get(q, poly):
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": q, "format": "jsonv2", "limit": 3, **({"polygon_geojson": 1, "polygon_threshold": 0.0004} if poly else {})})
    req = urllib.request.Request(url, headers={"User-Agent": "listing-video/1.0"})
    time.sleep(1.1)
    return json.load(urllib.request.urlopen(req, timeout=60))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = {"districts": [], "landmarks": {}}
    for n in NAMES:
        hits = []
        for q in (f"{n}, Hồ Chí Minh", n.split(" ", 1)[1] + ", Hồ Chí Minh"):
            hits = [h for h in get(q, True) if h.get("type") in ("historic", "administrative")
                    and h.get("geojson", {}).get("type") in ("Polygon", "MultiPolygon")]
            if hits:
                break
        if not hits:
            print("MISSING", n)
            continue
        g = hits[0]["geojson"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        ring = max((p[0] for p in polys), key=len)          # outer ring of the largest part, [lon, lat]
        out["districts"].append({"name": n, "ring": [[round(lat, 5), round(lon, 5)] for lon, lat in ring],
                                 "center": [float(hits[0]["lat"]), float(hits[0]["lon"])]})
        print(f"{n}: {len(ring)} points ({hits[0]['type']})")
    for k, q in LANDMARKS.items():
        h = get(q, False)
        if h:
            out["landmarks"][k] = [float(h[0]["lat"]), float(h[0]["lon"])]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
