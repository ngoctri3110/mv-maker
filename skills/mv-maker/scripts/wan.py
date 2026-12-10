"""Generate MV Maker sources with a local ComfyUI Wan 2.2 TI2V-5B backend."""
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path


MODEL = "wan2.2_ti2v_5B_fp16.safetensors"
ENCODER = "umt5_xxl_fp8_e4m3fn_scaled.safetensors"
VAE = "wan2.2_vae.safetensors"
DEFAULT_URL = "http://127.0.0.1:8188"
SIZES = {"9:16": (320, 576), "16:9": (576, 320), "1:1": (384, 384), "4:5": (384, 480)}
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
NEGATIVE = "blurry, static, jitter, flicker, sudden camera shake, morphing, watermark, logo, subtitles, text"
# The Windows venv launcher can be a relay. Record the real interpreter PID without
# changing how ComfyUI's main.py runs or leaving hooks in the user's installation.
PID_TRACKER = """
import os, sys
from pathlib import Path

if Path(sys.argv[0]).name == "main.py":
    Path(os.environ["MV_WAN_SERVER_PID_FILE"]).write_text(str(os.getpid()), encoding="ascii")
"""


@dataclass(frozen=True)
class Source:
    id: str
    prompt: str
    negative: str
    image: Path | None
    width: int
    height: int
    frames: int
    steps: int
    seed: int

    @classmethod
    def parse(cls, sid: str, spec: dict, root: Path, aspect: str) -> Source:
        if not isinstance(sid, str) or not re.fullmatch(r"[\w-]+", sid) or Path(sid + ".mp4").is_reserved():
            raise ValueError(f"Wan source ID {sid!r} must be a filename stem using letters, numbers, _ or -")
        if not isinstance(spec, dict):
            raise ValueError(f"Wan source {sid}: wan must be a mapping")
        unknown = spec.keys() - {"prompt", "negative", "image", "width", "height", "frames", "steps", "seed"}
        if unknown:
            raise ValueError(f"Wan source {sid}: unknown settings {', '.join(sorted(map(str, unknown)))}")
        prompt, negative = spec.get("prompt"), spec.get("negative", NEGATIVE)
        if not isinstance(prompt, str) or not prompt.strip() or not isinstance(negative, str):
            raise ValueError(f"Wan source {sid}: prompt must be nonempty text and negative must be text")
        if aspect not in SIZES:
            raise ValueError(f"format must be one of {', '.join(SIZES)}")
        image = spec.get("image")
        if image is not None:
            if not isinstance(image, str) or not image.strip():
                raise ValueError(f"Wan source {sid}: image must be a local path")
            image = (root / image).resolve()
            if image.suffix.lower() not in IMAGE_TYPES:
                raise ValueError(f"Wan source {sid}: starting image must be PNG, JPEG or WebP: {image}")
        width, height = SIZES[aspect]
        width, height = spec.get("width", width), spec.get("height", height)
        frames, steps, seed = spec.get("frames", 49), spec.get("steps", 8), spec.get("seed", 42)
        if any(type(x) is not int or x < 32 or x % 32 for x in (width, height)):
            raise ValueError(f"Wan source {sid}: width and height must be positive multiples of 32")
        if type(frames) is not int or frames < 5 or (frames - 1) % 4:
            raise ValueError(f"Wan source {sid}: frames must be 5, 9, 13, … (4n+1 at 24 fps)")
        if type(steps) is not int or steps < 1 or type(seed) is not int or not 0 <= seed < 2**64:
            raise ValueError(f"Wan source {sid}: steps must be positive and seed must be an unsigned 64-bit integer")
        return cls(sid, prompt.strip(), negative, image, width, height, frames, steps, seed)


def workflow(source: Source, image_name: str | None, prefix: str) -> dict:
    """Match the Wan workflow used by MusicStoryStudio. Omitting start_image enables text-to-video."""
    latent = dict(vae=["3", 0], width=source.width, height=source.height, length=source.frames, batch_size=1)
    graph = {}
    if image_name:
        graph["12"] = {"class_type": "LoadImage", "inputs": {"image": image_name}}
        latent["start_image"] = ["12", 0]
    for node_id, (kind, inputs) in enumerate([
        ("UNETLoader", dict(unet_name=MODEL, weight_dtype="default")),
        ("CLIPLoader", dict(clip_name=ENCODER, type="wan", device="default")),
        ("VAELoader", dict(vae_name=VAE)),
        ("CLIPTextEncode", dict(text=source.prompt, clip=["2", 0])),
        ("CLIPTextEncode", dict(text=source.negative, clip=["2", 0])),
        ("ModelSamplingSD3", dict(model=["1", 0], shift=8)),
        ("Wan22ImageToVideoLatent", latent),
        ("KSampler", dict(model=["6", 0], positive=["4", 0], negative=["5", 0], latent_image=["7", 0],
                         seed=source.seed, steps=source.steps, cfg=5, sampler_name="uni_pc",
                         scheduler="simple", denoise=1)),
        ("VAEDecode", dict(samples=["8", 0], vae=["3", 0])),
        ("CreateVideo", dict(images=["9", 0], fps=24, bit_depth="auto", color_space="sRGB")),
        ("SaveVideo", dict(video=["10", 0], filename_prefix=prefix, format="mp4", codec="h264")),
    ], 1):
        graph[str(node_id)] = {"class_type": kind, "inputs": inputs}
    return graph


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Keep uploads and downloads on the requested local ComfyUI server.


class Comfy:
    def __init__(self, url: str):
        parsed = urllib.parse.urlsplit(url)
        if (parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or
                parsed.username is not None or parsed.password is not None or parsed.path not in {"", "/"} or
                parsed.query or parsed.fragment):
            raise ValueError("ComfyUI URL must be local, e.g. http://127.0.0.1:8188")
        self.url = url.rstrip("/")
        self.host = parsed.hostname
        self.port = parsed.port if parsed.port is not None else 80
        if not self.port:
            raise ValueError("ComfyUI URL needs a nonzero port")
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def open(self, route: str, data: bytes | None = None, content_type: str = "application/json",
             timeout: float = 15):
        request = urllib.request.Request(self.url + route, data=data, headers={"Content-Type": content_type})
        try:
            return self.opener.open(request, timeout=timeout)
        except urllib.error.HTTPError as error:
            with error:
                detail = error.read(1600).decode("utf-8", "replace")
            raise RuntimeError(f"ComfyUI {route} returned HTTP {error.code}: {detail}") from error

    def json(self, route: str, data: bytes | None = None, content_type: str = "application/json",
             timeout: float = 15) -> dict:
        with self.open(route, data, content_type, timeout) as response:
            result = json.load(response)
        if not isinstance(result, dict):
            raise RuntimeError(f"Unexpected ComfyUI response for {route}")
        return result

    def ready(self) -> bool:
        try:
            status = self.json("/system_stats", timeout=3)
        except urllib.error.URLError as error:
            if isinstance(error.reason, ConnectionRefusedError):
                return False
            raise
        if "system" not in status:
            raise RuntimeError(f"{self.url} is not a ComfyUI server")
        return True

    def upload(self, path: Path, run_id: str) -> str:
        boundary = uuid.uuid4().hex
        extension = path.suffix.lower()
        name = f"mv-wan-{run_id}{extension}"
        header = (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\n'
                  f"Content-Type: {IMAGE_TYPES[extension]}\r\n\r\n").encode("ascii")
        reply = self.json("/upload/image", header + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode("ascii"),
                          f"multipart/form-data; boundary={boundary}", timeout=120)
        if not reply.get("name"):
            raise RuntimeError("ComfyUI did not return the uploaded image name")
        return "/".join(part for part in (reply.get("subfolder"), reply["name"]) if part)

    def render(self, source: Source, destination: Path, timeout: float, probe_wh) -> None:
        run_id = uuid.uuid4().hex
        image = self.upload(source.image, run_id) if source.image else None
        request = workflow(source, image, f"mv-wan/{run_id}/clip")
        prompt_id = self.json("/prompt", json.dumps({"prompt": request}).encode("utf-8"), timeout=60).get("prompt_id")
        if not prompt_id:
            raise RuntimeError("ComfyUI did not return a prompt ID")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            history = self.json(f"/history/{urllib.parse.quote(prompt_id, safe='')}").get(prompt_id) or {}
            status = history.get("status") or {}
            if status.get("status_str") == "error":
                detail = next((data.get("exception_message") for kind, data in status.get("messages", [])
                               if kind == "execution_error" and isinstance(data, dict)), None)
                raise RuntimeError(f"Wan failed for {source.id}: {detail or status.get('status_str')}")
            if status.get("completed"):
                output = (history.get("outputs") or {}).get("11") or {}
                for files in output.values():
                    if not isinstance(files, list):
                        continue
                    for item in files:
                        if isinstance(item, dict) and str(item.get("filename", "")).lower().endswith(".mp4"):
                            self.download(item, source, destination, probe_wh)
                            return
                raise RuntimeError(f"Wan completed without an MP4 for {source.id}")
            time.sleep(2)
        raise RuntimeError(f"Wan timed out for {source.id}; ComfyUI job {prompt_id}")

    def download(self, item: dict, source: Source, destination: Path, probe_wh) -> None:
        query = urllib.parse.urlencode({"filename": item["filename"], "subfolder": item.get("subfolder", ""),
                                        "type": item.get("type", "output")})
        fd, name = tempfile.mkstemp(prefix=".mv-wan-", suffix=".mp4", dir=destination.parent)
        tmp = Path(name)
        try:
            with os.fdopen(fd, "wb") as out, self.open(f"/view?{query}", timeout=120) as response:
                shutil.copyfileobj(response, out)
            if probe_wh(tmp) != (source.width, source.height):
                raise RuntimeError(f"ComfyUI returned an unreadable MP4 or the wrong frame size for {source.id}")
            try:
                os.link(tmp, destination)  # Publish the complete file and fail if the name was taken meanwhile.
            except FileExistsError as error:
                raise RuntimeError(f"Source already exists and was kept: {destination}") from error
        finally:
            tmp.unlink(missing_ok=True)


@contextlib.contextmanager
def local_backend(server: Comfy, root: Path | None):
    """Reuse an existing server or own an isolated temporary ComfyUI instance for this batch."""
    if server.ready():
        yield
        return
    if root is None:
        raise RuntimeError("ComfyUI is not running. Start it or pass --comfy-dir to use an installed copy.")
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file() or not (root / "main.py").is_file():
        raise RuntimeError(f"ComfyUI runtime not found at {root}. Start an existing server or set --comfy-dir.")
    with tempfile.TemporaryDirectory(prefix="mv-maker-wan-") as scratch:
        work = Path(scratch)
        locations = []
        for name in ("user", "input", "output", "temp"):
            folder = work / name
            folder.mkdir()
            locations += [f"--{name}-directory", str(folder)]
        log_path = work / "comfyui.log"
        env = {**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONUNBUFFERED": "1"}
        pid_path = work / "server.pid"
        if os.name == "nt":
            (work / "sitecustomize.py").write_text(PID_TRACKER, encoding="ascii")
            env["MV_WAN_SERVER_PID_FILE"] = str(pid_path)
            env["PYTHONPATH"] = os.pathsep.join(filter(None, (str(work), env.get("PYTHONPATH"))))
        cmd = [str(python), "-B", "main.py", "--listen", server.host, "--port", str(server.port), "--lowvram",
               "--disable-auto-launch", "--disable-all-custom-nodes", "--database-url", "sqlite:///:memory:",
               *locations]
        with log_path.open("wb") as log:
            process = subprocess.Popen(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            try:
                deadline = time.monotonic() + 90
                while process.poll() is None and time.monotonic() < deadline:
                    if server.ready():
                        yield
                        return
                    time.sleep(1)
                with log_path.open("rb") as tail:
                    tail.seek(max(0, log_path.stat().st_size - 4000))
                    details = tail.read().decode("utf-8", errors="replace")
                raise RuntimeError(f"ComfyUI did not start at {server.url}.\n{details}")
            finally:
                if process.poll() is None:
                    if os.name == "nt" and pid_path.is_file():
                        with contextlib.suppress(ProcessLookupError):
                            os.kill(int(pid_path.read_text(encoding="ascii")), signal.SIGTERM)
                    else:
                        process.terminate()
                    try:
                        process.wait(10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
