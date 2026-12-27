"""Create a disposable offline example with FFmpeg test signals."""
import json
import shutil
import subprocess
import sys
from pathlib import Path


def create(folder):
    here = Path(__file__).parent
    folder.mkdir(parents=True, exist_ok=False)
    for name in ("dossier.yaml", "editorial.yaml", "distribution.yaml"):
        shutil.copyfile(here/name, folder/name)

    def ff(*args):
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", *args], cwd=folder, check=True)

    ff("-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=11",
       "-f", "lavfi", "-i", "sine=frequency=320:duration=11",
       "-c:v", "libx264", "-c:a", "aac", "interview.mp4")
    shutil.copyfile(here.parents[1]/"fonts"/"BeVietnamPro-Bold.ttf", folder/"test.ttf")
    ff("-f", "lavfi", "-i", "color=white:s=900x640",
       "-vf", "drawtext=fontfile=test.ttf:text='a small goal':fontcolor=black:fontsize=48:x=300:y=275",
       "-frames:v", "1", "page.png")
    (folder/"page.source.json").write_text(json.dumps(dict(url="https://example.org/",
        quote="a small goal", lines=[[295, 265, 330, 72]])), encoding="utf8")
    (folder/"post.txt").write_text("Offline demonstration. Synthetic media. Do not publish.\n", encoding="utf8")


if __name__ == "__main__":
    create(Path(sys.argv[1]))

