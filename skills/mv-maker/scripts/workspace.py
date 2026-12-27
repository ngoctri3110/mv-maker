"""Local channel, topic and episode directories. One optional per-user location preference."""
import argparse
import json
import os
import re
import tempfile
from pathlib import Path

import runtime


def slug(value):
    if (not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value)
            or re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]", value)):
        raise argparse.ArgumentTypeError("use a lowercase slug such as room-tours or 001-balcony")
    return value


def location(override=None):
    if override:
        return Path(override).expanduser().resolve(), "override"
    if os.environ.get("MV_WORKSPACE"):
        return Path(os.environ["MV_WORKSPACE"]).expanduser().resolve(), "MV_WORKSPACE"
    config = runtime.SHARED_HOME / "workspace.json"
    if config.exists():
        data = json.loads(config.read_text(encoding="utf-8"))
        value = data.get("root") if isinstance(data, dict) else None
        if not isinstance(value, str) or not Path(value).is_absolute():
            raise ValueError(f"invalid {config}, run mv workspace set <directory>")
        return Path(value).resolve(), "saved"
    return (Path.home() / "Video Studio").resolve(), "default"


def save(directory):
    root = Path(directory).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=root):
        pass  # Verify access before changing the saved setting.
    home = runtime.SHARED_HOME
    home.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=home, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_text(json.dumps({"root": str(root)}) + "\n", encoding="utf-8")
        tmp.replace(home / "workspace.json")
    finally:
        tmp.unlink(missing_ok=True)
    print(f"Saved: {root}")
    if os.environ.get("MV_WORKSPACE"):
        print("MV_WORKSPACE overrides this setting until unset.")


def register(sub, new_project, explain_options, explain_project, make_options, make_project):
    parser = sub.add_parser("workspace", help="show or remember the local video library")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("show", help="print the effective root and its source")
    actions.add_parser("set", help="remember a directory without moving projects").add_argument("directory")
    one = actions.add_parser("path", help="resolve a one-off project without creating it")
    one.add_argument("slug", type=slug)
    one.add_argument("--root")
    parser.set_defaults(fn=run)
    for kind in ("channel", "topic", "episode"):
        parser = sub.add_parser(kind, help=f"manage {kind} folders")
        actions = parser.add_subparsers(dest="action", required=True)
        for action in (("new", "list", "path", "explain", "make") if kind == "episode" else ("new", "list")):
            p = actions.add_parser(action)
            p.add_argument("--root",
                           help="workspace directory (default: MV_WORKSPACE, saved root or ~/Video Studio)")
            if kind != "channel" or action != "list":
                p.add_argument("channel", type=slug)
            if kind == "topic" and action == "new":
                p.add_argument("topic", type=slug)
            if kind == "episode":
                p.add_argument("topic", nargs="?", type=slug, help="omit for a single-series channel")
                if action != "list":
                    p.add_argument("episode", type=slug)
                if action == "explain":
                    explain_options(p)
                    p.set_defaults(explain_project=explain_project)
                if action == "make":
                    p.add_argument("config", help="script of the episode")
                    make_options(p)
                    p.set_defaults(make_project=make_project)
            p.set_defaults(fn=run, topic=None, new_project=new_project)


def child(parent, name):
    path = parent / name
    if path.is_symlink() or path.resolve() != path:
        raise ValueError(f"expected a local folder or file, found a redirected path: {path}")
    return path


def folders(parent):
    if not parent.exists():
        return []
    return sorted(child(parent, p.name) for p in parent.iterdir()
                  if not p.name.startswith(".") and p.is_dir() and not p.is_symlink())


def note(path, template):
    if not path.is_file():
        with path.open("x", encoding="utf-8") as out:
            out.write(template)


def setup(root, channel, topic):
    child(root, "shared").mkdir(parents=True, exist_ok=True)
    channel.mkdir(parents=True, exist_ok=True)
    for name in ("assets", "topics"):
        child(channel, name).mkdir(exist_ok=True)
    note(child(channel, "CHANNEL.md"), f"# {channel.name}\n\n- Audience:\n- Voice:\n- Format:\n"
         "- Visual rules:\n- Assets and rights:\n- Publishing checks:\n")
    note(child(channel, "channel.yaml"), "# Shared by every script of this channel. A script overrides a line by giving its own.\n"
         "# voice: Hải Đăng\n# aspect: \"16:9\"\n# style: tech-night\n# captions: true\n# music: true\n# sfx: true\n"
         "# host: assets/character     (a folder of pose pictures, used only where a scene names a pose)\n")
    note(child(channel, "index.md"), f"# {channel.name} · Episodes\n\n")
    if topic:
        topic.mkdir(exist_ok=True)
        note(child(topic, "TOPIC.md"), f"# {topic.name}\n\n- Focus:\n- Channel exceptions:\n- References:\n")
        child(topic, "episodes").mkdir(exist_ok=True)


def add_entry(channel, project):
    index = child(channel, "index.md")
    link = project.relative_to(channel).as_posix() + "/"
    content = index.read_text(encoding="utf-8")
    if f"]({link})" not in content and f"]({link[:-1]})" not in content:
        with index.open("a", encoding="utf-8") as out:
            if content and not content.endswith("\n"):
                out.write("\n")
            out.write(f"- [{project.name}]({link}) | Draft | v01\n")


def manage(a):
    if a.cmd == "workspace" and a.action == "set":
        save(a.directory)
        return []
    root, source = location(getattr(a, "root", None))
    if a.cmd == "workspace":
        if a.action == "show":
            return [f"Workspace ({source}): {root}"]
        return [child(child(root, "projects"), a.slug)]
    channels = child(root, "channels")
    if a.cmd == "channel" and a.action == "list":
        return folders(channels)
    channel = child(channels, a.channel)
    topics = child(channel, "topics")
    topic = child(topics, a.topic) if a.topic else None
    if a.action == "list":
        if not (topic or channel).is_dir():
            raise ValueError(f"folder not found: {topic or channel}")
        if a.cmd == "topic":
            return folders(topics)
        parents = [topic] if topic else [channel, *folders(topics)]
        return [p for parent in parents for p in folders(child(parent, "episodes"))]

    if a.cmd != "episode":
        setup(root, channel, topic)
        return [topic or channel]

    project = child(child(topic or channel, "episodes"), a.episode)
    if a.action == "path":
        if not project.is_dir():
            raise ValueError(f"episode not found: {project}")
        return [project]

    if a.action == "make":
        a.project, a.channel_folder = project, channel
        if a.check or a.final:
            a.make_project(a)
            return []
        setup(root, channel, topic)
        a.make_project(a)
        child(project, "exports").mkdir(exist_ok=True)
        add_entry(channel, project)
        return [project]
    if a.action == "explain":
        import make
        a.defaults = make.channel_defaults(channel)
    if a.action == "explain" and project.exists():
        raise ValueError(f"episode exists: {project}. Resume with mv status or choose another slug.")
    if project.exists() and not child(project, "storyboard.yaml").is_file():
        raise ValueError(f"existing folder has no storyboard, inspect it first: {project}")
    if a.action == "explain" and a.check:
        a.project = project
        a.explain_project(a)
        return []
    setup(root, channel, topic)
    if a.action == "explain":
        a.project = project
        a.explain_project(a)
    elif not project.exists():
        project.mkdir(parents=True)
        a.new_project(project)
    child(project, "exports").mkdir(exist_ok=True)
    add_entry(channel, project)
    return [project]


def run(a):
    try:
        for path in manage(a):
            print(path)
    except (ValueError, OSError, RuntimeError) as exc:
        raise SystemExit(f"[mv] ERROR: {exc}") from exc
