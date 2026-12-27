"""Local delivery for a single Dossier render. No publishing or network access."""
import json
import re
import subprocess
import wave
from pathlib import Path


def options(root, plan, args, fps):
    root = Path(root).resolve()  # targets are resolved below: a short Windows name or a link must compare equal
    version = getattr(args, "bundle", None)
    post = getattr(args, "post", None)
    cover = getattr(args, "cover_at", None)
    if (args.sheet or args.check) and (version is not None or getattr(args, "listen", False)):
        raise ValueError("--listen and --bundle need a movie render")
    if version is None:
        if post is not None or cover is not None:
            raise ValueError("--post and --cover-at require --bundle")
        return None
    if args.mode != "final" or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", version):
        raise ValueError("--bundle needs --mode final and a simple version such as v03")
    if cover is not None and not 0 <= cover <= (plan["frames"]-1)/fps:
        raise ValueError("--cover-at must select a frame in the edit")
    target = root/"out"/"releases"/(plan["slug"]+"-"+version)
    if not target.resolve().is_relative_to(root) or target.exists() or target.is_symlink():
        raise ValueError("unsafe or existing release folder: choose a new version")
    if post is not None:
        path = (root/post).resolve()
        if not path.is_relative_to(root) or not path.is_file() or path.suffix.lower() not in (".md", ".txt"):
            raise ValueError("--post requires a project-local .md or .txt file")
        post = path.read_text(encoding="utf-8-sig")
        if not post.strip():
            raise ValueError("post copy is empty")
    return target, post, cover


def listen(movie, plan, fps, scratch):
    """Extract real rendered joins, never reconstruct them from the planned in-points."""
    rate = 24000
    wav = Path(scratch)/"decoded.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(movie), "-vn", "-ac", "1",
                    "-ar", str(rate), "-c:a", "pcm_s16le", str(wav)], check=True)
    target = movie.with_suffix(".joins.wav")
    rows = ["reel_s\tedit_s\tcut\twindow_start_s\twindow_end_s"]
    with wave.open(str(wav), "rb") as src, wave.open(str(target), "wb") as dst:
        dst.setparams((1, 2, rate, 0, "NONE", ""))
        for i, cut in enumerate(plan["cuts"]):
            point = round(cut["offset"] * rate / fps)
            start = max(0, point-rate)
            stop = min(src.getnframes(), point + (rate if i else rate*3))
            if stop <= point:
                raise ValueError("audio ends before a planned cut")
            src.setpos(start)
            if i:
                dst.writeframesraw(bytes(rate//2))  # 250 ms, signed mono 16-bit
            rows.append(f"{(dst.tell()+point-start)/rate:.3f}\t{point/rate:.3f}\t{i+1}"
                        f"\t{start/rate:.3f}\t{stop/rate:.3f}")
            dst.writeframesraw(src.readframes(stop-start))
    target.with_suffix(".tsv").write_text("\n".join(rows)+"\n", encoding="utf8")


def verify(movie, plan, fps, post, cover):
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                   "stream=codec_type,width,height,duration", "-of", "json", str(movie)])
    streams = {item["codec_type"]: item for item in json.loads(raw)["streams"]}
    expected = plan["frames"]/fps
    if not {"audio", "video"} <= streams.keys():
        raise ValueError("release needs both picture and audio")
    video = streams["video"]
    if (video["width"], video["height"]) != (1080, 1920):
        raise ValueError("release requires a vertical Full HD render")
    for kind in ("video", "audio"):
        if abs(float(streams[kind]["duration"])-expected) > .08:
            raise ValueError(f"{kind} duration differs from plan")
    if cover is None:
        cover = int(plan["cuts"][0]["frames"]*.55)/fps
    image = movie.parent/"cover.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-ss", str(cover), "-i", str(movie),
                    "-frames:v", "1", "-q:v", "2", str(image)], check=True)
    if not image.is_file() or not image.stat().st_size:
        raise ValueError("cover frame unavailable")
    if post is not None:
        (movie.parent/"post.txt").write_text(post, encoding="utf8")
    metadata = dict(duration=expected, fps=fps, cover_at=cover, streams=streams,
                    source=plan.get("editorial", {}).get("source_url") or plan["video"].name,
                    rights=plan.get("rights", "unverified"), published=False)
    (movie.parent/"release.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False)+"\n",
                                              encoding="utf8")

