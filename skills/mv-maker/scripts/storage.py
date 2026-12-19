"""Read-only disk inventory and opt-in cleanup of known, reproducible MV Maker caches."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat
import sys

import yaml

import runtime

# Never select shots (NLE projects reference them), voice tracks, source media, backups or exports.
CACHE = re.compile(
    r"build/(?:(?:proxy|final)/(?:"
    r"(?:shader|blender)/[\w-]+_[0-9a-f]{16}\.(?:mp4|mkv)|motion/[0-9a-f]{24}\.mp4|"
    r"gen/(?:bokeh|smoke|dust|paper|grunge|crt|particles)_\d+x\d+\.png|"
    r"stab/[0-9a-f]{16}\.trf|upscaled/[0-9a-f]{16}\.(?:mp4|png))|"
    r"audiofeat/audio_[0-9a-f]{12}_v\d+\.npz|track/[0-9a-f]{16}\.json|depth/[0-9a-f]{16}\.png)"
)


def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 0x400)


def directory(path):
    root = Path(os.path.abspath(path))
    if not root.is_dir() or any(linked(p) for p in (root, *root.parents)):
        raise ValueError(f"choose an existing directory without links or junctions: {root}")
    return root


def files(folder):
    """Never traverse links, junctions or special files."""
    with os.scandir(folder) as children:
        for child in children:
            data = child.stat(follow_symlinks=False)
            if stat.S_ISLNK(data.st_mode) or getattr(data, "st_file_attributes", 0) & 0x400:
                continue
            path = Path(child.path)
            if stat.S_ISDIR(data.st_mode):
                yield from files(path)
            elif stat.S_ISREG(data.st_mode):
                yield path, data


def usage(path):
    return sum(s.st_size for _, s in files(path)) if path.is_dir() and not linked(path) else 0


def protected_inputs(root):
    """Exclude cache-shaped paths if a storyboard or picks file uses them as source media."""
    result = set()
    for name in ("storyboard.yaml", "picks.yaml"):
        config = root / name
        if not config.is_file():
            continue
        if linked(config):
            raise ValueError(f"linked configuration: {config}")
        data = yaml.safe_load(config.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict):
            raise ValueError(f"expected a mapping: {config}")
        sources = data if name == "picks.yaml" else data.get("sources") or {}
        if not isinstance(sources, dict):
            raise ValueError(f"invalid sources: {config}")
        for src in sources.values():
            if isinstance(src, dict) and src.get("path"):
                result.add((root / str(src["path"])).resolve())
        if name == "storyboard.yaml":
            result.update((root / str(data[k])).resolve() for k in ("audio", "lyrics_file") if data.get(k))
    return result


def eligible(root, file, mode="all"):
    name = file.relative_to(root).as_posix()
    if not CACHE.fullmatch(name) or (mode != "all" and not name.startswith(f"build/{mode}/")):
        return None
    # On Windows DirEntry.stat omits the file ID and link count. Re-stat only candidate files.
    data = file.lstat()
    if stat.S_ISREG(data.st_mode) and data.st_nlink == 1 and not linked(file):
        return data
    return None


def report(root):
    row = dict(path=str(root), bytes=0, build=0, audio=0, sources=0, out=0, cache=0)
    board = root / "storyboard.yaml"
    try:
        protected = protected_inputs(root) if board.is_file() else None
    except (ValueError, OSError, yaml.YAMLError):
        protected = None
    for file, data in files(root):
        rel = file.relative_to(root)
        row["bytes"] += data.st_size
        if rel.parts[0] in ("build", "audio", "sources", "out"):
            row[rel.parts[0]] += data.st_size
        if protected is not None and file not in protected and eligible(root, file):
            row["cache"] += data.st_size
    return row


def storage(a):
    root = Path(a.path or "projects").absolute()
    if a.path is not None or root.exists() or root.is_symlink():
        root = directory(root)
    if not root.exists():
        rows = []
    elif (root / "storyboard.yaml").is_file():
        rows = [report(root)]
    else:
        rows = []
        for f in root.iterdir():
            if linked(f) or f.name == ".git":
                continue
            if f.is_dir():
                rows.append(report(f))
            elif f.is_file():
                rows.append(dict(path=str(f), bytes=f.stat().st_size, cache=0, build=0, audio=0, sources=0, out=0))
    rows.sort(key=lambda r: r["bytes"], reverse=True)
    resources = {"local Python": runtime.SKILL_DIR / ".venv", "shared Python": runtime.SHARED_VENV,
                 "local tools": runtime.SKILL_DIR / "tools", "motion packages": runtime.SKILL_DIR / "motion/node_modules"}
    exe = Path(sys.executable).absolute()
    if (exe.parent.parent / "pyvenv.cfg").is_file():
        resources["active Python"] = exe.parent.parent
    for key, value in runtime.shared_resources().items():
        if key in ("blender", "rembg", "realesrgan"):
            resources["shared " + key] = Path(value)
        if key == "vieneu_python":
            venv = Path(value).parent.parent
            if (venv / "pyvenv.cfg").is_file():
                resources["VieNeu"] = venv
    separate = []
    for label, path in resources.items():
        if path.is_dir() and not linked(path) and not any(path.is_relative_to(r["path"]) for r in separate):
            separate.append(dict(name=label, path=str(path), bytes=usage(path)))
    total = sum(row["bytes"] for row in rows)
    reclaim = sum(row["cache"] for row in rows)
    if a.json:
        print(json.dumps(dict(root=str(root), entries=rows, bytes=total, cache=reclaim, resources=separate), indent=2))
        return
    print(f"[mv] {root}")
    print("    MB total      inputs       build         out       cache   Name")
    for row in rows:
        counts = [row["bytes"], row["sources"] + row["audio"], row["build"], row["out"], row["cache"]]
        print("".join(f"{n/1e6:12,.2f}" for n in counts), " ", Path(row["path"]).name)
    print(f"[mv] {total/1e6:,.2f} MB total; {reclaim/1e6:,.2f} MB of recognized cache inside build")
    for entry in separate:
        print(f"  {entry['name']}: {entry['bytes']/1e6:,.2f} MB  {entry['path']}")


def clean(a):
    root = directory(a.project)
    board = root / "storyboard.yaml"
    if not board.is_file() or linked(board):
        raise ValueError("clean needs one MV Maker project containing storyboard.yaml")
    build = root / "build"
    if build.exists() and (linked(build) or not build.is_dir()):
        raise ValueError("build must be a regular project directory")
    protected = protected_inputs(root)
    plan = [(file, data) for file, _ in files(build)
            if file not in protected and (data := eligible(root, file, a.mode))] if build.is_dir() else []
    for file, data in plan:
        print(f"{data.st_size:>12}  {file.relative_to(root)}")
    if a.apply:
        for file, before in plan:
            if directory(file.parent) != file.parent or linked(file):
                raise ValueError(f"unsafe path: {file}")
            after = file.lstat()
            if (not stat.S_ISREG(after.st_mode) or not os.path.samestat(before, after)
                    or after.st_nlink != 1 or (after.st_size, after.st_mtime_ns) != (before.st_size, before.st_mtime_ns)):
                raise ValueError(f"changed cache file: {file}")
            file.unlink()
    print(f"[mv] {'removed' if a.apply else 'preview only (add --apply to remove)'}: "
          f"{len(plan)} cache files, {sum(s.st_size for _, s in plan)/1e6:,.2f} MB")


def command(a):
    try:
        (storage if a.cmd == "storage" else clean)(a)
    except (ValueError, OSError, yaml.YAMLError) as exc:
        raise SystemExit(f"[mv] {exc}") from exc
