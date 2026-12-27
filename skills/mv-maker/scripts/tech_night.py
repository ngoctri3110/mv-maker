"""tech-night scenes: validation, spoken cues and local pictures for the night-blue technology diagrams."""
from __future__ import annotations

import base64
from pathlib import Path
import shutil

import cast
import soundtrack

# Keep in step with motion/tech-night.js (tests compare them).
KINDS = ("title", "flow", "board", "compare", "steps", "loop", "timeline", "chat", "list", "bars", "number")
ICONS = ("phone", "laptop", "server", "database", "cache", "cloud", "user", "robot", "chat", "mail", "file", "search",
         "check", "cross", "lock", "clock", "gear", "brain", "money", "crowd", "queue", "balancer", "globe", "key", "shield")
TONES = ("gold", "mint", "ice", "red", "white")
STATES = ("normal", "ok", "busy", "broken")
FIELDS = {"kind", "nodes", "events", "sign", "host", "host_in", "links", "code", "meters", "carried", "mood", "reveal"}
BOARD = {"links", "code", "meters", "carried"}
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
    if cfg.get("mood", "none") not in soundtrack.MOODS:
        raise ValueError(f"mood: {', '.join(soundtrack.MOODS)}")
    if "reveal" in cfg and not cast.is_cue(cfg["reveal"]):
        raise ValueError('reveal: seconds into the scene or "@words" spoken in it')
    if kind == "board":
        return validate_board(cfg)
    if BOARD & set(cfg):
        raise ValueError(f"{', '.join(sorted(BOARD & set(cfg)))}: only for kind board")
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


def _known(ids, known):
    return isinstance(ids, list) and all(isinstance(i, str) and i in known for i in ids)


def validate_board(cfg):
    if cfg.get("items") or cfg.get("cues") or "values" in cfg or cfg.get("sign"):
        raise ValueError("board uses nodes, links, events, code and meters")
    nodes, links, events = cfg.get("nodes"), cfg.get("links", []), cfg.get("events", [])
    code, meters = cfg.get("code"), cfg.get("meters", [])
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 9 or not all(isinstance(n, dict) for n in nodes):
        raise ValueError("board needs 1 to 9 nodes")
    known, spots = set(), set()
    for n in nodes:
        if set(n) - {"id", "at", "label", "icon", "image", "tag", "tone", "color", "state", "hidden", "old"}:
            raise ValueError("board node: id, at, label, icon or image; optional tag, tone, color, state, hidden")
        if not _text(n.get("id")) or n["id"] in known or not _text(n.get("label")):
            raise ValueError("each board node needs its own id and a label")
        at = n.get("at")
        if not isinstance(at, list) or len(at) != 2 or not all(type(v) in (int, float) and 0 <= v <= 5 for v in at) \
                or tuple(at) in spots:
            raise ValueError(f"node {n['id']}: at: [column, row] from 0 to 5, each place once")
        if ("icon" in n) == ("image" in n) or n.get("icon", ICONS[0]) not in ICONS:
            raise ValueError(f"node {n['id']}: one icon ({', '.join(ICONS)}) or an image")
        if "image" in n and not _picture_name(n["image"]):
            raise ValueError("node image must be a picture inside the project (png, jpg, webp, svg)")
        if n.get("state", "normal") not in STATES or any(k in n and n[k] not in TONES for k in ("tone", "color")):
            raise ValueError(f"node {n['id']}: state {', '.join(STATES)}; tone and color {', '.join(TONES)}")
        known.add(n["id"])
        spots.add(tuple(at))
    if not isinstance(links, list) or not all(_known(e, known) and len(e) == 2 and e[0] != e[1] for e in links):
        raise ValueError("links: pairs of node ids")
    if code is not None and (not isinstance(code, dict) or set(code) - {"title", "lines"} or not isinstance(code.get("lines"), list)
                             or not 1 <= len(code["lines"]) <= 9 or not all(_text(v) and len(v) <= 44 for v in code["lines"])):
        raise ValueError("code: title and 1 to 9 lines of up to 44 characters")
    if not isinstance(meters, list) or len(meters) > 3 or not all(
            isinstance(m, dict) and not set(m) - {"label", "value", "text", "tone"} and _text(m.get("label"))
            and _share(m.get("value")) and m.get("tone", "gold") in TONES for m in meters):
        raise ValueError("meters: up to three of label, value from 0 to 1, optional text and tone")
    if not isinstance(events, list) or not all(isinstance(e, dict) for e in events):
        raise ValueError("events must be a list")
    actions = {"send", "traffic", "show", "node", "focus", "note", "line", "meter"}
    for e in events:
        if set(e) - actions - {"at", "tag", "tone", "state", "time", "repeat", "stop", "value", "text"} or not actions & set(e):
            raise ValueError(f"a board event needs one of {', '.join(sorted(actions))}")
        if "at" in e and not cast.is_cue(e["at"]):
            raise ValueError('event at: seconds into the scene or "@words" spoken in it')
        for key in ("send", "traffic"):
            if key in e and (not _known(e[key], known) or len(e[key]) < 2 or any(a == b for a, b in zip(e[key], e[key][1:]))):
                raise ValueError(f"{key}: a path of two or more node ids")
        if "show" in e and (not _known(e["show"], known) or not e["show"]):
            raise ValueError("show: a list of node ids")
        if "node" in e and (e["node"] not in known or not {"tag", "state"} & set(e)):
            raise ValueError("a node event needs a known id and a tag or state")
        if {"tag", "state"} & set(e) and "node" not in e:
            raise ValueError("tag and state need a node id")
        if e.get("state", "normal") not in STATES or e.get("tone", "gold") not in TONES:
            raise ValueError(f"event state: {', '.join(STATES)}; tone: {', '.join(TONES)}")
        if "focus" in e and e["focus"] != "" and e["focus"] not in known:
            raise ValueError('focus: a node id, or "" for the whole board')
        if "line" in e and (code is None or type(e["line"]) is not int or not 0 <= e["line"] <= len(code["lines"])):
            raise ValueError("line: a code line from 1, or 0 for none")
        if "meter" in e and (type(e["meter"]) is not int or not 0 <= e["meter"] < len(meters) or not _share(e.get("value"))):
            raise ValueError("meter: its number from 0, with a value from 0 to 1")
        if "time" in e and (type(e["time"]) not in (int, float) or not .1 <= e["time"] <= 6):
            raise ValueError("event time: 0.1 to 6 seconds for each hop")
        if "repeat" in e and (type(e["repeat"]) is not int or not 1 <= e["repeat"] <= 12):
            raise ValueError("repeat: 1 to 12 signals")
        if not all(isinstance(e.get(k, ""), str) for k in ("note", "tag", "text")):
            raise ValueError("note, tag and text must be text")


def _share(x):
    return type(x) in (int, float) and 0 <= x <= 1


def carry_on(last, row):
    """The next scene of the same board: what the last scene ended with, plus what this one adds."""
    if not last:
        raise ValueError("continue needs a board scene right before it")
    nodes = {n["id"]: {**n, "old": True} for n in last["nodes"]}
    traffic, line, meters = {}, 0, [dict(m) for m in last.get("meters", [])]
    for e in last.get("events", []):
        for i in e.get("show", []):
            nodes[i].pop("hidden", None)
        if "node" in e:
            nodes[e["node"]].update({k: e[k] for k in ("tag", "tone", "state") if k in e})
        if "traffic" in e:
            key = tuple(e["traffic"])
            traffic.pop(key, None)
            if not e.get("stop"):
                traffic[key] = {k: e[k] for k in ("traffic", "tone") if k in e}
        line = e.get("line", line)
        if "meter" in e:
            meters[e["meter"]].update({k: e[k] for k in ("value", "text", "tone") if k in e})
    for n in row.get("nodes") or []:
        if not isinstance(n, dict) or "id" not in n:
            raise ValueError("a board node needs an id")
        nodes[n["id"]] = {**nodes.get(n["id"], {}), **n}
    cut = [list(e) for e in row.get("unlink") or []]
    kept = [e for e in last.get("links", []) if list(e) not in cut]
    if len(kept) + len(cut) != len(last.get("links", [])):
        raise ValueError("unlink: pairs that are linked on the board before")
    out = dict(row, nodes=list(nodes.values()), links=kept + (row.get("links") or []), carried=True)
    start = [dict(at=0, **e) for e in traffic.values()]
    if "code" not in row and "code" in last:
        out["code"] = last["code"]
        start += [dict(at=0, line=line)] if line else []
    if meters or "meters" in row:
        out["meters"] = row.get("meters", meters)
    out["events"] = start + list(row.get("events") or [])
    return out


def uses_words(cfg):
    return isinstance(cfg.get("reveal"), str) or any(isinstance(e.get("at"), str) for e in cfg.get("events", []))


def spread(n, length):
    """Default landings: evenly over the scene, the last one early enough to be read."""
    return [round(length * (.08 + .67 * i / max(1, n)), 3) for i in range(n)]


def timed(cfg, words, length):
    """Give every event and item a time in seconds. `words` is only needed for "@words" cues."""
    cfg = dict(cfg)
    if "reveal" in cfg:
        cfg["reveal"] = cast.resolve(cfg["reveal"], words, length)
        if cfg["reveal"] >= length:
            raise ValueError("reveal is after the scene ends")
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


def import_scene(row, data, base, files, memory):
    """Script scene -> motion fields. Pictures named by the script are collected in `files` {target: source},
    `memory` holds the board and the mascot of the scene before."""
    if row.get("continue"):
        row = carry_on(memory.get("board"), {**row, "kind": "board"})
    opts = {k: row[k] for k in ("kind", "nodes", "events", "sign", "mood", "reveal", *BOARD) if k in row}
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
        # The character is a guest: it appears only in the scenes that name a pose.
        every, want = poses(folder), str(row.get("pose", "none"))
        if want.lower() != "none":
            hits = [p for p in every if want.lower() in p.stem.lower()]
            if not hits:
                raise ValueError(f"pose {want!r} not found. Poses: {', '.join(p.stem for p in every)}")
            opts["host"] = take(hits[0], "host")
            if memory.get("host") and memory.get("lead") == (opts.get("kind", "title") in ("title", "number")):
                opts["host_in"] = False          # already standing there
    elif "pose" in row:
        raise ValueError("pose needs a host folder at the top of the script")
    if isinstance(opts.get("nodes"), list):
        opts["nodes"] = [dict(n) if isinstance(n, dict) else n for n in opts["nodes"]]
        for n in opts["nodes"]:
            if isinstance(n, dict) and _text(n.get("image")) and not (n.get("old") and n["image"] in files):
                path = base / n["image"]
                if not path.is_file():
                    raise ValueError(f"node image not found: {path}")
                n["image"] = take(path, "nodes")
    memory.update(host=opts.get("host"), lead=opts.get("kind", "title") in ("title", "number"),
                  board=opts if opts.get("kind") == "board" else None)
    return opts


def copy_files(files, stage):
    for target, source in files.items():
        dest = Path(stage) / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
