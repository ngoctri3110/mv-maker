"""Pinned Explainer Video source catalog, declarative controls and deterministic script selection."""
from __future__ import annotations

from functools import lru_cache
import json
import math
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[3] / "vendor" / "explainer-video"
INDEX = ROOT / "catalog.json"
PREFIX = "explainer:"
COLLECTIONS = {
    "product": "Product & Launches",
    "shorts": "Viral Shorts & Hooks",
    "ai-dev": "AI & Dev Workflows",
    "investigations": "Investigations & Crime",
    "business": "Business & Global Maps",
    "science": "3D Worlds & Science",
    "mindset": "Mindset & Book Essays",
    "cinema": "Cinema & Visual Craft",
}
CONTROLS = {"mode", "source_range", "camera", "replace", "payload", "accent", "prediction"}
PAYLOAD_STYLES = {"macbook-3d-showcase", "github-3d-skyline", "cli-terminal-launch"}


@lru_cache(maxsize=1)
def catalog():
    if not INDEX.is_file():
        raise ValueError("Missing vendor/explainer-video. Use a complete MV Maker checkout.")
    data = json.loads(INDEX.read_text(encoding="utf-8"))
    return {PREFIX + row["id"]: {**row, "collection": list(COLLECTIONS)[int(row["station"][:2])-1]}
            for row in data["styles"]}


def select(collection=None):
    entries = catalog()
    if not collection:
        return entries
    result = {k: v for k, v in entries.items()
              if collection in (v["collection"], v["station"], v["station"][:2])}
    if not result:
        raise ValueError("unknown collection; choose " + ", ".join(COLLECTIONS))
    return result


def entry(key):
    if key not in catalog():
        raise ValueError(f"unknown style {key!r}; run mv styles list --provider explainer")
    return catalog()[key]


def _numbers(v, low, high):
    return (isinstance(v, list) and len(v) == 2 and
            all(type(n) in (float, int) and math.isfinite(n) and low <= n <= high for n in v))


def validate(cfg):
    row = entry(cfg["style"])
    native = any(k in cfg for k in ("replace", "payload", "prediction"))
    mode = cfg.setdefault("mode", "original" if native else "adapt")
    if mode not in ("original", "adapt"):
        raise ValueError("explainer mode must be original or adapt")
    if mode == "adapt" and not (cfg.get("title", "").strip() or cfg.get("lyrics")):
        raise ValueError("adapt needs a title or lyrics; choose mode: original for the untouched template")
    if mode == "original" and any(cfg.get(k) for k in ("items", "values", "lyrics", "detail", "kicker", "accent")):
        raise ValueError("use mode: adapt for custom overlays")
    if mode == "adapt" and native:
        raise ValueError("replace, payload and prediction edit the original scene; use mode: original")
    if "prediction" in cfg:
        prediction = cfg["prediction"]
        if (row["id"] != "llm-transformer-3d" or not isinstance(prediction, dict)
                or set(prediction) != {"tokens", "outcomes", "weights"}):
            raise ValueError("prediction requires llm-transformer-3d with tokens, outcomes, weights")
        for k in ("tokens", "outcomes"):
            labels = prediction[k]
            if not isinstance(labels, list) or len(labels) != 4 or not all(
                    isinstance(label, str) and label.strip() for label in labels):
                raise ValueError(f"prediction.{k} needs four short strings")
        weights = prediction["weights"]
        if (not isinstance(weights, list) or len(weights) != 4 or not all(
                type(weight) in (int, float) and 0 < weight <= 1e9 for weight in weights)
                or max(weights) != weights[0]):
            raise ValueError("prediction.weights needs four positive weights, largest first")
    if "source_range" in cfg:
        span = cfg["source_range"]
        if not _numbers(span, 0, row["duration"]) or span[0] >= span[1]:
            raise ValueError(f"source_range must be [start, end] within 0..{row['duration']} seconds")
    camera = cfg.get("camera", {})
    if (not isinstance(camera, dict) or set(camera) - {"zoom", "pan"} or
            not _numbers(camera.get("zoom", [1, 1]), 1, 4) or not _numbers(camera.get("pan", [0, 0]), -1, 1)):
        raise ValueError("camera accepts zoom: [start, end] in 1..4 and pan: [x,y] in -1..1")
    colors = cfg.get("palette", [])
    if (not isinstance(colors, list) or len(colors) > len(row["palette"]) or not all(
            isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in [*colors, cfg.get("accent", "#FFFFFF")])):
        raise ValueError(f"use #RRGGBB colors; this template has {len(row['palette'])} palette slots")
    replacements = cfg.get("replace", {})
    if not isinstance(replacements, dict) or not all(isinstance(k, str) and isinstance(v, str)
                                                   for k, v in replacements.items()):
        raise ValueError("replace must map exact source strings to strings")
    if "payload" in cfg:
        payload = cfg["payload"]
        allowed = {"owner", "name", "fullName", "stars", "language", "license", "tagline", "description",
                   "installCmd", "cloneCmd", "version", "pills", "captions"}
        if row["id"] not in PAYLOAD_STYLES or not isinstance(payload, dict) or set(payload)-allowed:
            raise ValueError("payload is limited to supported repository and product launch templates and fields")
        for field, v in payload.items():
            if field in ("pills", "captions"):
                if not isinstance(v, list) or len(v) != (3 if field == "pills" else 4) or not all(isinstance(s, str) for s in v):
                    raise ValueError("payload requires three pills or four captions")
            elif not isinstance(v, str) and not (field == "stars" and type(v) is int and v >= 0):
                raise ValueError(f"invalid payload field: {field}")
    return cfg


# Match multiword topics before falling back to the catalog's English descriptions.
TOPICS = {
    "llm-transformer-3d": "llm|chatgpt|transformer|neural network|mang no ron|token|embedding|attention|tri tue nhan tao",
    "agent-swarm-orch": "agent|multi agent|tac tu|orchestration",
    "system-arch-iso": "api|backend|database|architecture|server|kien truc he thong|co so du lieu",
    "ai-automation-pipeline": "automation|pipeline|tu dong hoa|workflow|ai",
    "branch-hardware-3d": "cpu|gpu|microchip|transistor|ban dan",
    "cli-terminal-launch": "terminal|cli|command line|dong lenh",
    "cinema-code-diff": "code|lap trinh|debug|bug",
    "algorithm-manim-canvas": "algorithm|thuat toan|sorting",
    "local-vs-cloud-stack": "cloud|on premise|dam may",
    "kinetic-stomp-drums": "beat|music|rap|chorus|drop|nhip|edm",
    "quiz-countdown-hook": "quiz|countdown|cau do|dem nguoc",
    "macbook-3d-showcase": "product|san pham|ra mat|laptop|macbook",
    "magnates-corkboard": "crime|case file|investigation|dieu tra|vu an",
    "3d-globe-network": "global|globe|world map|ban do the gioi|toan cau",
    "spotlight-map-flyover": "map flyover|ban do|flyover|logistics|van chuyen",
    "heritage-architecture-walk": "kien truc co|kien truc 3d|toa nha|heritage architecture|architecture tour",
    "metro-line-growth": "metro|tau dien|subway",
    "wealth-compounding": "compound interest|lai kep|dau tu|investment",
    "nasa-cosmos-sim": "space|vu tru|planet|hanh tinh|solar system",
    "blackhole-glsl": "black hole|ho den",
    "bio-cellular-micro": "cell|te bao|dna|biology|sinh hoc",
    "machine-cutaway-3d": "machine|engine|dong co|may moc|co khi",
    "mindset-minimal-ink": "mindset|thoi quen|tam ly|psychology|habit",
    "schooloflife-vintage-collage": "love|tinh yeu|memory|ky niem",
    "teded-editorial-cutout": "story|cau chuyen|co tich|storybook",
    "sports-telestrator": "football|soccer|bong da|sport",
}


def words(text):
    text = unicodedata.normalize("NFKD", str(text).lower().replace("đ", "d")).encode("ascii", "ignore").decode()
    return " ".join(re.findall("[a-z0-9]+", text))


def rank(text, collection=None, previous=None):
    query = " " + words(text) + " "
    tokens = {w for w in query.split() if len(w) >= 3 and w not in {"and", "the", "how", "for", "with", "what", "from"}}

    def score(pair):
        key, row = pair
        hints = TOPICS.get(row["id"], "").split("|")
        match = sum(10 + len(h) for h in hints if h and f" {words(h)} " in query)
        desc = words(" ".join([row["id"], row["titleEn"], row["taglineEn"], *row["bestForEn"]]))
        return match + len(tokens.intersection(desc.split())) * 2 - (4 if key == previous else 0)

    entries = select(collection)
    ranked = sorted(entries.items(), key=score, reverse=True)
    if not collection and score(ranked[0]) <= 0:
        return [PREFIX + n for n in ("swiss-kinetic", "clean-vector-explainer", "teded-editorial-cutout")
                if PREFIX + n != previous]
    return [key for key, _ in ranked]


def credits(keys):
    if not keys:
        return []
    rev = json.loads(INDEX.read_text(encoding="utf-8"))["revision"]
    lines = [f"Explainer Video by Crazy Mei (MIT) · https://github.com/doorlessai/explainer-video/tree/{rev}"]
    for key in sorted(keys):
        name = entry(key)["id"]
        lines.append(f"- {name}: https://github.com/doorlessai/explainer-video/blob/{rev}/styles/{name}/STYLE.md")
        if name == "vox-halftone":
            doc = (ROOT / "styles" / name / "STYLE.md").read_text(encoding="utf-8")
            lines.extend(line for line in doc.splitlines() if line.startswith("- **"))
    return lines
