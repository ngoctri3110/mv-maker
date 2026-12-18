"""Import source only from a reviewed explainer-video checkout. No install hooks or external fetching."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

BASE = Path(__file__).resolve().parents[1] / "vendor" / "explainer-video"
REVISION = "47369c4ae24036b039a5edf14ee260b03a516355"
SELECTION = re.compile(r"LICENSE|core/runtime/[a-z0-9-]+\.js|styles/[a-z0-9-]+/(?:style\.json|STYLE\.md|demo/index\.html)")


def sync(checkout):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(checkout), *args])

    if git("rev-parse", "HEAD").decode().strip() != REVISION:
        raise SystemExit("Review the upstream revision and update REVISION first.")
    paths = [s for s in git("ls-tree", "-r", "--name-only", "HEAD").decode().splitlines()
             if SELECTION.fullmatch(s)]
    proc = subprocess.run(["git", "-C", str(checkout), "cat-file", "--batch"],
                          input="".join(f"HEAD:{s}\n" for s in paths).encode(), stdout=subprocess.PIPE, check=True)
    files = {}
    pos = 0
    for path in paths:
        end = proc.stdout.index(b"\n", pos)
        _, kind, size = proc.stdout[pos:end].split()
        if kind != b"blob":
            raise ValueError(path)
        data = proc.stdout[end + 1:end + 1 + int(size)]
        pos = end + 2 + int(size)
        files[path] = data
    styles = []
    for path, data in files.items():
        if not path.endswith("/style.json"):
            continue
        meta = json.loads(data)
        key = meta["id"]
        if path != f"styles/{key}/style.json" or not all(
                f"styles/{key}/{f}" in files for f in ("STYLE.md", "demo/index.html")):
            raise ValueError(path)
        styles.append({k: meta[k] for k in ("id", "station", "order", "titleEn", "taglineEn", "duration",
                                             "palette", "bestForEn", "supports")})
    styles.sort(key=lambda row: row["order"])
    if len(styles) != 132 or "LICENSE" not in files:
        raise ValueError("Unexpected upstream catalog")
    index = {"revision": REVISION, "styles": styles, "files": {
        p: hashlib.sha256(data).hexdigest() for p, data in files.items() if p.endswith((".js", ".html"))}}
    for name, data in files.items():
        file = BASE / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
    (BASE / "catalog.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8", newline="\n")
    print(f"{len(styles)} styles, {len(files)} files; review git diff before shipping")


if __name__ == "__main__":
    sync(Path(sys.argv[1]))
