"""tech-night scenes: validation, spoken cues and local pictures for the night-blue technology diagrams."""
from __future__ import annotations

import base64
from pathlib import Path
import shutil

import cast

# Keep in step with motion/tech-night.js (tests compare them).
KINDS = ("title", "flow", "compare", "steps", "loop", "timeline", "chat", "list", "bars", "number")
ICONS = ("phone", "laptop", "server", "database", "cache", "cloud", "user", "robot", "chat", "mail", "file", "search",
         "check", "cross", "lock", "clock", "gear", "brain", "money")
TONES = ("gold", "mint", "ice", "red", "white")
FIELDS = {"kind", "nodes", "events", "sign", "host"}
LIMITS = {"title": (0, 3), "steps": (2, 5), "loop": (3, 4), "timeline": (2, 4), "chat": (1, 4), "list": (1, 5),
          "bars": (2, 5), "number": (1, 2)}
PICTURES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
            ".svg": "image/svg+xml"}


def _text(x):
    return isinstance(x, str) and bool(x.strip())


def _picture_name(x):
    p = Path(x) if _text(x) else None
    return p is not None and not p.anchor and ".." not in p.parts and p.suffix.lower() in PICTURES


def validate(cfg):
    kind = cfg.get("kind", "title")
    if kind not in KINDS:
        raise ValueError(f"tech-night kind: {', '.join(KINDS)}")
    if cfg.get("host") is not None and not _picture_name(cfg["host"]):
        raise ValueError("host must be a picture inside the project (png, jpg, webp, svg)")
    items, nodes, events = cfg.get("items", []), cfg.get("nodes", []), cfg.get("events", [])
    if kind not in ("flow", "compare"):
        if nodes or events or cfg.get("sign"):
            raise ValueError("nodes, events and sign belong to kind flow or compare")
        low, high = LIMITS[kind]
        if not low <= len(items) <= high:
            raise ValueError(f"{kind} needs {low} to {high} items")
        if (kind == "bars") != ("values" in cfg):
            raise ValueError("bars needs one value per item, other kinds take none")
        if kind == "bars" and (len(cfg["values"]) != len(items) or not any(cfg["values"])):
            raise ValueError("bars needs one value per item, at least one above zero")
        return
    if items or cfg.get("cues") or "values" in cfg:
        raise ValueError(f"{kind} uses nodes and events, not items, cues or values")
    low, high = (2, 2) if kind == "compare" else (2, 4)
    if not isinstance(nodes, list) or not low <= len(nodes) <= high or not all(isinstance(n, dict) for n in nodes):
        raise ValueError(f"{kind} needs {'two' if low == high else '2 to 4'} nodes")
    for n in nodes:
        if set(n) - {"label", "icon", "image", "tag", "tone", "color"} or not _text(n.get("label")):
            raise ValueError("each node needs a label; optional icon, image, tag, tone, color")
        if ("icon" in n) == ("image" in n):
            raise ValueError(f"node {n['label']!r} needs either an icon or an image")
        if "icon" in n and n["icon"] not in ICONS:
            raise ValueError(f"node icon: {', '.join(ICONS)}")
        if "image" in n and not _picture_name(n["image"]):
            raise ValueError("node image must be a picture inside the project (png, jpg, webp, svg)")
        for key in ("tone", "color"):
            if key in n and n[key] not in TONES:
                raise ValueError(f"node {key}: {', '.join(TONES)}")
        if "tag" in n and not isinstance(n["tag"], str):
            raise ValueError("node tag must be text")
    if not isinstance(events, list) or not all(isinstance(e, dict) for e in events):
        raise ValueError("events must be a list")
    index = range(len(nodes))
    for e in events:
        if set(e) - {"at", "send", "node", "tag", "tone", "note", "time"} or not {"send", "node", "note"} & set(e):
            raise ValueError("an event needs send, node or note; optional at, tag, tone, time")
        if "at" in e and not cast.is_cue(e["at"]):
            raise ValueError('event at: seconds into the scene or "@words" spoken in it')
        s = e.get("send")
        if s is not None and (kind == "compare" or not isinstance(s, list) or len(s) != 2 or s[0] == s[1]
                              or not all(type(i) is int and i in index for i in s)):
            raise ValueError("send: [from, to] node numbers, counted from 0 (flow only)")
        if "node" in e and (type(e["node"]) is not int or e["node"] not in index or not _text(e.get("tag"))):
            raise ValueError("a node event needs the node number (from 0) and its new tag")
        if "tag" in e and "node" not in e:
            raise ValueError("tag needs a node number")
        if "note" in e and not isinstance(e["note"], str):
            raise ValueError("note must be text")
        if "tone" in e and e["tone"] not in TONES:
            raise ValueError(f"event tone: {', '.join(TONES)}")
        if "time" in e and (type(e["time"]) not in (int, float) or not .1 <= e["time"] <= 6):
            raise ValueError("event time: 0.1 to 6 seconds of travel")
    if "sign" in cfg and (kind != "compare" or not _text(cfg["sign"]) or len(cfg["sign"]) > 3):
        raise ValueError("sign: up to three characters between the two sides of a compare")


def uses_words(cfg):
    return any(isinstance(e.get("at"), str) for e in cfg.get("events", []))


def spread(n, length):
    """Default landings: evenly over the scene, the last one early enough to be read."""
    return [round(length * (.08 + .67 * i / max(1, n)), 3) for i in range(n)]


def timed(cfg, words, length):
    """Give every event and item a time in seconds. `words` is only needed for "@words" cues."""
    cfg = dict(cfg)
    if cfg.get("events"):
        even = spread(len(cfg["events"]), length)
        cfg["events"] = sorted(({**e, "at": cast.resolve(e.get("at", d), words, length)}
                                for e, d in zip(cfg["events"], even)), key=lambda e: e["at"])
        late = [e["at"] for e in cfg["events"] if e["at"] >= length]
        if late:
            raise ValueError(f"event at {late[0]}s is after the {length:.2f}s scene ends")
    if cfg.get("items") and not cfg.get("cues"):
        cfg["cues"] = spread(len(cfg["items"]), length)
    return cfg


def pictures(cfg, root):
    """Pictures as data URIs: the browser page never reads project files."""
    names = {"host": cfg.get("host"), **{f"node{i}": n.get("image") for i, n in enumerate(cfg.get("nodes", []))}}
    out, root = {}, Path(root).resolve()
    for key, name in names.items():
        if not name:
            continue
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f"picture not found in the project: {name}")
        out[key] = f"data:{PICTURES[path.suffix.lower()]};base64," + base64.b64encode(path.read_bytes()).decode()
    return out


def poses(folder):
    return sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in PICTURES)


def import_scene(row, data, base, number, files):
    """Script scene -> motion fields. Pictures named by the script are collected in `files` {target: source}."""
    opts = {k: row[k] for k in ("kind", "nodes", "events", "sign") if k in row}
    base = Path(base).resolve()

    def take(path, folder):
        path = Path(path)
        target = f"refs/{folder}/{path.name}"
        if files.setdefault(target, path) != path:
            raise ValueError(f"two different pictures are called {path.name}")
        return target

    if data.get("host"):
        folder = base / data["host"]
        if not folder.is_dir() or not poses(folder):
            raise ValueError(f"host must be a folder with pictures of the character: {folder}")
        every, want = poses(folder), str(row.get("pose", ""))
        if want.lower() != "none":
            hits = [p for p in every if want.lower() in p.stem.lower()] if want else [every[number % len(every)]]
            if not hits:
                raise ValueError(f"pose {want!r} not found. Poses: {', '.join(p.stem for p in every)}")
            opts["host"] = take(hits[0], "host")
    elif "pose" in row:
        raise ValueError("pose needs a host folder at the top of the script")
    if isinstance(opts.get("nodes"), list):
        opts["nodes"] = [dict(n) if isinstance(n, dict) else n for n in opts["nodes"]]
        for n in opts["nodes"]:
            if isinstance(n, dict) and _text(n.get("image")):
                path = base / n["image"]
                if not path.is_file():
                    raise ValueError(f"node image not found: {path}")
                n["image"] = take(path, "nodes")
    return opts


def copy_files(files, stage):
    for target, source in files.items():
        dest = Path(stage) / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
