"""Install the two static FFmpeg binaries for GitHub Actions from release metadata."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
from zipfile import ZipFile

WINDOWS = os.name == "nt"
PLATFORM = "win64" if WINDOWS else "linux64"
SUFFIX = ".exe" if WINDOWS else ""


def select(assets):
    pattern = rf"ffmpeg-n(\d+\.\d+)-latest-{PLATFORM}-gpl-\1\.(?:zip|tar\.xz)"
    builds = [a for a in assets if re.fullmatch(pattern, a["name"]) and a.get("digest")]
    if not builds:
        raise RuntimeError(f"No checksummed static release for {PLATFORM}")
    # Prefer the tested 8.x series while it is published.
    return next((a for a in builds if a["name"].startswith("ffmpeg-n8.")), builds[0])


def main():
    folder = Path(os.environ["RUNNER_TEMP"]) / "mv-ffmpeg"
    folder.mkdir(exist_ok=True)
    release = json.loads(subprocess.check_output(
        ["gh", "api", "repos/FFmpeg-Builds/FFmpeg-Builds/releases/tags/latest"]))
    asset = select(release["assets"])
    archive = folder / asset["name"]
    print("Installing", asset["name"], asset["digest"], flush=True)
    subprocess.run(["curl", "--fail", "--location", "--retry", "3", "--silent", "--show-error",
                    "--output", str(archive), asset["browser_download_url"]], check=True)
    if "sha256:" + hashlib.sha256(archive.read_bytes()).hexdigest() != asset["digest"]:
        raise RuntimeError("FFmpeg release checksum mismatch")
    with (ZipFile(archive) if WINDOWS else tarfile.open(archive)) as bundle:
        names = bundle.namelist() if WINDOWS else bundle.getnames()
        for tool in ("ffmpeg", "ffprobe"):
            name = tool + SUFFIX
            member, = [n for n in names if n.endswith("/bin/" + name)]
            with (bundle.open(member) if WINDOWS else bundle.extractfile(member)) as src, (folder / name).open("wb") as dst:
                shutil.copyfileobj(src, dst)
            (folder / name).chmod(0o755)
            subprocess.run([str(folder / name), "-version"], check=True)
    with open(os.environ["GITHUB_PATH"], "a", encoding="utf-8") as path:
        print(folder, file=path)


if __name__ == "__main__":
    main()
