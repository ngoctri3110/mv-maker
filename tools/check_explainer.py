"""Render short samples of every original template at both aspects and verify the decoded MP4s."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/mv-maker/scripts"))
import motion  # noqa: E402


def check(job):
    cap = cv2.VideoCapture(job["out"])
    try:
        frames = []
        for _ in range(job["frames"]):
            ok, frame = cap.read()
            if not ok or frame.shape[:2] != (job["height"], job["width"]):
                raise ValueError("missing frame or wrong dimensions")
            frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        diff = max(cv2.absdiff(a, b).mean() for a, b in zip(frames, frames[1:]))
        contrast = max(f.std() for f in frames)
        if diff < .5 or contrast < 4:
            raise ValueError(f"check motion={diff:.2f}, contrast={contrast:.2f}")
        return round(float(diff), 2)
    finally:
        cap.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="dedicated QA output folder")
    storage = parser.add_mutually_exclusive_group()
    storage.add_argument("--resume", action="store_true", help="reuse clips already in this folder")
    storage.add_argument("--temporary", action="store_true", help="retain the issues report and failed clips only")
    parser.add_argument("--adapt", action="store_true", help="also exercise custom text and camera")
    args = parser.parse_args()
    dest = args.out.resolve()
    dest.mkdir(exist_ok=True, parents=True)
    if args.temporary:
        dest = Path(tempfile.mkdtemp(prefix="check-", dir=dest))
        print(f"QA report: {dest}")
    entries = json.loads((ROOT / "vendor/explainer-video/catalog.json").read_text(encoding="utf-8"))["styles"]
    jobs = []
    for entry in entries:
        for w, h in ((384, 216), (216, 384)):
            cfg = {"style": "explainer:" + entry["id"], "mode": "original"}
            if args.adapt:
                cfg.update(mode="adapt", title="Custom headline", detail="Short explanation", items=["A", "B"],
                           values=[5, 8], camera={"zoom": [1, 1.15]})
            file = dest / f"{entry['id']}-{w}x{h}.mp4"
            jobs.append(dict(scene=cfg, width=w, height=h, fps=4, frames=4, start=0,
                             features=[[0, 0, i] for i in range(4)], lines=[], out=str(file)))
    failures = {}
    for i in range(0, len(jobs), 8):
        group = jobs[i:i+8]
        todo = [j for j in group if not args.resume or not Path(j["out"]).is_file()]
        if todo:
            try:
                motion.run(todo)
            except RuntimeError:
                for job in todo:
                    try:
                        motion.run([job])
                    except RuntimeError as exc:
                        failures[job["out"]] = str(exc)
        for job in group:
            if job["out"] not in failures:
                try:
                    check(job)
                    if args.temporary:
                        Path(job["out"]).unlink()
                except ValueError as exc:
                    failures[job["out"]] = str(exc)
        print(f"{i+len(group)}/{len(jobs)}, issues: {len(failures)}", flush=True)
        (dest / "issues.json").write_text(json.dumps(failures, indent=2), encoding="utf-8")
    if failures:
        raise SystemExit(f"Inspect {dest / 'issues.json'}")


if __name__ == "__main__":
    main()
