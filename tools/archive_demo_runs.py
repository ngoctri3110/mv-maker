"""Pack redundant synthetic demo runs into one verified, self-contained, content-deduplicated ZIP.

No generic directory removal. Only explicit demo folders with matching synthetic audio in the retained
set are eligible. The default is read-only. Restore to an empty folder with --restore DIR.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
from zipfile import ZipFile, ZIP_DEFLATED


def digest(stream):
    h = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        h.update(chunk)
    return h.hexdigest()


def plain(path):
    path = Path(os.path.abspath(path))
    for part in [path, *path.parents]:
        if part.is_symlink() or (part.exists() and getattr(part.lstat(), "st_file_attributes", 0) & 0x400):
            raise ValueError(f"refusing link or junction: {part}")
    if path.resolve() != path:
        raise ValueError(f"unexpected resolved path: {path}")
    return path


def inventory(root, runs):
    root = plain(root)
    files = {}
    for run in runs:
        run = plain(run)
        if not run.is_relative_to(root) or run == root or not run.is_dir():
            raise ValueError(f"expected a test run inside {root}: {run}")
        for demo in run.glob("demo-*"):
            original = plain(root / demo.name)
            if not plain(demo).is_dir() or demo == original or not original.is_dir():
                raise ValueError(f"missing separate original for {demo}")
            for path in (demo, original):
                if not plain(path / "storyboard.yaml").is_file() or not plain(path / "audio/song.mp3").is_file():
                    raise ValueError(f"incomplete demo: {path}")
            if (demo / "audio/song.mp3").read_bytes() != (original / "audio/song.mp3").read_bytes():
                raise ValueError(f"different audio for {demo}")
            for folder, dirs, names in os.walk(demo, onerror=raise_error):
                for child in dirs:
                    plain(Path(folder) / child)
                for name in names:
                    path = plain(Path(folder) / name)
                    data = path.stat()
                    if not stat.S_ISREG(data.st_mode) or data.st_nlink != 1:
                        raise ValueError(f"unexpected file: {path}")
                    files[path.relative_to(root).as_posix()] = (path, data.st_size, data.st_mtime_ns)
    if not files:
        raise ValueError("no duplicate demo files")
    return files


def raise_error(error):
    raise error


def verify(archive, restore=None):
    with ZipFile(archive) as store:
        index = json.loads(store.read("files.json"))
        hashes = set(index.values())
        for key in hashes:
            with store.open("objects/" + key) as src:
                if digest(src) != key:
                    raise ValueError("invalid archive content")
        if restore is not None:
            root = plain(restore)
            root.mkdir(parents=True, exist_ok=False)
            for name, key in index.items():
                dest = plain(root / name)
                if not dest.is_relative_to(root):
                    raise ValueError("invalid archive filename")
                dest.parent.mkdir(parents=True, exist_ok=True)
                with store.open("objects/" + key) as src, dest.open("xb") as target:
                    while chunk := src.read(1024 * 1024):
                        target.write(chunk)
        return index


def pack(root, runs, archive):
    files = inventory(root, runs)
    archive = plain(archive)
    if archive.is_relative_to(plain(root)) and any(archive.is_relative_to(plain(r)) for r in runs):
        raise ValueError("place the archive outside the runs")
    print(f"{len(files)} demo files, {sum(row[1] for row in files.values())} bytes")
    index, seen = {}, set()
    with ZipFile(archive, "x", compression=ZIP_DEFLATED, compresslevel=1) as store:
        for name, (path, _, _) in files.items():
            with path.open("rb") as src:
                key = digest(src)
            if key not in seen:
                store.write(path, "objects/" + key)
                seen.add(key)
            index[name] = key
        store.writestr("files.json", json.dumps(index, ensure_ascii=False))
    if verify(archive) != index:
        raise ValueError("archive index mismatch")
    print(f"Verified {len(seen)} distinct objects, {archive.stat().st_size} bytes in {archive}")


def compact_verified(root, runs, archive):
    runs = [plain(r) for r in runs]
    files = inventory(root, runs)
    index = verify(archive)
    if set(files) != set(index):
        raise ValueError("archive does not match the exact set of demo files")
    # Recheck all sources before changing any of them. Never walk or remove unlisted files.
    for name, (path, _, _) in files.items():
        with path.open("rb") as src:
            if digest(src) != index[name]:
                raise ValueError(f"content changed: {path}")
    # Include empty label/source folders from the generated demos. rmdir only succeeds if empty.
    folders = set()
    for run in runs:
        for demo in run.glob("demo-*"):
            if any(path.is_relative_to(demo) for path, _, _ in files.values()):
                folders.update(plain(base) for base, _, _ in os.walk(demo, onerror=raise_error))
    for path, size, mtime in files.values():
        s = plain(path).stat()
        if s.st_size != size or s.st_mtime_ns != mtime or s.st_nlink != 1:
            raise ValueError(f"changed while archiving: {path}")
        path.unlink()
    for folder in sorted(folders, key=lambda p: len(p.parts), reverse=True):
        if not any(plain(folder).iterdir()):
            folder.rmdir()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("--keep", type=Path, help="projects root containing the retained demo directories")
    ap.add_argument("--run", type=Path, action="append", help="a separate QA directory under the retained root")
    action = ap.add_mutually_exclusive_group()
    action.add_argument("--pack", action="store_true", help="create a new archive, keep all source files")
    action.add_argument("--compact", action="store_true", help="only release files verified in an existing archive")
    action.add_argument("--restore", type=Path, help="extract to a new folder")
    a = ap.parse_args()
    if a.restore:
        return verify(a.archive, a.restore)
    if not a.keep or not a.run:
        ap.error("specify --keep and at least one --run")
    root = plain(a.keep)
    runs = [plain(r) for r in a.run]
    if a.pack:
        pack(root, runs, a.archive)
    elif a.compact:
        compact_verified(root, runs, a.archive)
    else:
        files = inventory(root, runs)
        print(f"Preview: {len(files)} files, {sum(rec[1] for rec in files.values())} bytes")


if __name__ == "__main__":
    main()
